"""Plays a drive cycle over the RealDash CAN protocol ('44' frames) on TCP, so the cluster can be checked without a car.

  python simulator.py            serve on port 35000; add a RealDash CAN / WiFi-LAN connection with this PC's address
  python simulator.py --check    encode the cycle, decode it through wangan94_can.xml and compare
"""
import math
import re
import socket
import struct
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

LOOP = 40.0
PEAK = [0, 38, 62, 92, 124, 160]      # mph at 7600 rpm in each gear


def state(t):
    """Vehicle state t seconds into a 40 s loop."""
    t %= LOOP
    s = dict(rpm=850, mph=0, gear=0, psi=-9.5, afr=14.7, oil=1.6, cool=88, fuel=64, eth=82, volt=14.1, oil_lvl=90, rev=0, left=0, right=0,
             beam=0, night=0, brake=0, door=0, belt=0, srs=0, abs=0, cel=0)
    if t < 2.5:                                       # bulb check
        s.update(rpm=0, psi=0, oil=0, volt=11.9, oil_lvl=0, brake=1, door=1, belt=1, srs=1, abs=1, cel=1, fuel=5)
    elif t < 5:
        s.update(belt=int(t < 3.5), brake=int(t < 4.5), rev=int(t > 4))
    elif t < 21:                                      # pull through 1-5
        k = (t - 5) / 3.2
        g = min(int(k) + 1, 5)
        f = k - g + 1
        r0 = 1200 if g == 1 else 7600 * PEAK[g - 1] / PEAK[g]
        s.update(gear=g, rpm=r0 + (7650 - r0) * f, psi=min(21, -4 + 34 * f), afr=11.6 + .5 * (1 - f), oil=3 + 2 * f, cool=88 + g)
        s['mph'] = s['rpm'] / 7600 * PEAK[g]
    elif t < 36:                                      # night cruise
        mph = 160 - (t - 21) * 8 if t < 33 else 64
        s.update(gear=5, mph=mph, rpm=7600 * mph / 160, psi=-6 + 2 * math.sin(t), night=1, beam=int(26 < t < 31), oil=3.2,
                 left=int(t > 31 and t % .7 < .35))
    else:
        mph = 64 * (1 - (t - 36) / 4)
        s.update(gear=2 if mph > 12 else 0, mph=mph, rpm=max(850, 7600 * mph / 62), night=1, right=int(t % .7 < .35))
    return s


def frames(s):
    u8 = lambda v: max(0, min(255, round(v)))
    kpa = 101.3 + s['psi'] * 6.894757
    lo = sum(s[n] << i for i, n in enumerate(('left', 'right', 'beam', 'night', 'brake', 'door', 'belt', 'srs')))
    hi = sum(s[n] << i for i, n in enumerate(('rev', 'abs', 'cel')))
    return [(0x600, struct.pack('<HBbHH', round(s['rpm']), 0, 30, round(kpa), 0)),
            (0x602, struct.pack('<HBBBBh', round(s['mph'] * 1.609344), 0, 0, u8(s['oil'] / .0625), 0, round(s['cool']))),
            (0x603, struct.pack('<BBB5x', 0, 0, u8(s['afr'] / 14.7 / .0078125))),
            (0x700, struct.pack('<BBBBB3x', lo, hi, u8(s['fuel']), u8(s['oil_lvl']), u8(s['eth']))),
            (0x604, struct.pack('<BBHHH', s['gear'], 0, round(s['volt'] / .027), 0, 0))]


def packet(fid, data):
    assert len(data) == 8
    return b'\x44\x33\x22\x11' + struct.pack('<I', fid) + data


def check():
    root = ET.parse(Path(__file__).with_name('wangan94_can.xml')).getroot()
    spec = {int(f.get('id'), 16): f for f in root.iter('frame')}
    want = {37: ('rpm', 1, 1), 64: ('mph', 1.609344, 1), 151: ('oil', 1, .07), 14: ('cool', 1, 1), 0: ('afr', 1, .1), 160: ('left', 1, 0),
            161: ('right', 1, 0), 157: ('beam', 1, 0), 186: ('night', 1, 0), 164: ('brake', 1, 0), 162: ('door', 1, 0), 168: ('belt', 1, 0),
            272: ('srs', 1, 0), 159: ('rev', 1, 0), 273: ('abs', 1, 0), 65: ('cel', 1, 0), 170: ('fuel', 1, 1), 180: ('oil_lvl', 1, 1),
            93: ('eth', 1, 1), 12: ('volt', 1, .03)}
    n = 0
    for step in range(int(LOOP * 10)):
        s, seen = state(step / 10), {}
        for fid, data in frames(s):
            for v in spec[fid].iter('value'):
                o, L = int(v.get('offset')), int(v.get('length'))
                raw = int.from_bytes(data[o:o + L], 'little', signed=v.get('signed') == 'true')
                expr = re.sub(r'ID(\d+)', lambda m: str(seen[int(m[1])]), v.get('conversion', 'V'))
                val = eval(expr, {'__builtins__': {}}, {'V': raw})       # our own file, plain arithmetic only
                seen[int(v.get('targetId'))] = int(val) & 1 if v.get('units') == 'bit' else val
        for tid, (key, k, tol) in want.items():
            assert abs(seen[tid] - s[key] * k) <= tol + 1e-6, (step / 10, tid, key, seen[tid], s[key] * k)
            n += 1
        assert seen[200] == (-1 if s['rev'] else s['gear'])
        assert abs((seen[31] - 101.3) / 6.894757 - s['psi']) < .1
    print(f'ok: {n} decoded values match over {LOOP:.0f} s')


def serve(port=35000):
    with socket.create_server(('0.0.0.0', port)) as srv:
        print(f'RealDash CAN simulator on port {port}, Ctrl+C to stop')
        while True:
            c, addr = srv.accept()
            print('connected', addr)
            t0 = time.time()
            try:
                with c:
                    while True:
                        c.sendall(b''.join(packet(*f) for f in frames(state(time.time() - t0))))
                        time.sleep(.03)
            except OSError:
                print('disconnected')


if __name__ == '__main__':
    check() if '--check' in sys.argv else serve()
