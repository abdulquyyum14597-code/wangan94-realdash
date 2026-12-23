"""Prepares trimmed RGBA layers for psd.js and a flat composite. Usage: python psd_layers.py <temp dir>"""
import json
import sys
from pathlib import Path
from PIL import Image
from art import *
from render import SAMPLE, LAY

A = HERE.parent / 'assets'
tmp = Path(sys.argv[1])
tmp.mkdir(parents=True, exist_ok=True)
flat = Image.new('RGBA', (W, H), (0, 0, 0, 255))
count = 0


def layer(name, im, x=0, y=0, hidden=False, show=True):
    global count, flat
    bb = im.getchannel('A').getbbox()
    if not bb:
        return None
    im = im.crop(bb)
    x, y = x + bb[0], y + bb[1]
    (tmp / f'{count}.rgba').write_bytes(im.tobytes())
    if show and not hidden:
        c = Image.new('RGBA', (W, H))
        c.paste(im, (x, y))
        flat = Image.alpha_composite(flat, c)
    count += 1
    return dict(name=name, file=f'{count - 1}.rgba', left=x, top=y, w=im.width, h=im.height, hidden=hidden)


o = lambda p: Image.open(p).convert('RGBA')
tree = []
for th in ('night', 'day'):
    names = [n for n, _ in background(th)] + ['lcd_sample_text']
    tree.append(dict(name=f'BACKGROUND {th.upper()}', hidden=th == 'night',
                     children=[layer(n, o(LAY / f'{th}__{n}.png'), show=th == 'day') for n in names]))
for st in ('off', 'on'):
    tree.append(dict(name=f'TELLTALES {st.upper()}', children=[
        layer(f'{n}_{st}', o(A / f'telltales/{n}_{st}.png'), x - ICON // 2, y - ICON // 2) for n, (x, y, _) in TELL.items()]))
for st in ('off', 'on'):
    tree.append(dict(name=f'SHIFT LIGHT {st.upper()}', children=[
        layer(f'shift_{i + 1}_{st}', o(A / f'shift_light/shift_{i + 1}_{st}.png'), *shift_box(i)[:2]) for i in range(len(SHIFT))]))
kids = []
for n, g in DIALS.items():
    im = o(A / f'needles/needle_{n}.png').rotate(-ang(g, SAMPLE[n]), Image.BICUBIC)
    kids.append(layer(f'needle_{n}', im, g['cx'] - im.width // 2, g['cy'] - im.height // 2))
    im = o(A / 'needles' / ({'tach': 'hub_large', 'speed': 'hub_medium', 'boost': 'hub_medium'}.get(n, 'hub_small') + '.png'))
    kids.append(layer(f'hub_{n}', im, g['cx'] - im.width // 2, g['cy'] - im.height // 2))
tree.append(dict(name='NEEDLES', children=kids))
flat.save(tmp / 'flat.png')
(tmp / 'flat.rgba').write_bytes(flat.tobytes())
(tmp / 'tree.json').write_text(json.dumps(dict(w=W, h=H, tree=tree)))
print(count, 'layers')
