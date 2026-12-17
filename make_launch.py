#!/usr/bin/env python3
"""Premium dark 'IT' launch graphic for NetSurvey. Rendered at 2x for sharpness;
   the terminal panel is drawn as native crisp text (no upscaled screenshot)."""
import math, random
import cairocffi as cairo
from PIL import Image, ImageFilter, ImageDraw, ImageFont
import numpy as np

S = 2                       # supersample / resolution multiplier
W, H = 1080*S, 1920*S
NAVY0 = (0x07, 0x10, 0x20); NAVY1 = (0x0c, 0x1d, 0x38); NAVY2 = (0x0a, 0x16, 0x2b)
CYAN  = (0x35, 0xd0, 0xd8); CYAN2 = (0x5a, 0xe0, 0xc8)
BRIGHT = (0x8c, 0xf5, 0xe6); PANEL = (9, 18, 34)
INK = (0xe8, 0xf1, 0xfb); MUTE = (0x9a, 0xb2, 0xcc)
# terminal palette
TBG = (8, 11, 16); TGREEN = (0x56, 0xd6, 0x8a); TAMBER = (0xe6, 0xa5, 0x3c)
TDIM = (0x8f, 0xa0, 0xb4); TWHITE = (0xe6, 0xec, 0xf2)

FDIR = "/usr/share/fonts/truetype"
F_BLACK = f"{FDIR}/dejavu/DejaVuSans-Bold.ttf"; F_BOLD = F_BLACK
F_REG = f"{FDIR}/dejavu/DejaVuSans.ttf"
F_MONO = f"{FDIR}/dejavu/DejaVuSansMono.ttf"; F_MONOB = f"{FDIR}/dejavu/DejaVuSansMono-Bold.ttf"

def font(p, sz): return ImageFont.truetype(p, int(sz*S))

# ===================== cairo background =====================
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
cr = cairo.Context(surf)
def rgb(c, a=1.0): cr.set_source_rgba(c[0]/255, c[1]/255, c[2]/255, a)

g = cairo.LinearGradient(0, 0, 0, H)
g.add_color_stop_rgb(0.0, *[x/255 for x in NAVY0])
g.add_color_stop_rgb(0.45, *[x/255 for x in NAVY1])
g.add_color_stop_rgb(1.0, *[x/255 for x in NAVY2])
cr.set_source(g); cr.paint()

rg = cairo.RadialGradient(W*0.5, 360*S, 40*S, W*0.5, 360*S, 760*S)
rg.add_color_stop_rgba(0, CYAN[0]/255, CYAN[1]/255, CYAN[2]/255, 0.22)
rg.add_color_stop_rgba(1, CYAN[0]/255, CYAN[1]/255, CYAN[2]/255, 0.0)
cr.set_source(rg); cr.paint()

random.seed(7)
nodes = [(random.uniform(0, W), random.uniform(0, H)) for _ in range(46)]
cr.set_line_width(1.1*S)
for i, (x1, y1) in enumerate(nodes):
    for (x2, y2) in nodes[i+1:]:
        dd = math.hypot(x1-x2, y1-y2)
        if dd < 190*S:
            rgb(CYAN, 0.10*(1-dd/(190*S)))
            cr.move_to(x1, y1); cr.line_to(x2, y2); cr.stroke()
for (x, y) in nodes:
    rgb(CYAN, 0.30); cr.arc(x, y, 2.4*S, 0, 2*math.pi); cr.fill()
    rgb(CYAN, 0.08); cr.arc(x, y, 7*S, 0, 2*math.pi); cr.fill()

cr.set_line_width(2*S)
grl = cairo.LinearGradient(120*S, 0, (W-120*S), 0)
grl.add_color_stop_rgba(0, CYAN[0]/255, CYAN[1]/255, CYAN[2]/255, 0)
grl.add_color_stop_rgba(0.5, CYAN[0]/255, CYAN[1]/255, CYAN[2]/255, 0.55)
grl.add_color_stop_rgba(1, CYAN[0]/255, CYAN[1]/255, CYAN[2]/255, 0)
cr.set_source(grl); cr.move_to(120*S, 150*S); cr.line_to(W-120*S, 150*S); cr.stroke()

surf.flush()
buf = np.ndarray(shape=(H, W, 4), dtype=np.uint8, buffer=surf.get_data())
b, gg, r, a = buf[:,:,0], buf[:,:,1], buf[:,:,2], buf[:,:,3]
base = Image.fromarray(np.dstack([r, gg, b, a]).copy(), "RGBA")
d = ImageDraw.Draw(base)

def center_text(y, text, fnt, fill, ls=0):
    if ls:
        ws = [d.textlength(ch, font=fnt) for ch in text]
        total = sum(ws)+ls*S*(len(text)-1); x=(W-total)/2
        for ch, w in zip(text, ws):
            d.text((x, y*S), ch, font=fnt, fill=fill); x += w+ls*S
        return
    w = d.textlength(text, font=fnt); d.text(((W-w)/2, y*S), text, font=fnt, fill=fill)

# ---- top pill ----
pill_txt = "NEW  ·  OPEN SOURCE"; fp = font(F_BOLD, 26)
pw = d.textlength(pill_txt, font=fp); pad=30*S; ph=58*S; px=(W-(pw+pad*2))/2; py=92*S
d.rounded_rectangle([px,py,px+pw+pad*2,py+ph], radius=ph/2,
                    fill=(*PANEL,235), outline=(*CYAN,210), width=3)
d.text((px+pad, py+(ph-32*S)/2), pill_txt, font=fp, fill=(*BRIGHT,255))

# ---- logo ----
logo = Image.open("netsurvey/report/assets/logo.png").convert("RGBA")
la = np.array(logo); op = la[:,:,3] > 20
la[:,:,0][op]=220; la[:,:,1][op]=240; la[:,:,2][op]=248
logo = Image.fromarray(la); logo = logo.crop(logo.getbbox())
lh = 150*S; lw = int(logo.width*lh/logo.height); logo = logo.resize((lw, lh), Image.LANCZOS)
base.alpha_composite(logo, ((W-lw)//2, 210*S))

center_text(372, "NetSurvey", font(F_BLACK, 56), (*INK,255), ls=1)
center_text(462, "I just open-sourced", font(F_BLACK, 68), (*INK,255))
center_text(538, "my network scanner", font(F_BLACK, 68), (*CYAN2,255))
center_text(636, "One command maps every device on a network,", font(F_REG, 29), (*MUTE,255))
center_text(676, "tests the internet, and writes the full report.", font(F_REG, 29), (*MUTE,255))

# ===================== native terminal =====================
tw = 680*S; tx = (W-tw)//2; ty = 752*S; bar_h = 54*S
mono = font(F_MONO, 15); monob = font(F_MONOB, 15)
cw = d.textlength("M", font=mono)                 # mono char width
lh_t = int(19*S)                                  # line height
padx = 22*S

# build content lines: list of segments [(text,color,bold)]
BANNER = [
    "  _   _      _   ____",
    " | \\ | | ___| |_/ ___| _   _ _ ____   _____ _   _",
    " |  \\| |/ _ \\ __\\___ \\| | | | '__\\ \\ / / _ \\ | | |",
    " | |\\  |  __/ |_ ___) | |_| | |   \\ V /  __/ |_| |",
    " |_| \\_|\\___|\\__|____/ \\__,_|_|    \\_/ \\___|\\__, |",
    "                                            |___/",
]
MENU = [
    ("1", "Full scan        (IP + services + topology)"),
    ("2", "Quick scan       (fast IP sweep)"),
    ("3", "Doctor           (hardware + tools)"),
    ("4", "View last scan   (text table)"),
    ("5", "Open last report (PDF)"),
    ("6", "Diff             (changes since last)"),
    ("7", "Web dashboard"),
    ("q", "Quit"),
]
lines = []
lines.append([("hasking@hasking", TGREEN, True), (":~$ ", TDIM, False), ("sudo netsurvey", TWHITE, False)])
lines.append([])
for bl in BANNER: lines.append([(bl, TGREEN, False)])
lines.append([])
lines.append([("   Network + IoT + RF site survey", TWHITE, True), ("   v0.1.0", TDIM, False)])
lines.append([("   by ", TDIM, False), ("Hassana Adamou", TAMBER, False)])
lines.append([])
lines.append([("What do you want to do?", TWHITE, True)])
for key, label in MENU:
    if "(" in label:
        main, paren = label.split("(", 1); paren = "("+paren
        segs = [("  ", TWHITE, False), (key, TGREEN, False), ("  ", TWHITE, False),
                (main, TWHITE, False), (paren, TDIM, False)]
    else:
        segs = [("  ", TWHITE, False), (key, TGREEN, False), ("  ", TWHITE, False),
                (label, TWHITE, False)]
    lines.append(segs)
lines.append([])
lines.append([("netsurvey> ", TGREEN, False)])

n_lines = len(lines)
content_top = bar_h + int(16*S)
th = content_top + n_lines*lh_t + int(16*S)

# glow
glow = Image.new("RGBA", (W, H), (0,0,0,0)); gd = ImageDraw.Draw(glow)
gd.rounded_rectangle([tx-18*S, ty-18*S, tx+tw+18*S, ty+th+18*S], radius=34*S, fill=(*CYAN,90))
glow = glow.filter(ImageFilter.GaussianBlur(26*S)); base.alpha_composite(glow)

# body
term = Image.new("RGBA", (int(tw), int(th)), (0,0,0,0)); td = ImageDraw.Draw(term)
td.rounded_rectangle([0,0,tw,th], radius=20*S, fill=(*TBG,255), outline=(*CYAN,120), width=2*S)
td.rounded_rectangle([0,0,tw,bar_h+14*S], radius=20*S, fill=(16,26,44,255))
td.rectangle([0,bar_h-6*S,tw,bar_h+14*S], fill=(16,26,44,255))
for i,col in enumerate([(255,95,86),(255,189,46),(39,201,63)]):
    cx0=28*S+i*30*S; td.ellipse([cx0,bar_h/2-8*S,cx0+16*S,bar_h/2+8*S], fill=col)
tb = font(F_MONOB, 22)
td.text((tw/2 - td.textlength("netsurvey — scan", font=tb)/2, bar_h/2-14*S),
        "netsurvey — scan", font=tb, fill=(150,170,195,255))
# draw lines
y = content_top
for segs in lines:
    x = padx
    for (txt, col, bold) in segs:
        f = monob if bold else mono
        td.text((x, y), txt, font=f, fill=(*col,255))
        x += d.textlength(txt, font=f)
    y += lh_t
# round corners mask
mask = Image.new("L",(int(tw),int(th)),0)
ImageDraw.Draw(mask).rounded_rectangle([0,0,tw,th], radius=20*S, fill=255)
term.putalpha(mask)
base.alpha_composite(term, (int(tx), int(ty)))

# ---- chips ----
chips = ["Linux + Raspberry Pi", "Python 3.11+", "MIT"]; fc = font(F_BOLD, 26)
gap=16*S; LPAD=44*S; RPAD=30*S
cws = [d.textlength(c, font=fc)+LPAD+RPAD for c in chips]
totalc = sum(cws)+gap*(len(chips)-1); cx=(W-totalc)/2; cy=ty+th+36*S; chh=58*S
for c,w in zip(chips,cws):
    d.rounded_rectangle([cx,cy,cx+w,cy+chh], radius=chh/2, fill=(*PANEL,235), outline=(*CYAN,150), width=2*S)
    d.ellipse([cx+20*S,cy+chh/2-5*S,cx+30*S,cy+chh/2+5*S], fill=(*BRIGHT,255))
    d.text((cx+LPAD, cy+(chh-33*S)/2), c, font=fc, fill=(255,255,255,255)); cx += w+gap

# ---- github bar ----
gy = cy+chh+48*S; gbw=840*S; gbh=98*S; gbx=(W-gbw)/2
d.rounded_rectangle([gbx,gy,gbx+gbw,gy+gbh], radius=22*S, fill=(*PANEL,240), outline=(*CYAN,210), width=3*S)
d.text((gbx+42*S, gy+18*S), "GET IT FREE ON GITHUB", font=font(F_BOLD,22), fill=(200,214,230,255))
d.text((gbx+42*S, gy+46*S), "github.com/Adam2370/netsurvey", font=font(F_MONOB,35), fill=(*BRIGHT,255))

# ---- footer ----
center_text((gy+gbh)/S+62, "Built by Hassana Adamou", font(F_BOLD, 36), (*INK,255))

base.convert("RGB").save("/mnt/user-data/outputs/netsurvey-launch-story.png", "PNG")
print("saved", base.size)
