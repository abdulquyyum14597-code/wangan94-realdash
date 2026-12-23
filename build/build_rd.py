"""Assembles realdash/Wangan94.rd from the rendered PNGs. Run after render.py."""
import math
import struct
from art import *
import rdfile as rd

A = HERE.parent / 'assets'
OUT = HERE.parent / 'realdash' / 'Wangan94.rd'
BIG = 1e6
# RealDash input ids, from https://realdash.net/manuals/targetid.php
ID = dict(rpm=37, speed=64, boost_psi=84, coolant=14, fuel=170, afr=0, ethanol=93, oil_press=151, odo=310, trip=79, gear=200, lights=186)
MPH = 1.609344
hi = lambda v: dict(warn_hi=v, crit_hi=v, warn_lo=-BIG, crit_lo=-BIG)     # visible above v
lo = lambda v: dict(warn_lo=v, crit_lo=v, warn_hi=BIG, crit_hi=BIG)       # visible below v
SW = dict(hi(.5), vmin=0, vmax=1)
TELLTALE_INPUT = {   # name: (input, thresholds)
    'turn_left': (160, SW), 'turn_right': (161, SW), 'high_beam': (157, SW),
    'shift_light': (37, dict(hi(7500), vmin=0, vmax=9000)),
    'check_engine': (65, SW), 'abs': (273, SW), 'srs_airbag': (272, SW), 'seat_belt': (168, SW),
    'parking_brake': (164, SW), 'door_ajar': (162, SW),
    'low_oil_level': (180, dict(lo(25), vmin=0, vmax=100)),
    'battery': (12, dict(lo(12.2), vmin=0, vmax=16)),
    'oil_pressure': (151, dict(lo(.7), vmin=0, vmax=10)),          # bar
    'coolant_hot': (14, dict(hi(110), vmin=0, vmax=130)),          # Celsius
    'low_fuel': (170, dict(lo(12), vmin=0, vmax=100)),
}
NEEDLES = {'tach': (37, 0, 9000), 'speed': (64, 0, 180 * MPH), 'boost': (84, -15, 30), 'temp': (14, 50, 130), 'fuel': (170, 0, 100)}
DRIVEN = dict(gear=(ID['gear'], 0, 0, -1, 5), afr=(ID['afr'], 1, 0, 0, 30), eth=(ID['ethanol'], 0, 0, 0, 100),
              odo=(ID['odo'], 0, 6, 0, 999999), trip=(ID['trip'], 1, 0, 0, 9999), boost=(ID['boost_psi'], 1, 0, -15, 40),
              oil=(ID['oil_press'], 0, 0, 0, 10))


def rect(x, y, w, h):
    return x / W, y / H, (x + w) / W, (y + h) / H


def build():
    png, G = {}, []

    def img(p, name=None):
        name = name or p.name
        png[name] = p.read_bytes()
        return name

    G.append(rd.image('BG day', img(A / 'backgrounds/bg_day_1920x720.png', 'bg_day.png'), (0, 0, 1, 1)))
    G.append(rd.image('BG night', img(A / 'backgrounds/bg_night_1920x720.png', 'bg_night.png'), (0, 0, 1, 1), 'ffffff00', input=ID['lights'], **SW))
    for i, rpm in enumerate(SHIFT):
        r = rect(*shift_box(i))
        G.append(rd.image(f'Shift {i + 1} off', img(A / f'shift_light/shift_{i + 1}_off.png'), r))
        G.append(rd.image(f'Shift {i + 1} on', img(A / f'shift_light/shift_{i + 1}_on.png'), r, 'ffffff00', input=37, vmin=0, vmax=9000, **hi(rpm)))
    for n, (inp, th) in TELLTALE_INPUT.items():
        x, y, _ = TELL[n]
        r = rect(x - ICON / 2, y - ICON / 2, ICON, ICON)
        G.append(rd.image(f'{n} off', img(A / f'telltales/{n}_off.png'), r))
        G.append(rd.image(f'{n} on', img(A / f'telltales/{n}_on.png'), r, 'ffffff00', input=inp, **th))
    for n, (win, sample, x, size, face, anchor, ghost) in LCD_FIELDS.items():
        inp, dec, dig, a, b = DRIVEN[n]
        _, y, _, h = LCD[win]
        f_, gs, cmap, upm = font(face)
        w = sum(gs[cmap[ord(c)]].width for c in ghost) * size / upm
        x0 = x - w if anchor == 'e' else x - w / 2
        G.append(rd.text(f'LCD {n}', f'{face}.ttf', rect(x0, y + h / 2 - size / 2 + 1, w, size), size, '02162aff', sample, **(RIGHT if anchor == 'e' else {}),
                         input=inp, decimals=dec, digits=dig, vmin=a, vmax=b, **NEVER))
    for n, (inp, a, b) in NEEDLES.items():
        g = DIALS[n]
        half = needle(g['needle'])[0] / 2 / rd.NEEDLE_SCALE
        st, sw = math.radians(g['a0'] % 360), math.radians(g['a1'] - g['a0'])
        G.append(rd.needle(f'Needle {n}', img(A / f'needles/needle_{n}.png'),
                           rect(g['cx'] - half, g['cy'] - half, 2 * half, 2 * half), st, sw, NEEDLE_SHAPE, input=inp, vmin=a, vmax=b, value=a, **NEVER))
    for n, g in DIALS.items():
        hub_, r = {'tach': ('hub_large', 40), 'speed': ('hub_medium', 33), 'boost': ('hub_medium', 33)}.get(n, ('hub_small', 25))
        G.append(rd.image(f'Hub {n}', img(A / f'needles/{hub_}.png'), rect(g['cx'] - r, g['cy'] - r, 2 * r, 2 * r)))
    fonts = {f'{f}.ttf': ((HERE / 'fonts' / f'{f}.ttf').read_bytes(), 54) for f in (D7, D14)}
    return rd.dashboard("Wangan '94", "Digital cluster for an imaginary 1994 twin-turbo coupe. 1920x720. Day/night follows Instrument Panel Lights.",
                        W, H, png, fonts, G), png, G


NEVER = dict(warn_hi=BIG, crit_hi=BIG, warn_lo=-BIG, crit_lo=-BIG)
RIGHT = dict(alignh=0x40000, alignv=0x40000)
NEEDLE_SHAPE = (1, 1, 1, 1, 1, .15, .07, 1)


def verify(data, png, G):
    """Walks the finished file with the reader and confirms every byte is accounted for."""
    i = 12
    def st():
        nonlocal i
        n, = struct.unpack_from('<I', data, i)
        v = data[i + 4:i + 4 + 2 * n].decode('utf-16le')
        i += 4 + 2 * n
        return v
    title, _ = st(), st()
    w, h, _ = struct.unpack_from('<iif', data, i); i += 12
    assert (w, h) == (W, H) and st() == '2.3.4'
    i += 36
    n, = struct.unpack_from('<I', data, i); i += 4
    names = set()
    for _ in range(n):
        t, = struct.unpack_from('<I', data, i); i += 4
        names.add(st())
        size, zero = struct.unpack_from('<II', data, i); i += 8
        assert zero == 0
        i += size + (20 if t == 5 else 0)
    assert struct.unpack_from('<II', data, i) == (1, 0xC353)
    i += 48
    n, = struct.unpack_from('<I', data, i); i += 4
    assert n == len(G)
    for blob in G:
        f, _ = rd.decode(data, i)
        assert data[i:i + len(blob)] == blob
        for ref in (f['tex'], f['font']):
            assert not ref or ref in names, ref
        i += len(blob)
    i += 12
    assert st() == 'default_set1.ns' and i + 8 == len(data), (i, len(data))
    return title, n, len(names)


if __name__ == '__main__':
    data, png, G = build()
    print('verified:', verify(data, png, G))
    OUT.write_bytes(data)
    print(OUT.name, f'{len(data) / 1024:.0f} KB')
