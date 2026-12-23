"""Minimal reader/writer for RealDash .rd dashboards (file version 2.3.4).

RealDash does not document the format. This layout was worked out from public
sample dashboards. `python rdfile.py <folder with samples>` re-encodes some of
their gauges and compares the result byte for byte."""
import struct
import sys
from pathlib import Path

# type field default;  u=int32  c=raw 4 bytes as hex  f=float32  s=length-prefixed UTF-16LE
_SPEC = """c marker 0500bd0c;s name ;c gauge_ver 02000040;u _b 0;s tex ;u _c 17;f l 0;f t 0;f r 1;f b 1;f pl 0;f pt 0;f pr 1;f pb 1;
f _d 0;f _e 0;f _f 1;f _g 1;f _h .03;f _i .05;u _j 0;f opacity 1;u _k 0;u _l 9;c col ffffffff;u _m 0;u _n 0;
c _o ffffffff;c _p ffffffff;c _q ffffffff;c _r ffffffff;c _s 00000077;u _t 0;s fmt $#V2#$;s font ;s text ;u _u 4;c tcol ffffffff;
c shadow 0000008c;u alignh 0;u alignv 0;u _v 19;f _w 0;f _x 0;f _y 1;f _z 1;f fontsize 0;f a0 0;f a1 1;f a2 0;f a3 0;f a4 1;f a5 1;
f a6 0;f a7 0;f a8 1;f a9 1;f b0 0;f b1 0;f b2 1;f b3 1;u b4 9;u b5 6;u b6 0;u b7 0;s t_normal ;s t_warn ;s t_crit ;u b8 0;u b9 16;
f crit_lo 0;f crit_hi 0;f warn_lo 0;f warn_hi 0;f vmin 0;f vmax 0;f value 0;f smooth .2;f c0 .05;u c1 0;u c2 0;u c3 0;f c4 2;u c5 0;
f c6 .2;f c7 .2;u c8 14;c flags 00004000;u d0 0;u d1 0;u d2 0;u d3 0;u q4 4;u q5 1;u d4 0;u d5 0;u d6 0;u d7 -1;u d8 0;u d9 0;u e0 0;u e1 4;
u input -1;u e2 0;u e3 0;c e4 defcfdfe;u e5 1;u e6 0;u e7 0;u e8 0;u e9 0;u f0 0;u decimals 0;u digits 0"""
SPEC = []
for _it in _SPEC.replace('\n', '').split(';'):
    _k, _n, _d = _it.split(' ', 2)
    SPEC.append((_k, _n, {'u': int, 'f': float, 'c': str, 's': str}[_k](_d)))

P = {'u': lambda v: struct.pack('<i', v), 'f': lambda v: struct.pack('<f', v), 'c': bytes.fromhex,
     's': lambda v: struct.pack('<I', len(v)) + v.encode('utf-16le')}
u, f, s = P['u'], P['f'], P['s']
IMAGE, NEEDLE, TEXT = '0500bd0c', '0100bd0c', '0200bd0c'
W6 = 'ffffffff' * 6


NEEDLE_SCALE = .8


def base(**kw):
    unknown = set(kw) - {n for _, n, _ in SPEC}
    assert not unknown, unknown
    return b''.join(P[k](kw.get(n, d)) for k, n, d in SPEC)


def colours(c6=W6):
    return u(1) + u(0) + bytes.fromhex(c6)


def refs(name=''):   # normal / warning / critical texture
    return u(1) + s(name) * 3 + f(.05) + f(.05) + u(0)


def tail(kind, tex='', font='', state_cols=W6, needle=None, shadow='0000008c', text_cols=W6):
    o = colours(state_cols) + colours(text_cols) + colours(shadow * 6) + u(1) + u(0)
    o += u(1) + s(font) * 3 + colours() + refs(tex) + colours() + refs()
    o += u(1) + u(0) + u(5) * 3 + u(-1) * 3 + u(0) * 3
    if kind != 'needle':
        return o + u(0)
    n = needle
    o += u(5) + colours() + refs(n['tex']) + colours() + colours()
    o += f(NEEDLE_SCALE) + u(0) + f(.03) + f(.05) + u(5) + u(6) + f(n['start']) + f(n['sweep']) + u(0) * 4 + u(10)
    o += b''.join(map(f, n['shape'])) + u(0) * 2 + u(3) + b''.join(map(u, n.get('ticks', (0, 0, 10, 1)))) + u(0)
    return o + colours() * 3 + refs() + colours() + refs() + u(0)


def _place(rect):
    l, t, r, b = rect
    return dict(l=l, t=t, r=r, b=b, pl=l, pt=t, pr=r, pb=b)


def image(name, tex, rect, normal='ffffffff', **kw):
    """normal='ffffff00' hides the image until its input crosses warn_hi / warn_lo."""
    return base(marker=IMAGE, name=name, tex=tex, col=normal, **_place(rect), **kw) + tail('image', tex, state_cols=normal + W6[8:])


def text(name, font, rect, size, colour, sample, **kw):
    """colour is hex BBGGRRAA, the order RealDash stores it in."""
    kw = dict(alignh=256, alignv=256, q4=1, q5=0) | kw
    return base(marker=TEXT, name=name, font=font, text=sample, t_normal=sample, t_warn=sample, t_crit=sample, fontsize=size,
                tcol=colour, smooth=1, c6=1, c7=1, **_place(rect), **kw
                ) + tail('text', font=font, text_cols=colour * 6)


def needle(name, tex, rect, start, sweep, shape, **kw):
    """RealDash turns the image about its exact centre and draws it NEEDLE_SCALE times the height of rect."""
    return base(marker=NEEDLE, name=name, flags='00006004', q4=0, q5=1, e4='04030201', **_place(rect), **kw
                ) + tail('needle', needle=dict(tex=tex, start=start, sweep=sweep, shape=shape))


def dashboard(name, desc, w, h, images, fonts, gauges, bg='000000ff'):
    o = bytes.fromhex('06400300') + u(4) + u(6) + s(name) + s(desc) + u(w) + u(h) + f(w / h) + s('2.3.4')
    o += u(0) + u(-1) + u(0) * 5 + u(0) + u(0)                   # last two: action count, trigger count
    o += u(len(images) + len(fonts))
    for n, data in images.items():
        o += u(0) + s(n) + u(len(data)) + u(0) + data
    for n, (data, px) in fonts.items():
        o += u(5) + s(n) + u(len(data)) + u(0) + u(1) + u(px) + u(1) + f(1) + u(0) + data
    o += u(1) + u(0xC353) + u(0) * 2 + u(7) + bytes.fromhex(bg) + u(-1) + u(0) + u(1) * 2 + u(0) * 2
    o += u(len(gauges)) + b''.join(gauges)
    return o + u(0) + u(0) + u(1) + s('default_set1.ns') + u(0) * 2


def decode(d, i):
    o = {}
    for k, n, _ in SPEC:
        if k == 's':
            L, = struct.unpack_from('<I', d, i)
            assert L < 5000
            o[n] = d[i + 4:i + 4 + 2 * L].decode('utf-16le')
            i += 4 + 2 * L
        else:
            o[n] = d[i:i + 4].hex() if k == 'c' else struct.unpack_from('<' + {'u': 'i', 'f': 'f'}[k], d, i)[0]
            i += 4
    return o, i


def selftest(root):
    H = (root / 'realdash_haltech/haltech_v4.rd').read_bytes()
    V = (root / 'RealDash-extras/Dashboard-animation-examples/value_anim_example.rd').read_bytes()
    bad = 0
    for lab, d, o in (('image  door warning', H, 0x6b857), ('image  high beam', H, 0x6c96b), ('image  left side', H, 0x4d3a7),
                      ('text   RPM', H, 0x4f483), ('text   odometer', H, 0x64dc3), ('text   boost', H, 0x501a1),
                      ('needle speedo', V, 0x47c00), ('needle rpm', V, 0x4817c)):
        F, e = decode(d, o)
        kind = lab.split()[0]
        n = None
        if kind == 'needle':
            k = d.find(f(.8) + u(0) + f(.03) + f(.05) + u(5) + u(6), e) + 24
            st, sw = struct.unpack_from('<2f', d, k)
            n = dict(tex='needle.png', start=st, sweep=sw, shape=struct.unpack_from('<8f', d, k + 28), ticks=struct.unpack_from('<4i', d, k + 72))
        me = base(**F) + tail(kind, F['tex'], F['font'] if kind == 'text' else '', F['col'] + W6[8:], n, F['shadow'])
        ref = d[o:o + len(me)]
        ok = me == ref
        bad += not ok
        j = next((j for j in range(len(me)) if me[j] != ref[j]), 0)
        print('ok  ' if ok else 'FAIL', lab, len(me), 'bytes', '' if ok else f'diff at base+{j - (e - o)}: mine {me[j - 8:j + 20].hex(" ", 4)} ref {ref[j - 8:j + 20].hex(" ", 4)}')
    return bad


if __name__ == '__main__':
    sys.exit(selftest(Path(sys.argv[1])))
