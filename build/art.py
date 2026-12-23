"""Wangan '94: geometry and vector artwork. Every asset, the master SVG and the
RealDash file are derived from the numbers in this file.

Angles are clockwise degrees with 0 at 12 o'clock."""
import math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = Path(__file__).parent
W, H = 1920, 720

TACH = dict(cx=960, cy=356, r=296, a0=-135, a1=135, v0=0, v1=9000, needle=236)
SPEED = dict(cx=440, cy=392, r=212, a0=-135, a1=135, v0=0, v1=180, needle=166)
BOOST = dict(cx=1480, cy=392, r=212, a0=-135, a1=135, v0=-15, v1=30, needle=166)
TEMP = dict(cx=176, cy=392, r=108, a0=-130, a1=-50, v0=50, v1=130, needle=94)   # C at the bottom, H at the top
FUEL = dict(cx=1744, cy=392, r=108, a0=130, a1=50, v0=0, v1=100, needle=94)     # E at the bottom, F at the top
DIALS = dict(tach=TACH, speed=SPEED, boost=BOOST, temp=TEMP, fuel=FUEL)

# LCD windows: x, y, w, h (top left)
LCD = dict(
    gear=(914, 440, 92, 104),
    ecu=(842, 566, 236, 38),
    odo=(368, 478, 144, 32), trip=(376, 520, 128, 28),
    boost=(1410, 474, 140, 38), oil=(1410, 520, 140, 30),
)
REDLINE = 7500
SHIFT = [6000, 6300, 6600, 6900, 7100, 7300, 7500, 7600, 7700]   # rpm at which each segment lights
SHIFT_R, SHIFT_HALF = 318, 32

RED, AMBER, GREEN, BLUE = '#ff3b24', '#ffa21f', '#2fe07a', '#3f8cff'
ICON = 68
TELL = {  # name: (cx, cy, colour)
    'turn_left': (624, 84, GREEN), 'high_beam': (548, 84, BLUE),
    'turn_right': (1296, 84, GREEN), 'shift_light': (1372, 84, RED),
    'check_engine': (284, 662, AMBER), 'abs': (362, 662, AMBER), 'low_oil_level': (440, 662, AMBER),
    'srs_airbag': (518, 662, RED), 'seat_belt': (596, 662, RED),
    'parking_brake': (1324, 662, RED), 'door_ajar': (1402, 662, RED), 'battery': (1480, 662, RED),
    'oil_pressure': (1558, 662, RED), 'coolant_hot': (1636, 662, RED),
    'low_fuel': (1744, 532, AMBER),
}

THEME = {
    'day': dict(num='#fff3dc', minor='#e9dcc2', sub='#ffb347', red='#ff4a2e', face0='#17191c', face1='#08090a',
                panel0='#1b1d20', panel1='#0a0b0c', ring='#8d9196', ring2='#3a3d41', glow=2.2, glow_o=.35,
                lcd0='#ffc562', lcd1='#f09a2a', ghost=.10, lcd_text='#2a1602'),
    'night': dict(num='#f39a35', minor='#b96d1e', sub='#a35f1a', red='#d92f16', face0='#070605', face1='#020202',
                  panel0='#050505', panel1='#010101', ring='#2c2a28', ring2='#141312', glow=4.5, glow_o=.55,
                  lcd0='#b86b18', lcd1='#8a4a0c', ghost=.12, lcd_text='#1a0c00'),
}

_fonts = {}


def font(name):
    if name not in _fonts:
        f = TTFont(HERE / 'fonts' / f'{name}.ttf')
        _fonts[name] = (f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm)
    return _fonts[name]


def text(s, x, y, size, fill, face='ArchivoGauge-Medium', anchor='m', track=0, slant=0, extra=''):
    """Text as an outlined path, vertically centred on y using cap height."""
    f, gs, cmap, upm = font(face)
    k = size / upm
    adv = [gs[cmap[ord(c)]].width * k + track for c in s]
    total = sum(adv) - track
    px = x - {'m': total / 2, 's': 0, 'e': total}[anchor]
    cap = (getattr(f['OS/2'], 'sCapHeight', 0) or upm * .7) * k if 'DSEG' not in face else size
    d = []
    for c, a in zip(s, adv):
        pen = SVGPathPen(gs, ntos=lambda v: f'{v:.2f}'.rstrip('0').rstrip('.'))
        gs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, slant * k, -k, px - slant * cap / 2, y + cap / 2)))
        d.append(pen.getCommands())
        px += a
    return f'<path d="{" ".join(d)}" fill="{fill}" {extra}/>'


def pol(cx, cy, r, a):
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def ang(g, v):
    return g['a0'] + (v - g['v0']) / (g['v1'] - g['v0']) * (g['a1'] - g['a0'])


def tick(g, a, r0, r1, w, col):
    x0, y0 = pol(g['cx'], g['cy'], r0, a)
    x1, y1 = pol(g['cx'], g['cy'], r1, a)
    return f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{col}" stroke-width="{w}"/>'


def arc(cx, cy, r, a0, a1, w, col, extra=''):
    if a1 < a0:
        a0, a1 = a1, a0
    x0, y0 = pol(cx, cy, r, a0)
    x1, y1 = pol(cx, cy, r, a1)
    return (f'<path d="M{x0:.2f} {y0:.2f}A{r} {r} 0 {int(a1 - a0 > 180)} 1 {x1:.2f} {y1:.2f}" fill="none" '
            f'stroke="{col}" stroke-width="{w}" {extra}/>')


def scale(g, step_major, step_minor, label, size, t, r_lab, redfrom=None, wmaj=5, lmaj=20, lmin=11, wmin=2.2):
    o, r = [], g['r'] - 14
    n = round((g['v1'] - g['v0']) / step_minor)
    per = round(step_major / step_minor)
    for i in range(n + 1):
        v = g['v0'] + i * step_minor
        red = redfrom is not None and v >= redfrom
        major = i % per == 0
        a = ang(g, v)
        o.append(tick(g, a, r, r - (lmaj if major else lmin), wmaj if major else wmin,
                      t['red'] if red else t['num'] if major else t['minor']))
        if major and label(v):
            x, y = pol(g['cx'], g['cy'], r_lab, a)
            o.append(text(label(v), x, y, size, t['red'] if red else t['num'], slant=.10))
    return ''.join(o)


def sub_scale(g, conv, vals, r, size, t, labels):
    """Secondary inner scale (km/h, bar)."""
    o = []
    for v in vals:
        a = ang(g, conv(v))
        o.append(tick(g, a, r + 7, r, 1.8, t['sub']))
        if v in labels:
            x, y = pol(g['cx'], g['cy'], r - 13, a)
            o.append(text(labels[v], x, y, size, t['sub'], slant=.10))
    return ''.join(o)


def defs(theme):
    t = THEME[theme]
    return f'''<defs>
<radialGradient id="face_{theme}" cx=".5" cy=".38" r=".7"><stop offset="0" stop-color="{t['face0']}"/><stop offset="1" stop-color="{t['face1']}"/></radialGradient>
<linearGradient id="panel_{theme}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['panel0']}"/><stop offset=".55" stop-color="{t['panel1']}"/><stop offset="1" stop-color="{t['panel1']}"/></linearGradient>
<linearGradient id="ring_{theme}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['ring']}"/><stop offset=".5" stop-color="{t['ring2']}"/><stop offset="1" stop-color="{t['ring']}" stop-opacity=".55"/></linearGradient>
<linearGradient id="lcd_{theme}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['lcd0']}"/><stop offset="1" stop-color="{t['lcd1']}"/></linearGradient>
<filter id="el_{theme}" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="{t['glow']}" result="b"/><feComponentTransfer in="b" result="g"><feFuncA type="linear" slope="{t['glow_o'] * 2}"/></feComponentTransfer><feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>'''


def lcd_box(box, theme, ghosts=()):
    x, y, w, h = box
    t = THEME[theme]
    o = [f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="5" fill="#000" stroke="{t["ring2"]}" stroke-width="1.5"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="url(#lcd_{theme})"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="4" fill="#000" opacity=".28"/>']
    for s, gx, size, face, anchor in ghosts:
        o.append(text(s, gx, y + h / 2 + 1, size, t['lcd_text'], face, anchor, extra=f'opacity="{t["ghost"]}"'))
    return ''.join(o)


# LCD copy: (window, input-driven?, sample text, x, size, face, anchor, ghost)
D7, D14, AG = 'DSEG7Classic-Bold', 'DSEG14Classic-Bold', 'ArchivoGauge-SemiBold'
LCD_FIELDS = dict(
    gear=('gear', '3', 960, 74, D14, 'm', '8'),
    afr=('ecu', '11.8', 948, 22, D7, 'e', '88.8'),
    eth=('ecu', '82', 1052, 22, D7, 'e', '88'),
    odo=('odo', '137958', 505, 17, D7, 'e', '888888'),
    trip=('trip', '204.6', 497, 16, D7, 'e', '888.8'),
    boost=('boost', '18.4', 1512, 24, D7, 'e', '188.8'),
    oil=('oil', '64', 1512, 18, D7, 'e', '188'),
)
LCD_LABELS = [('ecu', 'AFR', 852, 15, 's'), ('ecu', 'E', 1002, 17, 's'), ('ecu', '%', 1071, 15, 'e'),
              ('odo', 'ODO', 374, 10, 's'), ('trip', 'TRIP', 382, 9.5, 's'),
              ('boost', 'PSI', 1544, 11, 'e'), ('oil', 'OIL', 1416, 11, 's'), ('oil', 'PSI', 1544, 11, 'e')]


def background(theme):
    """Returns an ordered list of (layer name, svg fragment)."""
    t = THEME[theme]
    L = []
    L.append(('panel', f'<rect width="{W}" height="{H}" fill="#000"/>'
              f'<path d="M36 700V250C60 120 190 34 420 20H1500C1730 34 1860 120 1884 250V700Z" fill="url(#panel_{theme})" stroke="{t["ring2"]}" stroke-width="1.5"/>'))
    faces = []
    for g in (SPEED, BOOST, TACH):
        cx, cy, r = g['cx'], g['cy'], g['r']
        faces.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 9}" fill="#000"/><circle cx="{cx}" cy="{cy}" r="{r + 4}" fill="url(#face_{theme})" stroke="url(#ring_{theme})" stroke-width="4"/>')
        for k in range(1, 9):   # faint turned-metal grooves
            faces.append(f'<circle cx="{cx}" cy="{cy}" r="{r * .62 * k / 8:.1f}" fill="none" stroke="#fff" stroke-opacity="{.022 if theme == "day" else .008}" stroke-width="1"/>')
    L.append(('dial_faces', ''.join(faces)))

    s = [arc(TACH['cx'], TACH['cy'], TACH['r'] - 14, -135, ang(TACH, REDLINE), 2, t['minor']),
         arc(TACH['cx'], TACH['cy'], TACH['r'] - 11, ang(TACH, REDLINE), 135, 8, t['red'])]
    s.append(scale(TACH, 1000, 200, lambda v: str(int(v // 1000)), 46, t, 226, REDLINE, 7, 26, 13, 2.6))
    s.append(text('x1000 r/min', 960, 252, 17, t['minor'], track=.6))
    s.append(text('TWIN TURBO', 960, 224, 13, t['sub'], AG, track=4, slant=.18))
    L.append(('tachometer', f'<g filter="url(#el_{theme})">{"".join(s)}</g>'))

    s = [arc(SPEED['cx'], SPEED['cy'], SPEED['r'] - 14, -135, 135, 1.6, t['minor']),
         scale(SPEED, 20, 5, lambda v: str(int(v)), 23, t, 149, None, 4.6, 19, 9),
         sub_scale(SPEED, lambda k: k / 1.609344, range(0, 281, 20), 110, 10.5, t, {k: str(k) for k in range(40, 281, 40)}),
         text('MPH', 440, 332, 15, t['num'], track=1), text('km/h', 440, 351, 11.5, t['sub'], track=.5)]
    L.append(('speedometer', f'<g filter="url(#el_{theme})">{"".join(s)}</g>'))

    s = [arc(BOOST['cx'], BOOST['cy'], BOOST['r'] - 14, -135, ang(BOOST, 24), 1.6, t['minor']),
         arc(BOOST['cx'], BOOST['cy'], BOOST['r'] - 12, ang(BOOST, 24), 135, 6, t['red']),
         scale(BOOST, 5, 1, lambda v: f'{int(v)}'.replace('-', '−') if v < 0 else str(int(v)), 23, t, 149, 24, 4.6, 19, 9),
         sub_scale(BOOST, lambda b: b * 14.5038, [x / 4 for x in range(-4, 9)], 110, 10.5, t,
                   {-1: '−1', 0: '0', 1: '1', 2: '2'}),
         text('BOOST', 1480, 332, 15, t['num'], track=1), text('PSI / bar', 1480, 351, 11.5, t['sub'], track=.5)]
    L.append(('boost_gauge', f'<g filter="url(#el_{theme})">{"".join(s)}</g>'))

    s = []
    for g, lo, hi, warn in ((TEMP, 'C', 'H', .875), (FUEL, 'E', 'F', None)):
        cx, cy, r = g['cx'], g['cy'], g['r']
        for i in range(9):
            a = g['a0'] + (g['a1'] - g['a0']) * i / 8
            red = (g is TEMP and i >= 7) or (g is FUEL and i == 0)
            s.append(tick(g, a, r, r - (17 if i % 4 == 0 else 9), 5 if i % 4 == 0 else 2.4, t['red'] if red else t['num']))
        s.append(arc(cx, cy, r + 5, g['a0'], g['a1'], 1.6, t['minor']))
        for a, lab in ((g['a0'], lo), (g['a1'], hi)):
            x, y = pol(cx, cy, r + 1, a + (-13 if a > 0 else 13) * (1 if abs(a) > 90 else -1) * -1)
            s.append(text(lab, x, y, 24, t['num'], slant=.10))
    s.append(f'<g transform="translate(152 498) scale(.86)">{icon("coolant_hot", t["num"])}</g>')
    s.append(f'<g transform="translate(1720 456) scale(.86)">{icon("fuel_pump", t["num"])}</g>')
    L.append(('temp_fuel', f'<g filter="url(#el_{theme})">{"".join(s)}</g>'))

    o = []
    for name, box in LCD.items():
        gh = [(f[6], f[2], f[3], f[4], f[5]) for f in LCD_FIELDS.values() if f[0] == name]
        o.append(lcd_box(box, theme, gh))
    for win, s_, x, size, an in LCD_LABELS:
        _, y, _, h = LCD[win]
        o.append(text(s_, x, y + h / 2 + 1, size, t['lcd_text'], AG, an))
    o.append(text('GEAR', 960, 429, 11, t['sub'], AG, track=2))
    L.append(('lcd_windows', ''.join(o)))
    return L


def needle(length, width=7.5):
    """Needle pointing up, pivot in the exact centre of a square canvas."""
    c = math.ceil(length / 16) * 16 + 24
    w, tail = width / 2, length * .1
    shape = f'M{c - w} {c + tail}L{c - w * .32} {c - length}Q{c} {c - length - 2.5} {c + w * .32} {c - length}L{c + w} {c + tail}Z'
    core = f'M{c - w * .34} {c}L{c - .5} {c - length + 5}L{c + .5} {c - length + 5}L{c + w * .34} {c}Z'
    svg = (f'<defs><filter id="ng" x="-400%" y="-10%" width="900%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>'
           f'<linearGradient id="nb" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#d8240c"/><stop offset="1" stop-color="#ff5a2a"/></linearGradient></defs>'
           f'<path d="{shape}" fill="#ff2a08" opacity=".75" filter="url(#ng)"/><path d="{shape}" fill="url(#nb)"/>'
           f'<path d="{core}" fill="#ffd9b0" opacity=".85"/>')
    return 2 * c, svg


def hub(r):
    c = r + 10
    return 2 * c, (f'<defs><radialGradient id="h" cx=".4" cy=".3" r=".8"><stop offset="0" stop-color="#3c3f43"/><stop offset=".6" stop-color="#17181a"/><stop offset="1" stop-color="#060606"/></radialGradient>'
                   f'<filter id="hs" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.5"/></filter></defs>'
                   f'<circle cx="{c}" cy="{c + 2}" r="{r}" fill="#000" opacity=".8" filter="url(#hs)"/><circle cx="{c}" cy="{c}" r="{r}" fill="url(#h)" stroke="#000" stroke-width="1.5"/>'
                   f'<circle cx="{c}" cy="{c}" r="{r * .8:.1f}" fill="none" stroke="#fff" stroke-opacity=".07"/>')


def shift_seg(i):
    n = len(SHIFT)
    step = 2 * SHIFT_HALF / n
    a = -SHIFT_HALF + step * i
    col = GREEN if i < 3 else AMBER if i < 6 else RED
    return arc(TACH['cx'], TACH['cy'], SHIFT_R, a + .7, a + step - .7, 9, '{c}'), col


def shift_box(i):
    step = 2 * SHIFT_HALF / len(SHIFT)
    a = -SHIFT_HALF + step * i
    pts = [pol(TACH['cx'], TACH['cy'], SHIFT_R + d, a + step * k / 4) for k in range(5) for d in (-5, 5)]
    x0, y0 = int(min(p[0] for p in pts)) - 16, int(min(p[1] for p in pts)) - 16
    return x0, y0, int(max(p[0] for p in pts)) + 17 - x0, int(max(p[1] for p in pts)) + 17 - y0


def strip_box(length, canvas):
    """x, y, w, h of the needle strip: 24 px wide each side, from the glow above the tip to 24 px behind the pivot."""
    c = canvas // 2
    return c - 24, c - length - 20, 48, length + 20 + 24


def icon(name, c):
    """48 x 48 line icons drawn for this project."""
    s = f'fill="none" stroke="{c}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"'
    f = f'fill="{c}"'
    I = {
        'turn_left': f'<path d="M4 24L22 8V17H44V31H22V40Z" {f}/>',
        'turn_right': f'<path d="M44 24L26 8V17H4V31H26V40Z" {f}/>',
        'high_beam': f'<path d="M25 9C38 9 44 16 44 24S38 39 25 39C28 30 28 18 25 9Z" {f}/><path d="M4 12H20M4 20H21.5M4 28H21.5M4 36H20" {s}/>',
        'check_engine': f'<path d="M14 18H18V13H31V18H35L39 22V26H42V20H45V36H42V31H39V37H22L16 32H11V37H8V21H11V26H14Z" {s}/><path d="M24.5 8.5V13M18.5 8.5H30.5" {s}/><path d="M27 19.5L21.5 27H26L23.5 33L30 25.5H25.6Z" {f}/>',
        'low_oil_level': f'<path d="M4 17L10 15L14 19H21V15H17M21 15H25M21 19H30L43 14L31 31H14V22" {s}/><path d="M44 19C46.3 22.4 46 25 44 25S41.700 22.4 44 19Z" {f}/><path d="M8 39Q12 35 16 39T24 39T32 39T40 39" {s}/>',
        'oil_pressure': f'<path d="M4 20L10 18L14 22H21V18H17M21 18H25M21 22H30L43 17L31 34H14V25" {s}/><path d="M44 23C46.600 27 46.300 30 44 30S41.400 27 44 23Z" {f}/>',
        'battery': f'<path d="M6 15H42V37H6Z" {s}/><path d="M10 10H17V15H10ZM31 10H38V15H31Z" {f}/><path d="M12 25H19M29 25H36M32.500 21.500V28.500" {s}/>',
        'door_ajar': f'<path d="M17 8H31L34 17V38Q34 41 31 41H17Q14 41 14 38V17Z" {s}/><path d="M17 17H31M17 32H31" {s}/><path d="M14 20L4 28M34 20L44 28" {s}/>',
        'seat_belt': f'<circle cx="24" cy="9" r="5" {f}/><path d="M16 17H32Q35 17 35 20V33H31V41H17V33H13V20Q13 17 16 17Z" {f}/><path d="M32 16.500L14.500 34" fill="none" stroke="#000" stroke-width="3.400"/><path d="M36 13L31.500 17.500" {s}/>',
        'srs_airbag': f'<circle cx="14" cy="10" r="4.800" {f}/><path d="M10 17Q15 16 17.500 20L23 27H31V31.500H21L17 28V35L28 36V41H12Q9 41 9 37V20Z" {f}/><circle cx="33" cy="17" r="8.500" {s}/>',
        'parking_brake': f'<circle cx="24" cy="24" r="12.500" {s}/><path d="M24 17V26" {s}/><circle cx="24" cy="31" r="1.900" {f}/><path d="M9.500 11A19.500 19.500 0 0 0 9.500 37M38.500 11A19.500 19.500 0 0 1 38.500 37" {s}/>',
        'coolant_hot': f'<path d="M24 7V27M24 11H31M24 17H31M24 23H29" {s}/><circle cx="24" cy="30" r="4.500" {f}/><path d="M5 31Q9 27.500 13 31L16 32M32 32L35 31Q39 27.500 43 31M5 39.500Q9.700 35.500 14.500 39.500T24 39.500T33.500 39.500T43 39.500" {s}/>',
        'fuel_pump': f'<path d="M11 41V11Q11 8 14 8H26Q29 8 29 11V41Z" {s}/><path d="M8 41H32" {s}/><path d="M15 13H25V21H15Z" {f}/><path d="M29 25H33V34Q33 37 35.500 37T38 34V19L32 12" {s}/>',
        'low_fuel': f'<rect x="15" y="15" width="18" height="18" rx="3" {f}/>',
    }
    if name == 'abs':
        return (f'<circle cx="24" cy="24" r="14.500" {s}/><path d="M7 9.500A22 22 0 0 0 7 38.500M41 9.500A22 22 0 0 1 41 38.500" {s}/>'
                + text('ABS', 24, 24, 12.5, c, AG))
    if name == 'shift_light':
        return f'<path d="M24 6L42 24H32V32H16V24H6Z" {f}/><rect x="16" y="36" width="16" height="5" {f}/>'
    return I[name]


def telltale(name, on):
    """Telltale on a square ICON x ICON canvas (48 px of artwork plus glow room)."""
    col = TELL[name][2] if on else '#ffffff'
    k = 48 / 48
    g = f'<g transform="translate(10 10) scale({k:.4f})">{icon(name, col)}</g>'
    if on:
        return ('<defs><filter id="tg" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.2"/></filter></defs>'
                f'<g filter="url(#tg)" opacity=".8">{g}</g>{g}')
    return f'<g opacity=".055">{g}</g>'
