package local.rx1.photoinfo;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;
import static local.rx1.photoinfo.PhotoProperties.*;
import static local.rx1.photoinfo.Survey.Result;

/**
 * USB Still Image metadata. Verify the model before opening our own session,
 * compare the two lists, then read only public descriptors listed in-session.
 * No arbitrary command, property-number, file or setting inputs.
 */
final class StandardPhotoCheck {
    interface Link {
        int send(byte[] block);
        int receive(byte[] buffer);
        boolean active();
    }
    private enum Request {
        INFO(0x1001), START(0x1002), DESCRIPTION(0x1014), END(0x1003);
        final int id;
        Request(int id) { this.id=id; }
    }
    private static final int OK=0x2001, HEADER=12, LIMIT=65536;
    private final Link link;
    private final byte[] packet=new byte[16384];
    private int next=1;
    private boolean opened;
    private boolean synchronizedStream=true;
    private StandardPhotoCheck(Link link) { this.link=link; }

    static Result inspect(Link link) {
        return new StandardPhotoCheck(link).inspect();
    }

    private static class Reply {
        int status;
        byte[] data;
    }

    private static final class Block {
        int type, code;
        byte[] payload;
    }

    private int receive() throws IOException {
        int n=link.receive(packet);
        if (n==0) n=link.receive(packet); // optional terminating zero-length packet
        if (n<=0 || n>packet.length) throw new IOException();
        return n;
    }

    private Block block(int transaction) throws IOException {
        int n=receive();
        if (n<HEADER) throw new IOException();
        ByteBuffer head=ByteBuffer.wrap(packet).order(ByteOrder.LITTLE_ENDIAN);
        int size=head.getInt();
        if (size<n || size>LIMIT) throw new IOException();
        Block result=new Block();
        result.type=head.getShort() & 65535;
        result.code=head.getShort() & 65535;
        if (head.getInt()!=transaction) throw new IOException();
        if (result.type!=2 && result.type!=3) throw new IOException();
        if (result.type==3 && (size>32 || size%4!=0)) throw new IOException();
        result.payload=new byte[size-HEADER];
        System.arraycopy(packet,HEADER,result.payload,0,n-HEADER);
        int copied=n;
        for (int k=0;copied<size;k++) {
            if (k>=16) throw new IOException();
            int chunk=receive();
            if (chunk>size-copied) throw new IOException();
            System.arraycopy(packet,0,result.payload,copied-HEADER,chunk);
            copied+=chunk;
        }
        return result;
    }

    private Reply request(Request request,Field field) throws IOException {
        if (!synchronizedStream || (request!=Request.END && !link.active())) throw new IOException();
        if ((request==Request.DESCRIPTION)!=(field!=null)) throw new IllegalArgumentException();
        int transaction=opened ? next++ : 0;
        int length=(request==Request.START || field!=null) ? 16 : 12;
        ByteBuffer b=ByteBuffer.allocate(length).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(length).putShort((short)1).putShort((short)request.id).putInt(transaction);
        if (request==Request.START) b.putInt(1);
        if (field!=null) b.putInt(field.id);
        synchronizedStream=false;
        if (link.send(b.array())!=length) throw new IOException();
        Block a=block(transaction);
        Reply reply=new Reply();
        if (a.type==2) {
            if (a.code!=request.id || (request!=Request.INFO && request!=Request.DESCRIPTION)) throw new IOException();
            reply.data=a.payload;
            a=block(transaction);
        }
        if (a.type!=3) throw new IOException();
        reply.status=a.code;
        synchronizedStream=true;
        return reply;
    }

    private Result inspect() {
        Report report=null;
        String note="";
        try {
            Reply reply=request(Request.INFO,null);
            if (reply.status!=OK || reply.data==null)
                return new Result("未取得设备信息", "请确认在使用 MTP，且没有其他应用正在导入照片。");
            Info info;
            try { info=identify(reply.data); } finally { Arrays.fill(reply.data,(byte)0); }
            if (!info.rx1) return new Result("机型未确认为 DSC-RX1","未继续查询设备属性。");
            report=new Report(info);
            if (!info.sessions)
                return report.present("相机未声明完整的会话操作，仅取得连接前清单。");
            Reply begin=request(Request.START,null);
            if (begin.status!=OK)
                return report.present("未能建立独立的标准连接。请退出照片导入应用后再试。");
            opened=true;
            Reply again=request(Request.INFO,null);
            if (again.status!=OK || again.data==null) {
                note="相机未返回会话内清单，未继续查询。";
            } else {
                Info current;
                try { current=identify(again.data); } finally { Arrays.fill(again.data,(byte)0); }
                if (!current.rx1) {
                    report=null;
                    note="两次检查的机型不一致，已停止。";
                } else {
                    report.inSession(current);
                    if (!current.descriptors && !current.listed.isEmpty()) {
                        note="会话内未声明查询属性说明的功能。";
                    } else {
                        for (Field f:current.listed) {
                            if (!link.active()) { note="本次检查已中止，部分项目未确认。"; break; }
                            Reply desc=request(Request.DESCRIPTION,f);
                            if (desc.status==OK && desc.data!=null) {
                                try { report.accept(f,desc.data); } finally { Arrays.fill(desc.data,(byte)0); }
                            } else if (desc.status!=0x200a && desc.status!=0x201c) {
                                note="相机没有完成本次属性查询，已停止。";
                                break;
                            }
                        }
                    }
                }
            }
        } catch (IOException | RuntimeException error) {
            if (report==null) return new Result("设备信息读取未完成","请检查相机的 MTP 模式及连接状态。");
            note="读取中断，未确认项不能视为只读。";
        } finally {
            if (opened) {
                try {
                    if (!synchronizedStream || request(Request.END,null).status!=OK)
                        note="未确认会话结束。请等候读写灯熄灭并安全断开。";
                } catch (IOException | RuntimeException failed) {
                    note="未确认会话结束。请等候读写灯熄灭并安全断开。";
                }
            }
            Arrays.fill(packet,(byte)0);
        }
        return report==null ? new Result("机型未通过复核",note) : report.present(note);
    }
}
