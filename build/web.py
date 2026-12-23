"""Builds web/ : a folder that runs from disk or any static host."""
import json, shutil
from art import *
from build_rd import LCD_FIELDS, D7, D14
ROOT = HERE.parent; WEB = ROOT / 'web'
WEB.mkdir(exist_ok=True)
if (WEB / 'assets').exists(): shutil.rmtree(WEB / 'assets')
shutil.copytree(ROOT / 'assets', WEB / 'assets', ignore=shutil.ignore_patterns('realdash_strip', 'gear', 'manifest.json'))
(WEB / 'fonts').mkdir(exist_ok=True)
for f in (D7, D14): shutil.copy(HERE / 'fonts' / f'{f}.ttf', WEB / 'fonts')
shutil.copy(HERE / 'web.html', WEB / 'index.html')
L = json.loads((ROOT / 'assets/manifest.json').read_text())
L['text'] = []
for n, (win, sample, x, size, face, anchor, ghost) in LCD_FIELDS.items():
    _, y, _, h = LCD[win]
    f, gs, cmap, upm = font(face)
    w = sum(gs[cmap[ord(c)]].width for c in ghost) * size / upm
    L['text'].append(dict(name=n, x=round(x - w if anchor == 'e' else x - w / 2, 2), y=y + h / 2 + 1 - size / 2, w=round(w, 2), size=size, font='D14' if face == D14 else 'D7'))
L['hubs'] = []
for n, g in DIALS.items():
    f, r = {'tach': ('hub_large', 40), 'speed': ('hub_medium', 33), 'boost': ('hub_medium', 33)}.get(n, ('hub_small', 25))
    L['hubs'].append(dict(file=f'needles/{f}.png', x=g['cx'] - r, y=g['cy'] - r, size=2 * r))
L['map'] = [['Tach, shift lights', 'EMU Black 0x600', 37], ['Speed', 'EMU Black 0x602', 64], ['Boost', 'from MAP, 0x600', 84], ['AFR', 'EMU Black 0x603', 0],
            ['Oil pressure', 'EMU Black 0x602', 151], ['Gear N, 1 to 5', 'EMU Black 0x604', 200], ['Reverse', 'switch, bridge 0x700', 159],
            ['Seat belt', 'switch, bridge 0x700', 168], ['Night background', 'panel lights, 0x700', 186]]
(WEB / 'layout.js').write_text('window.LAYOUT=' + json.dumps(L, indent=1) + '\n')
print('web/ built')
