"""Offline readers for RX1 TPZL application partitions and ext2 images.

The TPZL chunk decoder and the ext2 inode/indirect-block walk adapt the
read-only helpers in huchenz1/sony-rx1-ram-unlock (``rx1_persist.py``:
``decode_tpzl_image``, ``inflate_lz77_4k`` and ``ext2_locate_file``),
MIT License, Copyright (c) 2026 sony-rx1-ram-unlock contributors.
Changes for this project: explicit ``ValueError`` diagnostics instead of
``SystemExit``, bounds checks on the TPZL table and entries, a directory-wide
ext2 walk with nested directories and triple-indirect blocks, and support for
images without mounting or administrator rights.
"""
from __future__ import annotations

import io
from itertools import islice
from stat import S_ISDIR, S_ISREG
from struct import unpack_from

TPZL_MAGIC = b"TPZL"
TPZL_BLOCK_LOG = 16
TPZL_TABLE_OFFSET = 0x18
TPZL_TABLE_LENGTH = 0x1D90
TPZL_ENTRY_SIZE = 1 << TPZL_BLOCK_LOG
TPZL_CHUNK_SIZE = 4096
TPZL_MAX_OUTPUT = 256 * 1024 * 1024
EXT2_SUPERBLOCK_OFFSET = 1024
EXT2_MAGIC = 0xEF53
MAX_READ = 256 * 1024 * 1024


class InputError(ValueError):
    """A recognised container or filesystem could not be read safely."""


def _need(stream: io.BytesIO, size: int, what: str) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise InputError(f"Truncated TPZL stream while reading {what} / TPZL 数据提前结束")
    return data


def inflate_lz77_4k(stream: io.BytesIO) -> bytes:
    """Decode one 4 KiB TPZL chunk (0x0F raw / 0xF0 LZ77)."""
    head = stream.read(1)
    if not head:
        raise InputError("Unexpected EOF in TPZL chunk / TPZL 块提前结束")
    kind = head[0]
    if kind == 0x0F:
        _need(stream, 1, "raw chunk flag")
        length_bytes = _need(stream, 2, "raw chunk length")
        length = unpack_from("<H", length_bytes, 0)[0]
        if length > TPZL_CHUNK_SIZE:
            raise InputError(f"TPZL raw chunk length {length} exceeds 4096 / 原始块长度异常")
        return _need(stream, length, "raw chunk data")
    if kind == 0xF0:
        lengths = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 32, 64)
        out = bytearray()
        while True:
            flags = _need(stream, 1, "LZ77 flags")[0]
            if flags == 0:
                out.extend(_need(stream, 8, "LZ77 literals"))
                if len(out) > TPZL_CHUNK_SIZE:
                    raise InputError("TPZL LZ77 chunk exceeds 4096 bytes / LZ77 解压块超过 4096 字节")
                continue
            for bit in range(8):
                if (flags >> bit) & 1:
                    pair = _need(stream, 2, "LZ77 match")
                    length = lengths[pair[0] >> 4]
                    distance = ((pair[0] & 0x0F) << 8) | pair[1]
                    if distance == 0:
                        return bytes(out)
                    if distance > len(out):
                        raise InputError("TPZL LZ77 back-reference before chunk start / LZ77 回溯越界")
                    start = len(out) - distance
                    for index in range(length):
                        out.append(out[start + index])
                    if len(out) > TPZL_CHUNK_SIZE:
                        raise InputError("TPZL LZ77 chunk exceeds 4096 bytes / LZ77 解压块超过 4096 字节")
                else:
                    out.append(_need(stream, 1, "LZ77 literal")[0])
                    if len(out) > TPZL_CHUNK_SIZE:
                        raise InputError("TPZL LZ77 chunk exceeds 4096 bytes / LZ77 解压块超过 4096 字节")
    raise InputError(f"Unknown TPZL chunk type {kind:#x} / 未知 TPZL 块类型")


def decode_tpzl(data: bytes, progress=None) -> bytes:
    """Decode a TPZL application partition image into an ext2 image."""
    if len(data) < 16:
        raise InputError("Truncated TPZL header / TPZL 头不完整")
    magic, block_log, table_offset, table_length = unpack_from("<4sIII", data, 0)
    if magic != TPZL_MAGIC:
        raise InputError("Not a TPZL image / 不是 TPZL 镜像")
    if (block_log, table_offset, table_length) != (
        TPZL_BLOCK_LOG,
        TPZL_TABLE_OFFSET,
        TPZL_TABLE_LENGTH,
    ):
        raise InputError(
            "Unsupported TPZL layout / 不支持的 TPZL 布局: "
            f"block exponent={block_log}, table offset={table_offset:#x}, "
            f"table length={table_length:#x}; expected 16, 0x18, 0x1D90"
        )
    if table_length % 8 or table_length == 0:
        raise InputError("Invalid TPZL table length / TPZL 表长度异常")
    table_end = table_offset + table_length
    if table_end > len(data):
        raise InputError("Truncated TPZL entry table / TPZL 条目表不完整")
    entries = table_length // 8
    decoded_size = entries * TPZL_ENTRY_SIZE
    if decoded_size > TPZL_MAX_OUTPUT:
        raise InputError("TPZL decoded size exceeds limit / TPZL 解压容量超过限制")
    out = bytearray(decoded_size)
    for index in range(entries):
        offset, length = unpack_from("<II", data, table_offset + index * 8)
        if length == 0:
            raise InputError(f"TPZL entry {index} is empty / TPZL 条目 {index} 为空")
        if offset < table_end or offset + length > len(data):
            raise InputError(
                f"TPZL entry {index} out of range / TPZL 条目 {index} 越界: "
                f"offset={offset:#x}, length={length:#x}, input={len(data):#x}"
            )
        stream = io.BytesIO(data[offset : offset + length])
        position = index * TPZL_ENTRY_SIZE
        for chunk in range(TPZL_ENTRY_SIZE // TPZL_CHUNK_SIZE):
            decoded = inflate_lz77_4k(stream)
            if len(decoded) != TPZL_CHUNK_SIZE:
                raise InputError(
                    f"TPZL entry {index} chunk {chunk} decoded to {len(decoded)} bytes, "
                    "expected 4096 / TPZL 解压块大小异常"
                )
            out[position : position + TPZL_CHUNK_SIZE] = decoded
            position += TPZL_CHUNK_SIZE
        trailing = stream.read()
        if len(trailing) > 3 or trailing != bytes(len(trailing)):
            raise InputError(
                f"TPZL entry {index} has invalid trailing bytes / TPZL 条目 {index} 尾部异常"
            )
        if progress and ((index + 1) % 10 == 0 or index + 1 == entries):
            progress("decode", done=index + 1, total=entries)
    return bytes(out)


class Ext2Image:
    """Read-only ext2 image scanner for regular files."""

    def __init__(self, data: bytes):
        self.data = data
        if len(data) < EXT2_SUPERBLOCK_OFFSET + 1024:
            raise InputError("Truncated ext2 image / ext2 镜像不完整")
        self.superblock = data[EXT2_SUPERBLOCK_OFFSET : EXT2_SUPERBLOCK_OFFSET + 1024]
        sb = self.superblock
        magic = unpack_from("<H", sb, 0x38)[0]
        if magic != EXT2_MAGIC:
            raise InputError(
                f"Not an ext2 image: superblock magic {magic:#x}, expected 0xef53 / "
                "不是有效的 ext2 镜像"
            )
        self.inodes_count = unpack_from("<I", sb, 0x00)[0]
        self.blocks_count = unpack_from("<I", sb, 0x04)[0]
        self.log_block_size = unpack_from("<I", sb, 0x18)[0]
        if self.log_block_size > 6:
            raise InputError("Unsupported ext2 block size / 不支持的 ext2 块大小")
        self.block_size = 1024 << self.log_block_size
        if self.block_size > 65536:
            raise InputError("Unsupported ext2 block size / 不支持的 ext2 块大小")
        self.blocks_per_group = unpack_from("<I", sb, 0x20)[0]
        self.inodes_per_group = unpack_from("<I", sb, 0x28)[0]
        revision = unpack_from("<I", sb, 0x4C)[0]
        if revision == 0:
            self.inode_size = 128
        else:
            self.inode_size = unpack_from("<H", sb, 0x58)[0]
        if (
            self.inode_size < 128
            or self.inode_size > self.block_size
            or self.inode_size % 4
        ):
            raise InputError(f"Invalid ext2 inode size {self.inode_size} / ext2 节点大小异常")
        incompat = unpack_from("<I", sb, 0x60)[0]
        # compression, meta_bg, extents, 64bit, inline_data, encryption
        unsupported = incompat & (0x0001 | 0x0010 | 0x0040 | 0x0080 | 0x4000 | 0x8000)
        if unsupported:
            raise InputError(
                f"Unsupported ext2/ext4 features {unsupported:#x} / 不支持的 ext2 扩展特性"
            )
        if not self.inodes_count or not self.blocks_count:
            raise InputError("Empty ext2 geometry / ext2 几何信息为空")
        if not self.blocks_per_group or not self.inodes_per_group:
            raise InputError("Invalid ext2 group geometry / ext2 分组参数异常")
        if self.blocks_count * self.block_size > len(data):
            raise InputError(
                "Truncated ext2 image / ext2 镜像不完整: "
                f"expected at least {self.blocks_count * self.block_size} bytes, got {len(data)}"
            )
        first_data_block = 1 if self.block_size == 1024 else 0
        self.group_count = (
            self.blocks_count - first_data_block + self.blocks_per_group - 1
        ) // self.blocks_per_group
        if self.group_count < 1:
            raise InputError("Invalid ext2 group count / ext2 分组数量异常")
        self.group_desc_offset = max(self.block_size, 2048)
        table_bytes = self.group_count * 32
        if self.group_desc_offset + table_bytes > len(data):
            raise InputError("Truncated ext2 group table / ext2 组描述表不完整")

    def _read_block(self, number: int) -> bytes:
        if number == 0:
            return bytes(self.block_size)
        if number >= self.blocks_count:
            raise InputError(
                f"ext2 block pointer {number} out of range / ext2 块指针越界"
            )
        start = number * self.block_size
        if start + self.block_size > len(self.data):
            raise InputError("Truncated ext2 data block / ext2 数据块不完整")
        return self.data[start : start + self.block_size]

    def _inode_offset(self, number: int) -> int:
        if not 1 <= number <= self.inodes_count:
            raise InputError(f"ext2 inode {number} out of range / ext2 节点越界")
        group, index = divmod(number - 1, self.inodes_per_group)
        if group >= self.group_count:
            raise InputError(f"ext2 inode {number} group out of range / ext2 节点组越界")
        descriptor = self.group_desc_offset + group * 32
        table_block = unpack_from("<I", self.data, descriptor + 8)[0]
        if table_block == 0 or table_block >= self.blocks_count:
            raise InputError("ext2 inode table pointer out of range / ext2 节点表指针越界")
        offset = table_block * self.block_size + index * self.inode_size
        if offset + self.inode_size > len(self.data):
            raise InputError("ext2 inode table truncated / ext2 节点表不完整")
        return offset

    def _read_inode(self, number: int):
        offset = self._inode_offset(number)
        mode = unpack_from("<H", self.data, offset)[0]
        size = unpack_from("<I", self.data, offset + 4)[0]
        pointers = unpack_from("<15I", self.data, offset + 40)
        return mode, size, pointers

    def _walk_indirect(self, pointer: int, depth: int):
        per_block = self.block_size // 4
        if depth == 0:
            yield pointer
            return
        if pointer == 0:
            for _ in range(per_block ** depth):
                yield 0
            return
        block = self._read_block(pointer)
        words = unpack_from(f"<{per_block}I", block)
        for word in words:
            yield from self._walk_indirect(word, depth - 1)

    def _data_blocks(self, pointers, size: int):
        needed = (size + self.block_size - 1) // self.block_size
        blocks = []
        for pointer in pointers[:12]:
            if len(blocks) >= needed:
                break
            blocks.append(pointer)
        for depth, pointer in enumerate(pointers[12:], start=1):
            if len(blocks) >= needed:
                break
            remaining = needed - len(blocks)
            blocks.extend(islice(self._walk_indirect(pointer, depth), remaining))
        if len(blocks) < needed:
            raise InputError("ext2 inode block map is incomplete / ext2 块映射不完整")
        return blocks

    def _read_inode_data(self, number: int, size: int, pointers) -> bytes:
        if size > MAX_READ:
            raise InputError(f"ext2 file too large: {size} bytes / ext2 文件过大")
        if size == 0:
            return b""
        blocks = self._data_blocks(pointers, size)
        parts = [self._read_block(number) for number in blocks]
        return b"".join(parts)[:size]

    def _directory_entries(self, inode_number: int):
        mode, size, pointers = self._read_inode(inode_number)
        if not S_ISDIR(mode):
            raise InputError(f"ext2 inode {inode_number} is not a directory / 不是目录")
        if size == 0:
            raise InputError(f"ext2 directory inode {inode_number} is empty / 目录为空")
        data = self._read_inode_data(inode_number, size, pointers)
        position = 0
        while position < len(data):
            if position + 8 > len(data):
                raise InputError("Truncated ext2 directory entry / ext2 目录项不完整")
            child, record_length, name_length, _ = unpack_from("<IHBB", data, position)
            if record_length < 8 or position + record_length > len(data):
                raise InputError("Invalid ext2 directory record length / ext2 目录项长度异常")
            if child:
                if name_length == 0 or 8 + name_length > record_length:
                    raise InputError("Invalid ext2 directory name length / ext2 目录项名称异常")
                name = data[position + 8 : position + 8 + name_length]
                if name not in (b".", b".."):
                    yield child, name
            position += record_length

    def iter_regular_files(self):
        """Yield (path, size, inode_number) for regular files under the root."""
        visited = set()
        stack = [(2, "")]
        while stack:
            inode_number, prefix = stack.pop()
            if inode_number in visited:
                continue
            visited.add(inode_number)
            entries = list(self._directory_entries(inode_number))
            for child, name in entries:
                child_path = f"{prefix}/{name.decode('utf-8', 'replace')}"
                mode, size, _ = self._read_inode(child)
                if S_ISDIR(mode):
                    stack.append((child, child_path))
                elif S_ISREG(mode):
                    yield child_path, size, child

    def read_file(self, inode_number: int) -> bytes:
        mode, size, pointers = self._read_inode(inode_number)
        if not S_ISREG(mode):
            raise InputError(f"ext2 inode {inode_number} is not a regular file / 不是常规文件")
        return self._read_inode_data(inode_number, size, pointers)
