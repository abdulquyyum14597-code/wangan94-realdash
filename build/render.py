"""Renders every PNG asset, the layered master SVG and layer PNGs for the PSD.
Run: python render.py"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
from art import *

ROOT = HERE.parent
A = ROOT / 'assets'
LAY = HERE / 'layers'


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'


def lcd_sample(theme):
    t = THEME[theme]
    o = []
    for win, s, x, size, face, an, _ in LCD_FIELDS.values():
        _, y, _, h = LCD[win]
        o.append(text(s, x, y + h / 2 + 1, size, t['lcd_text'], face, an))
    return ''.join(o)


def jobs():
    """(relative path, w, h, svg body)"""
    J = []
    for th in THEME:
        L = background(th)
        J.append((A / 'backgrounds' / f'bg_{th}_1920x720.png', W, H, defs(th) + ''.join(b for _, b in L)))
        J += [(LAY / f'{th}__{n}.png', W, H, defs(th) + b) for n, b in L]
        J.append((LAY / f'{th}__lcd_sample_text.png', W, H, lcd_sample(th)))
    for n, g in DIALS.items():
        s, b = needle(g['needle'], {'tach': 10, 'speed': 8, 'boost': 8}.get(n, 6))
        J.append((A / 'needles' / f'needle_{n}.png', s, s, b))
        # RealDash's needle gauge takes a narrow strip and rotates it itself; same artwork, cropped around the pivot axis
        x, y, w, h = strip_box(g['needle'], s)
        J.append((A / 'needles' / 'realdash_strip' / f'needle_{n}.png', w, h, f'<g transform="translate({-x} {-y})">{b}</g>'))
    for n, r in (('hub_large', 30), ('hub_medium', 23), ('hub_small', 15)):
        s, b = hub(r)
        J.append((A / 'needles' / f'{n}.png', s, s, b))
    for n in TELL:
        for on in (1, 0):
            J.append((A / 'telltales' / f'{n}_{"on" if on else "off"}.png', ICON, ICON, telltale(n, on)))
    for i in range(len(SHIFT)):
        b, col = shift_seg(i)
        x, y, w, h = shift_box(i)
        glow = f'<defs><filter id="sg" filterUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}"><feGaussianBlur stdDeviation="4"/></filter></defs>'
        on = glow + f'<g transform="translate({-x} {-y})"><g filter="url(#sg)">{b.format(c=col)}</g>{b.format(c=col)}</g>'
        off = f'<g transform="translate({-x} {-y})" opacity=".07">{b.format(c="#fff")}</g>'
        J.append((A / 'shift_light' / f'shift_{i + 1}_on.png', w, h, on))
        J.append((A / 'shift_light' / f'shift_{i + 1}_off.png', w, h, off))
    for th in THEME:
        for s in 'RN12345':
            J.append((A / 'gear' / f'gear_{s}_{th}.png', 92, 104, text(s, 46, 53, 74, THEME[th]['lcd_text'], D14)))
    return J


def master():
    """One SVG with a named group per layer (Illustrator and Inkscape read these as layers)."""
    def lay(name, body, hide=False, tf=''):
        return (f'<g id="{name}" inkscape:groupmode="layer" inkscape:label="{name}"'
                f'{" style=\"display:none\"" if hide else ""}{f" transform=\"{tf}\"" if tf else ""}>{body}</g>\n')
    o = []
    for th in ('night', 'day'):
        o.append(lay(f'BG_{th.upper()}', defs(th) + ''.join(lay(f'{th}_{n}', b) for n, b in background(th))
                     + lay(f'{th}_lcd_sample_text', lcd_sample(th)), th == 'night'))
    tt = ''
    for st in (0, 1):
        body = ''
        for n, (x, y, _) in TELL.items():
            body += lay(f'{n}_{"on" if st else "off"}', telltale(n, st).replace('tg"', f'tg_{n}"').replace('#tg)', f'#tg_{n})'),
                        tf=f'translate({x - ICON / 2} {y - ICON / 2})')
        tt += lay('TELLTALES_' + ('ON' if st else 'OFF'), body)
    o.append(tt)
    segs = [shift_seg(i) for i in range(len(SHIFT))]
    o.append(lay('SHIFT_LIGHT', ''.join(lay(f'shift_{i + 1}', b.format(c=c)) for i, (b, c) in enumerate(segs))))
    nd = ''
    for n, g in DIALS.items():
        s, b = needle(g['needle'], {'tach': 10, 'speed': 8, 'boost': 8}.get(n, 6))
        b = b.replace('"ng"', f'"ng_{n}"').replace('#ng)', f'#ng_{n})').replace('"nb"', f'"nb_{n}"').replace('#nb)', f'#nb_{n})')
        a = ang(g, SAMPLE[n])
        nd += lay(f'needle_{n}', b, tf=f'translate({g["cx"] - s / 2} {g["cy"] - s / 2}) rotate({a:.2f} {s / 2} {s / 2})')
        r = {'tach': 30, 'speed': 23, 'boost': 23}.get(n, 15)
        s, b = hub(r)
        b = b.replace('"h"', f'"h_{n}"').replace('#h)', f'#h_{n})').replace('"hs"', f'"hs_{n}"').replace('#hs)', f'#hs_{n})')
        nd += lay(f'hub_{n}', b, tf=f'translate({g["cx"] - s / 2} {g["cy"] - s / 2})')
    o.append(lay('NEEDLES', nd))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
            f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n{"".join(o)}</svg>')


def shoot(part):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': W, 'height': H})
        for path, w, h, body in part:
            path.parent.mkdir(parents=True, exist_ok=True)
            s = body if body.startswith('<svg') else svg(w, h, body)
            pg.set_content(f'<body style="margin:0;background:transparent;overflow:hidden">{s}')
            pg.screenshot(path=str(path), clip=dict(x=0, y=0, width=w, height=h), omit_background=True)
        b.close()


def write_manifest():
    m = dict(canvas=[W, H], needles={}, telltales={}, shift_light={}, lcd_windows={k: list(v) for k, v in LCD.items()})
    for n, g in DIALS.items():
        s = needle(g['needle'])[0]
        m['needles'][n] = dict(file=f'needles/needle_{n}.png', canvas=s, x=g['cx'] - s // 2, y=g['cy'] - s // 2, pivot=[g['cx'], g['cy']],
                               min=g['v0'], max=g['v1'], angle_min=g['a0'], angle_max=g['a1'])
    for n, (x, y, _) in TELL.items():
        m['telltales'][n] = dict(on=f'telltales/{n}_on.png', off=f'telltales/{n}_off.png', x=x - ICON // 2, y=y - ICON // 2, size=ICON)
    for i, r in enumerate(SHIFT):
        x, y, w, h = shift_box(i)
        m['shift_light'][i + 1] = dict(on=f'shift_light/shift_{i + 1}_on.png', off=f'shift_light/shift_{i + 1}_off.png', x=x, y=y, w=w, h=h, rpm=r)
    (A / 'manifest.json').write_text(json.dumps(m, indent=1))


SAMPLE = dict(tach=6450, speed=92, boost=18.4, temp=88, fuel=64)

if __name__ == '__main__':
    J = jobs()
    m = master()
    (ROOT / 'source').mkdir(exist_ok=True)
    (ROOT / 'source' / 'wangan94_master.svg').write_text(m, encoding='utf8')
    J.append((ROOT / 'preview' / 'layout_all_on_day.png', W, H, m))
    J.append((ROOT / 'preview' / 'layout_all_on_night.png', W, H,
              m.replace('inkscape:label="BG_NIGHT" style="display:none"', 'inkscape:label="BG_NIGHT"').replace('inkscape:label="BG_DAY"', 'inkscape:label="BG_DAY" style="display:none"')))
    if len(sys.argv) > 1:   # optional path filter, e.g. python render.py needle
        J = [j for j in J if sys.argv[1] in str(j[0])]
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(shoot, [J[i::3] for i in range(3)]))
    print(len(J), 'files')
    write_manifest()
