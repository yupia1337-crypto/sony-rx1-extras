"""Pure color profile adapter. No camera connection, file writes or device addresses."""
import json
from pathlib import Path
from struct import pack

FILE = Path(__file__).with_name('yangtao-pasm-0.04.00.json')
KEY = 'yangtao-pasm'


def _binary(row):
    m, s, v = (row[k] for k in ('matrix_q10','hs_still','hs_movie'))
    if len(m)!=3 or any(len(r)!=3 or sum(r)!=1024 for r in m):
        raise ValueError('Matrix must preserve neutral gray')
    flat = sum(m, [])
    if any(type(n)!=int or abs(n)>1750 for n in flat):
        raise ValueError('Invalid matrix')
    a,b,c,d,e,f,g,h,i = flat
    if a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g) <= .3*1024**3:
        raise ValueError('Degenerate color transform')
    for group in (s,v):
        if len(group)!=24 or any(type(n)!=int or not -128<=n<=127 for n in group):
            raise ValueError('Invalid hue or saturation')
        for start in (None,8,16):
            for j,k in enumerate(group[:8]):
                actual = k + (-32 if j<4 else 128) + (group[start+j] if start else 0)
                if not (-255 if j<4 else 0) <= actual <= 255:
                    raise ValueError('Lighting endpoint clips a control')
    return pack('<9h',*flat),pack('24b',*s),pack('24b',*v)


def colors(data):
    if (data['version'],data['key'],data['reference'],data['style'],data['modes']) != (
        '0.04.00',KEY,'Y39','portrait',['P','A','S','M']):
        raise ValueError('Unexpected preset or slot')
    old,new = map(_binary,(data['stock'],data['preset']))
    if new[1][8:]!=old[1][8:] or new[2]!=old[2]:
        raise ValueError('Only still daylight HS and the shared matrix may differ')
    return old,new


def make_spec(slot, spec_type, path=FILE):
    """Return a ColorPresetSpec value without touching an editor registry or camera."""
    old,new = colors(json.loads(Path(path).read_text(encoding='utf8')))
    if slot.key!='portrait' or slot.enum_id!=4:
        raise ValueError('P/A/S/M Portrait slot required')
    if (slot.stock_mtx,slot.stock_hs_still,slot.stock_hs_movie)!=old:
        raise ValueError('Portrait baseline differs from the archived controls')
    return spec_type(key=KEY,description='Yang Tao Y39 / PASM Portrait 0.04.00',
                     mtx=new[0],hs_still=new[1],hs_movie=new[2],
                     camera_tips='Creative Style > Portrait. Compare at fixed daylight WB.')
