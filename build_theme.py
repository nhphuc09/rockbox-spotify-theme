"""Build Spotify-style themes for Rockbox (iPod Classic, 320x240).

Every colour variant gets its own theme:
  .rockbox/themes/<name>.cfg
  .rockbox/wps/<name>.wps     Now Playing
  .rockbox/wps/<name>.sbs     base skin (menus, browser, settings) + mini player
  .rockbox/wps/<name>/*.bmp   bitmaps, anti-aliased against the backdrop they sit on
  .rockbox/fonts/*-JakartaSans*.fnt  Plus Jakarta Sans (OFL), anti-aliased, with Vietnamese

Effects (all native Rockbox skin features):
  * gradient backdrops, rounded album-art corners
  * animated "now playing" equaliser bars (sublines)
  * volume popup that replaces the controls while the volume changes (%mv)
  * "Next: ..." line in the last 15 s of a track (%pE)
  * heart that turns green when the track has a rating (%rr)
  * Spotify-like greeting on the main menu (Good morning / afternoon / evening)
"""
import os, shutil, zipfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import rbfont

ROOT = os.path.dirname(os.path.abspath(__file__))
THEME_ROOT = os.path.join(ROOT, "theme")
OUT = os.path.join(THEME_ROOT, ".rockbox")
TTF = os.path.join(ROOT, "fonts_src", "PlusJakartaSans.ttf")
OFL = os.path.join(ROOT, "fonts_src", "OFL.txt")

W, H = 320, 240
GREEN = (30, 215, 96)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
CARD = (40, 40, 40)
TRACK = (83, 83, 83)
MUTED = (179, 179, 179)
MAGENTA = (255, 0, 255)

VARIANTS = {               # theme name -> gradient top colour
    "spotify":        (22, 84, 56),
    "spotify-purple": (80, 48, 122),
    "spotify-blue":   (28, 62, 122),
    "spotify-red":    (122, 36, 44),
}

# skin font id -> (file name, pixel size, weight)
FONTS = {
    2: ("19-JakartaSans-Bold.fnt", 19, "Bold"),        # big titles
    3: ("15-JakartaSans.fnt", 15, "Regular"),          # artist / album, lists
    4: ("13-JakartaSans-Bold.fnt", 13, "Bold"),        # times, mini player title, clock
    5: ("11-JakartaSans.fnt", 11, "Regular"),          # small print
}
UI_FONT = "15-JakartaSans.fnt"
LOGO_TTF_WEIGHT = "ExtraBold"
SS = 4  # supersampling for icons

# ------------------------------------------------------------------ layout
LOGO = (10, 8, 104, 26)
EQ_W, EQ_H = 14, 12
WPS_EQ = (250, 15)
ART = (12, 40, 112)
HEART = (290, 58, 20, 20)
CTRL_Y = 190
SHUF = (28, 8); PREV = (86, 10); PLAY = (140, 2); NEXT = (210, 10); REP = (268, 8)
VOL_ICON = (18, 12)
CARD_BOX = (6, 190, 308, 44)
MINI_ART = (12, 196, 32)
MINI_EQ = (256, 206)
MINI_PP = (280, 200)

# text viewports: (x, y, w, h, font id)
VP = {
    "pos":    (262, 13, 50, 16, 5),
    "title":  (136, 56, 150, 26, 2),
    "artist": (136, 86, 176, 20, 3),
    "album":  (136, 108, 176, 20, 3),
    "times":  (12, 170, 296, 18, 4),
    "vol_db": (258, CTRL_Y + 15, 56, 18, 4),
    "header": (12, 8, 170, 26, 2),
    "time":   (224, 13, 46, 18, 4),
    "m_title":  (52, 196, 198, 17, 4),
    "m_artist": (52, 213, 198, 15, 5),
    "m_none":   (6, 205, 308, 15, 5),
    "u_l1":     (12, 110, 296, 26, 2),
    "u_l2":     (12, 138, 296, 20, 3),
    "u_c1":     (32, 196, 276, 17, 4),
    "u_c2":     (32, 214, 276, 15, 5),
}
UI_VP = (12, 38, 296, 146)        # inset: Rockbox draws list text at the viewport's left edge
FULL_VP = (12, 38, 296, 196)      # quick screen / pitch: 9 lines, the bottom item lands in the card
USB_ICON = (116, 44, 88, 56)
U_DOT = (18, 201)
# status corner, right to left: battery (live level bar), charging bolt, time, clock / lock icon
CLOCK_ICON = (207, 16, 13, 13)
BOLT = (273, 15, 8, 14)
BATT = (283, 15, 26, 14)
BATT_BAR = (286, 18, 17, 8)
LOW_BATT = 20
ACT_QUICK, ACT_PITCH, ACT_USB = 10, 11, 21


def vp(key, label=None):
    x, y, w, h, f = VP[key]
    return f"%V{'l(' + label + ',' if label else '('}{x},{y},{w},{h},{f})"


def font(size, weight):
    f = ImageFont.truetype(TTF, size)
    f.set_variation_by_name(weight)
    return f


def gradient(top, length):
    img = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = (1 - min(1.0, y / length)) ** 1.6
        d.line([(0, y), (W, y)], fill=tuple(int(c * k) for c in top))
    return img


def rounded(img, box, r, fill):
    x, y, w, h = box
    m = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=r * SS, fill=255)
    img.paste(Image.new("RGB", (w, h), fill), (x, y), m.resize((w, h), Image.LANCZOS))


def bake(bg, x, y, w, h, draw):
    base = bg.crop((x, y, x + w, y + h)).resize((w * SS, h * SS), Image.BICUBIC)
    draw(ImageDraw.Draw(base), base)
    return base.resize((w, h), Image.LANCZOS)


def box(r):
    x, y, w, h = r
    return (x, y, x + w, y + h)


def P(*pts):
    return [(px * SS, py * SS) for px, py in pts]


def B(x0, y0, x1, y1):
    return (x0 * SS, y0 * SS, x1 * SS, y1 * SS)


def strip(images):
    out = Image.new("RGB", (images[0].width, sum(i.height for i in images)))
    y = 0
    for i in images:
        out.paste(i, (0, y)); y += i.height
    return out


# ------------------------------------------------------------------ icons
def draw_logo(d, img):
    cx, cy, r = 12 * SS, 13 * SS, 11 * SS
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GREEN)
    for half, dy, width in [(7.5, -3.5, 2.2), (6.2, 0.6, 1.8), (5.0, 4.2, 1.5)]:
        hw, y = half * SS, cy + dy * SS
        d.arc((cx - hw, y - 0.2 * SS, cx + hw, y + 5.1 * SS), 205, 335, fill=BLACK, width=int(width * SS))
    d.text((27 * SS, cy), "Spotify", font=font(17 * SS, LOGO_TTF_WEIGHT), fill=WHITE, anchor="lm")


def tri(d, cx, cy, s, col):
    d.polygon(P((cx - s * 0.38, cy - s / 2), (cx - s * 0.38, cy + s / 2), (cx + s * 0.55, cy)), fill=col)


def bars(d, cx, cy, s, col):
    bw, gap = s * 0.28, s * 0.22
    d.rectangle(B(cx - gap / 2 - bw, cy - s / 2, cx - gap / 2, cy + s / 2), fill=col)
    d.rectangle(B(cx + gap / 2, cy - s / 2, cx + gap / 2 + bw, cy + s / 2), fill=col)


def big_pp(pause):
    def f(d, _):
        d.ellipse(B(1, 1, 39, 39), fill=WHITE)
        (bars if pause else tri)(d, 20, 20, 15, BLACK)
    return f


def mini_pp(pause):
    return lambda d, _: (bars if pause else tri)(d, 12, 12, 14, WHITE)


def skip(nxt):
    def f(d, _):
        if nxt:
            d.polygon(P((5, 5), (5, 19), (16, 12)), fill=WHITE); d.rectangle(B(16, 5, 19, 19), fill=WHITE)
        else:
            d.polygon(P((19, 5), (19, 19), (8, 12)), fill=WHITE); d.rectangle(B(5, 5, 8, 19), fill=WHITE)
    return f


def arrow(d, x, y, col):
    d.polygon(P((x - 4, y - 3.5), (x - 4, y + 3.5), (x + 1, y)), fill=col)


def shuffle(on):
    col = GREEN if on else WHITE
    def f(d, _):
        lw = int(1.8 * SS)
        d.line(P((2, 6), (7, 6), (15, 18), (19, 18)), fill=col, width=lw, joint="curve")
        d.line(P((2, 18), (7, 18), (15, 6), (19, 6)), fill=col, width=lw, joint="curve")
        arrow(d, 21, 6, col); arrow(d, 21, 18, col)
        if on:
            d.ellipse(B(10.5, 25, 13.5, 28), fill=GREEN)
    return f


def repeat(mode):
    col = WHITE if mode == 0 else GREEN
    def f(d, img):
        lw = int(1.8 * SS)
        d.rounded_rectangle(B(3, 6, 21, 18), radius=4 * SS, outline=col, width=lw)
        d.rectangle(B(9, 4, 14, 8), fill=img.getpixel((11 * SS, 3 * SS)))
        arrow(d, 14, 6, col)
        if mode == 2:
            d.ellipse(B(14, 0, 23, 9), fill=GREEN)
            d.line(P((18.5, 2), (18.5, 7)), fill=BLACK, width=int(1.4 * SS))
        if mode:
            d.ellipse(B(10.5, 25, 13.5, 28), fill=GREEN)
    return f


EQ_FRAMES = [(4, 10, 7), (9, 5, 11), (12, 8, 4), (6, 12, 9)]


def eq(heights):
    def f(d, _):
        for i, h in enumerate(heights):
            x = 1 + i * 5
            d.rectangle(B(x, EQ_H - h, x + 3, EQ_H), fill=GREEN)
    return f


def heart(liked):
    def f(d, img):
        m = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(m)
        md.ellipse(B(2, 3, 10.5, 11.5), fill=255)
        md.ellipse(B(9.5, 3, 18, 11.5), fill=255)
        md.polygon(P((2.4, 9), (17.6, 9), (10, 17.5)), fill=255)
        if liked:
            img.paste(GREEN, (0, 0), m)
        else:
            ring = m.copy()
            ring.paste(0, (0, 0), m.filter(ImageFilter.MinFilter(7)))
            img.paste(MUTED, (0, 0), ring)
    return f


def speaker(d, _):
    d.polygon(P((3, 9), (8, 9), (13, 4), (13, 20), (8, 15), (3, 15)), fill=WHITE)
    d.arc(B(9, 7, 19, 17), -55, 55, fill=WHITE, width=int(1.8 * SS))
    d.arc(B(8, 3, 23, 21), -55, 55, fill=WHITE, width=int(1.8 * SS))


def laptop(d, _):
    """Spotify Connect-style device icon: a green laptop playing music."""
    d.rounded_rectangle(B(14, 2, 74, 44), radius=4 * SS, outline=GREEN, width=int(3 * SS))
    d.rounded_rectangle(B(2, 47, 86, 53), radius=3 * SS, fill=GREEN)
    for i, h in enumerate((12, 22, 16, 26)):
        x = 25 + i * 11
        d.rounded_rectangle(B(x, 37 - h, x + 6, 37), radius=1.5 * SS, fill=GREEN)


def clock_icon(d, _):
    d.ellipse(B(0.75, 0.75, 12.25, 12.25), outline=MUTED, width=int(1.5 * SS))
    d.line(P((6.5, 6.5), (6.5, 3)), fill=MUTED, width=int(1.5 * SS))
    d.line(P((6.5, 6.5), (9, 8)), fill=MUTED, width=int(1.5 * SS))


def lock_icon(d, _):
    d.arc(B(3, 0.5, 10, 8.5), 180, 360, fill=MUTED, width=int(1.6 * SS))
    d.line(P((3.8, 4.5), (3.8, 6.5)), fill=MUTED, width=int(1.6 * SS))
    d.line(P((9.2, 4.5), (9.2, 6.5)), fill=MUTED, width=int(1.6 * SS))
    d.rounded_rectangle(B(1.5, 6, 11.5, 12.5), radius=1.5 * SS, fill=MUTED)


def bolt_icon(d, _):
    d.polygon(P((5, 0.5), (0.8, 7.8), (3.8, 7.8), (2.8, 13.5), (7.2, 5.6), (4.2, 5.6), (5.8, 0.5)), fill=GREEN)


def battery_icon(d, _):
    d.rounded_rectangle(B(0.75, 0.75, 22.25, 13.25), radius=3 * SS, outline=MUTED, width=int(1.5 * SS))
    d.rounded_rectangle(B(23.5, 4.5, 25.5, 9.5), radius=1 * SS, fill=MUTED)


def blank(d, _):
    pass


def dot(d, _):
    d.ellipse(B(1, 1, 7, 7), fill=GREEN)


def note(size, bg, fg):
    img = Image.new("RGB", (size * SS, size * SS), bg)
    d = ImageDraw.Draw(img)
    k = size / 120 * SS
    q = lambda *pts: [(x * k, y * k) for x, y in pts]
    d.ellipse(q((38, 70), (58, 86)), fill=fg); d.ellipse(q((70, 62), (90, 78)), fill=fg)
    d.rectangle(q((54, 34), (58, 80)), fill=fg); d.rectangle(q((86, 26), (90, 72)), fill=fg)
    d.polygon(q((54, 34), (90, 26), (90, 36), (54, 44)), fill=fg)
    return img.resize((size, size), Image.LANCZOS)


def art_mask(bg, x, y, size, r=5):
    m = Image.new("L", (size * SS, size * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * SS - 1, size * SS - 1), radius=r * SS, fill=255)
    m = m.resize((size, size), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
    out = bg.crop((x, y, x + size, y + size))
    out.paste(Image.new("RGB", (size, size), MAGENTA), (0, 0), m)
    return out


# ------------------------------------------------------------------ skins
FONT_LOADS = "\n".join(f"%Fl({i},{fn})" for i, (fn, _, _) in FONTS.items())
PP_COND = "%?mp<%xd(Pa)|%xd(Pb)|%xd(Pa)|%xd(Pb)|%xd(Pb)>"
EQ_ANIM = ";".join(f"%t(0.2)%?mp<|%xd(E{c})|%xd(Ea)>" for c in "abcd")


def wps_text(name):
    return f"""# {name}: Spotify-style Now Playing - Rockbox, iPod Classic (320x240)
%wd
%X(backdrop.bmp)
{FONT_LOADS}
%xl(L,logo.bmp,0,0)
%xl(N,noart.bmp,0,0)
%xl(M,artmask.bmp,0,0)
%xl(B,pb_bg.bmp,0,0)
%xl(E,eq.bmp,0,0,4)
%xl(H,heart.bmp,0,0,2)
%xl(S,shuffle.bmp,{SHUF[0]},{SHUF[1]},2)
%xl(V,prev.bmp,{PREV[0]},{PREV[1]})
%xl(P,playpause.bmp,{PLAY[0]},{PLAY[1]},2)
%xl(X,next.bmp,{NEXT[0]},{NEXT[1]})
%xl(R,repeat.bmp,{REP[0]},{REP[1]},3)
%xl(O,speaker.bmp,{VOL_ICON[0]},{VOL_ICON[1]})
%xl(G,vol_bg.bmp,0,0)
%Cl(0,0,{ART[2]},{ART[2]},c,c)
%?mv<%Vd(v)|%Vd(c)>
%?pE(15)<%Vd(q)|%Vd(a)>

# header: logo, animated equaliser, playlist position
%V({LOGO[0]},{LOGO[1]},{LOGO[2]},{LOGO[3]},-)
%xd(L)

%V({WPS_EQ[0]},{WPS_EQ[1]},{EQ_W},{EQ_H},-)
{EQ_ANIM}

{vp("pos")}
%Vf(B3B3B3)
%ar%pp / %pe

# album art with rounded corners
%V({ART[0]},{ART[1]},{ART[2]},{ART[2]},-)
%?C<%Cd|%xd(N)>
%xd(M)

# title + heart (green when the track has a rating)
{vp("title")}
%Vf(FFFFFF)
%s%?it<%it|%fn>

%V({HEART[0]},{HEART[1]},{HEART[2]},{HEART[3]},-)
%?if(%rr,>,0)<%xd(Hb)|%xd(Ha)>

# artist
{vp("artist")}
%Vf(B3B3B3)
%s%?ia<%ia|%?iA<%iA|Unknown Artist>>

# album, or "Next: ..." during the last 15 seconds
{vp("album", "a")}
%Vf(B3B3B3)
%s%?id<%id|>

{vp("album", "q")}
%Vf(1ED760)
%sNext: %?It<%It|%Fn>

# progress + times
%V(12,162,296,4,-)
%pb(0,0,296,4,pb_fill.bmp,backdrop,B)

{vp("times")}
%Vf(B3B3B3)
%al%pc%ar%pt

# controls (hidden while the volume popup is up)
%Vl(c,0,{CTRL_Y},320,48,-)
%?ps<%xd(Sb)|%xd(Sa)>
%xd(V)
{PP_COND}
%xd(X)
%?mm<%xd(Ra)|%xd(Rb)|%xd(Rc)|%xd(Rb)|%xd(Rb)>

# volume popup
%Vl(v,0,{CTRL_Y},320,48,-)
%xd(O)

%Vl(v,52,{CTRL_Y + 22},204,4,-)
%pv(0,0,204,4,vol_fill.bmp,backdrop,G)

{vp("vol_db", "v")}
%Vf(FFFFFF)
%ar%pv dB
"""


def sbs_text(name):
    greet = "%?if(%cH,<,12)<Good morning|%?if(%cH,<,18)<Good afternoon|Good evening>>"
    bg = "%02X%02X%02X" % tuple(int(c * 0.75) for c in VARIANTS[name])
    ux, uy, uw, uh = UI_VP
    fx, fy, fw, fh = FULL_VP
    ix, iy, iw, ih = USB_ICON
    return f"""# {name}: Spotify-style base skin (menus, browser, settings) - Rockbox, iPod Classic (320x240)
%wd
%X(m_backdrop.bmp)
{FONT_LOADS}
%xl(n,m_noart.bmp,0,0)
%xl(K,m_track.bmp,0,0)
%xl(P,m_pp.bmp,0,0,2)
%xl(E,m_eq.bmp,0,0,4)
%xl(U,m_usb.bmp,0,0)
%xl(D,m_dot.bmp,0,0)
%xl(C,s_clock.bmp,0,0,2)
%xl(Z,s_bolt.bmp,0,0,2)
%xl(T,s_batt.bmp,0,0)
%xl(O,b_empty.bmp,0,0)
%Cl(0,0,{MINI_ART[2]},{MINI_ART[2]},c,c)
# which screen is this? (%cs: {ACT_QUICK} quick screen, {ACT_PITCH} pitch, {ACT_USB} USB)
%?if(%cs,=,{ACT_USB})<%Vd(u)%VI(usb)|%?if(%cs,=,{ACT_QUICK})<%Vd(q)%VI(full)|%?if(%cs,=,{ACT_PITCH})<%Vd(q)%VI(full)|%VI(list)%?mp<%Vd(z)|%Vd(m)>>>>
%?if(%cs,=,{ACT_USB})<|%?if(%cs,=,{ACT_QUICK})<|%?if(%cs,=,{ACT_PITCH})<|%Vd(h)>>>
%?bc<%Vd(g)|%?if(%bl,<,{LOW_BATT + 1})<%Vd(r)|%Vd(w)>>

# list area used by every menu
%Vi(list,{ux},{uy},{uw},{uh},3)

# quick screen and pitch screen: Rockbox lays these out in 9 lines
%Vi(full,{fx},{fy},{fw},{fh},3)

# USB screen: Rockbox draws its own logo in the UI viewport, so make that one invisible pixel
%Vi(usb,0,0,1,1,-)%Vf({bg})%Vb({bg})

# status corner on every screen: clock icon (a lock while Hold is on) + time,
# charging bolt, and a battery whose fill follows the real level
# (green while charging, red at {LOW_BATT}% or less, white otherwise)
%V({CLOCK_ICON[0]},{CLOCK_ICON[1]},{CLOCK_ICON[2]},{CLOCK_ICON[3]},-)
%?mh<%xd(Cb)|%xd(Ca)>

{vp("time")}
%Vf(B3B3B3)
%?cc<%cH:%cM|>

%V({BOLT[0]},{BOLT[1]},{BOLT[2]},{BOLT[3]},-)
%?bc<%xd(Zb)|%xd(Za)>

%V({BATT[0]},{BATT[1]},{BATT[2]},{BATT[3]},-)
%xd(T)

%Vl(w,{BATT_BAR[0]},{BATT_BAR[1]},{BATT_BAR[2]},{BATT_BAR[3]},-)
%bl(0,0,{BATT_BAR[2]},{BATT_BAR[3]},b_white.bmp,backdrop,O)

%Vl(g,{BATT_BAR[0]},{BATT_BAR[1]},{BATT_BAR[2]},{BATT_BAR[3]},-)
%bl(0,0,{BATT_BAR[2]},{BATT_BAR[3]},b_green.bmp,backdrop,O)

%Vl(r,{BATT_BAR[0]},{BATT_BAR[1]},{BATT_BAR[2]},{BATT_BAR[3]},-)
%bl(0,0,{BATT_BAR[2]},{BATT_BAR[3]},b_red.bmp,backdrop,O)

# header: greeting on the main menu, otherwise the screen title
{vp("header", "h")}
%Vf(FFFFFF)
%s%?if(%Lt,=,Rockbox)<%?cc<{greet}|Home>|%?Lt<%Lt|Home>>

# quick screen / pitch screen header
{vp("header", "q")}
%Vf(FFFFFF)
%?if(%cs,=,{ACT_QUICK})<Quick settings|Pitch>

# mini player (the card itself is part of the backdrop)
%Vl(m,{MINI_ART[0]},{MINI_ART[1]},{MINI_ART[2]},{MINI_ART[2]},-)
%?C<%Cd|%xd(n)>

{vp("m_title", "m")}
%Vf(FFFFFF)
%s%?it<%it|%fn>

{vp("m_artist", "m")}
%Vf(B3B3B3)
%s%?ia<%ia|%?iA<%iA|>>

%Vl(m,{MINI_EQ[0]},{MINI_EQ[1]},{EQ_W},{EQ_H},-)
{EQ_ANIM}

%Vl(m,{MINI_PP[0]},{MINI_PP[1]},24,24,-)
{PP_COND}

%Vl(m,12,230,296,2,-)
%pb(0,0,296,2,m_fill.bmp,backdrop,K)

# shown instead when nothing is playing
{vp("m_none", "z")}
%Vf(727272)
%acNothing playing

# USB screen
{vp("header", "u")}
%Vf(FFFFFF)
USB

%Vl(u,{ix},{iy},{iw},{ih},-)
%xd(U)

{vp("u_l1", "u")}
%Vf(FFFFFF)
%acConnected to computer

{vp("u_l2", "u")}
%Vf(B3B3B3)
%acRockbox is in USB mode

%Vl(u,{U_DOT[0]},{U_DOT[1]},8,8,-)
%xd(D)

{vp("u_c1", "u")}
%Vf(FFFFFF)
Don't unplug yet

{vp("u_c2", "u")}
%Vf(B3B3B3)
Eject the iPod on your computer first
"""


def cfg_text(name):
    return f"""# {name}: Spotify-style theme for Rockbox (iPod Classic 320x240)
wps: /.rockbox/wps/{name}.wps
sbs: /.rockbox/wps/{name}.sbs
ui viewport: -
backdrop: -
font: /.rockbox/fonts/{UI_FONT}
foreground color: FFFFFF
background color: 000000
selector type: bar (color)
line selector start color: 2A2A2A
line selector end color: 2A2A2A
line selector text color: 1ED760
show icons: off
scrollbar: right
scrollbar width: 3
statusbar: top
scroll step: 2
"""


# ------------------------------------------------------------------ build
def build_variant(name, top):
    img_dir = os.path.join(OUT, "wps", name)
    os.makedirs(img_dir)
    wps_bg = gradient(top, 210)
    sbs_bg = gradient(tuple(int(c * 0.75) for c in top), 150)
    rounded(sbs_bg, CARD_BOX, 6, CARD)
    cy = CTRL_Y
    imgs = {
        "backdrop.bmp": wps_bg,
        "logo.bmp": bake(wps_bg, *LOGO, draw_logo),
        "noart.bmp": note(ART[2], (40, 40, 40), (120, 120, 120)),
        "artmask.bmp": art_mask(wps_bg, ART[0], ART[1], ART[2]),
        "pb_fill.bmp": Image.new("RGB", (296, 4), WHITE),
        "pb_bg.bmp": Image.new("RGB", (296, 4), TRACK),
        "eq.bmp": strip([bake(wps_bg, *WPS_EQ, EQ_W, EQ_H, eq(h)) for h in EQ_FRAMES]),
        "heart.bmp": strip([bake(wps_bg, *HEART, heart(v)) for v in (False, True)]),
        "shuffle.bmp": strip([bake(wps_bg, SHUF[0], cy + SHUF[1], 24, 30, shuffle(v)) for v in (False, True)]),
        "prev.bmp": bake(wps_bg, PREV[0], cy + PREV[1], 24, 24, skip(False)),
        "next.bmp": bake(wps_bg, NEXT[0], cy + NEXT[1], 24, 24, skip(True)),
        "playpause.bmp": strip([bake(wps_bg, PLAY[0], cy + PLAY[1], 40, 40, big_pp(v)) for v in (False, True)]),
        "repeat.bmp": strip([bake(wps_bg, REP[0], cy + REP[1], 24, 30, repeat(m)) for m in (0, 1, 2)]),
        "speaker.bmp": bake(wps_bg, VOL_ICON[0], cy + VOL_ICON[1], 24, 24, speaker),
        "vol_fill.bmp": Image.new("RGB", (204, 4), WHITE),
        "vol_bg.bmp": Image.new("RGB", (204, 4), TRACK),
        "m_backdrop.bmp": sbs_bg,
        "m_noart.bmp": note(MINI_ART[2], (62, 62, 62), (140, 140, 140)),
        "m_pp.bmp": strip([bake(sbs_bg, *MINI_PP, 24, 24, mini_pp(v)) for v in (False, True)]),
        "m_eq.bmp": strip([bake(sbs_bg, *MINI_EQ, EQ_W, EQ_H, eq(h)) for h in EQ_FRAMES]),
        "m_fill.bmp": Image.new("RGB", (296, 2), WHITE),
        "m_track.bmp": Image.new("RGB", (296, 2), (77, 77, 77)),
        "m_usb.bmp": bake(sbs_bg, *USB_ICON, laptop),
        "m_dot.bmp": bake(sbs_bg, *U_DOT, 8, 8, dot),
        "s_clock.bmp": strip([bake(sbs_bg, *CLOCK_ICON, f) for f in (clock_icon, lock_icon)]),
        "s_bolt.bmp": strip([bake(sbs_bg, *BOLT, f) for f in (blank, bolt_icon)]),
        "s_batt.bmp": bake(sbs_bg, *BATT, battery_icon),
        "b_empty.bmp": Image.blend(sbs_bg.crop(box(BATT_BAR)), Image.new("RGB", BATT_BAR[2:], WHITE), 0.12),
        "b_white.bmp": Image.new("RGB", BATT_BAR[2:], WHITE),
        "b_green.bmp": Image.new("RGB", BATT_BAR[2:], GREEN),
        "b_red.bmp": Image.new("RGB", BATT_BAR[2:], (233, 20, 41)),
    }
    for fn, im in imgs.items():
        im.save(os.path.join(img_dir, fn))
    for path, text in [(os.path.join(OUT, "wps", f"{name}.wps"), wps_text(name)),
                       (os.path.join(OUT, "wps", f"{name}.sbs"), sbs_text(name)),
                       (os.path.join(OUT, "themes", f"{name}.cfg"), cfg_text(name))]:
        with open(path, "w", newline="\n") as f:
            f.write(text)
    return imgs


shutil.rmtree(THEME_ROOT, ignore_errors=True)
os.makedirs(os.path.join(OUT, "themes"))
font_dir = os.path.join(OUT, "fonts")
os.makedirs(font_dir)

# fonts
RB = {}
for fid, (fn, size, weight) in FONTS.items():
    info = rbfont.make_fnt(TTF, size, weight, os.path.join(font_dir, fn))
    RB[fid] = rbfont.RBFont(os.path.join(font_dir, fn))
    print(f"{fn}: height {info['height']}, {info['glyphs']} glyphs, {info['bytes'] // 1024} KB")
for key, (x, y, w, h, f) in VP.items():
    assert RB[f].height <= h, f"font {f} ({RB[f].height}px) taller than viewport {key} ({h}px)"
for key, sample in [("header", "Good afternoon"), ("header", "Quick settings"), ("time", "00:00"), ("time", "88:88"), ("u_l1", "Connected to computer"),
                    ("u_c2", "Eject the iPod on your computer first")]:
    x, y, w, h, f = VP[key]
    assert RB[f].text_width(sample) <= w, f"'{sample}' does not fit {key}"
shutil.copy(OFL, os.path.join(font_dir, "JakartaSans-OFL.txt"))

built = {name: build_variant(name, top) for name, top in VARIANTS.items()}


# ------------------------------------------------------------------ previews (1:1 with real .fnt glyphs)
def text(img, key, s, colour, align="l", scroll=0):
    x, y, w, h, f = VP[key]
    fnt = RB[f]
    tx = {"l": x - scroll, "r": x + w, "c": x + w // 2}[align]
    layer = img.crop((x, y, x + w, y + h))
    fnt.draw(layer, (tx - x, 0), s, colour, align=align, clip=w)
    img.paste(layer, (x, y))


def sample_art(size):
    a = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(a)
    for y in range(size):
        t = y / size
        d.line([(0, y), (size, y)], fill=(int(40 + 120 * t), int(30 + 40 * t), int(140 - 60 * t)))
    d.ellipse((size * 0.2, size * 0.2, size * 0.8, size * 0.8), outline=(240, 200, 120), width=max(1, size // 30))
    return a


def paste_strip(pv, im, n, idx, x, y):
    h = im.height // n
    pv.paste(im.crop((0, idx * h, im.width, (idx + 1) * h)), (x, y))


def screen_list(imgs, title, items, sel, track=("Voyager", "Daft Punk"), eq_frame=0, progress=0.1, stat=None):
    pv = imgs["m_backdrop.bmp"].copy()
    d = ImageDraw.Draw(pv)
    text(pv, "header", title, WHITE)
    status(pv, imgs, **(stat or {}))
    ui = RB[3]
    row = ui.height
    ux, uy, uw, uh = UI_VP
    sb = 3   # "scrollbar width: 3", drawn inside the list viewport on the right
    for i, it in enumerate(items[: uh // row]):
        y = uy + i * row
        if i == sel:
            d.rectangle((ux, y, ux + uw - sb - 1, y + row - 1), fill=(42, 42, 42))
        ui.draw(pv, (ux, y), it, GREEN if i == sel else WHITE, clip=ux + uw - sb)
    d.rectangle((ux + uw - sb, uy, ux + uw - 1, uy + 70), fill=TRACK)
    pv.paste(sample_art(32), MINI_ART[:2])
    text(pv, "m_title", track[0], WHITE)
    text(pv, "m_artist", track[1], MUTED)
    paste_strip(pv, imgs["m_eq.bmp"], 4, eq_frame, *MINI_EQ)
    paste_strip(pv, imgs["m_pp.bmp"], 2, 1, *MINI_PP)
    d.rectangle((12, 230, 307, 231), fill=(77, 77, 77))
    d.rectangle((12, 230, int(12 + 296 * progress), 231), fill=WHITE)
    return pv


def status(pv, imgs, level=86, charging=False, locked=False, time="21:42"):
    """The status corner as Rockbox draws it: icon strips, time text and the %bl bar."""
    paste_strip(pv, imgs["s_clock.bmp"], 2, 1 if locked else 0, *CLOCK_ICON[:2])
    text(pv, "time", time, MUTED)
    paste_strip(pv, imgs["s_bolt.bmp"], 2, 1 if charging else 0, *BOLT[:2])
    pv.paste(imgs["s_batt.bmp"], BATT[:2])
    fill = imgs["b_green.bmp" if charging else "b_red.bmp" if level <= LOW_BATT else "b_white.bmp"]
    pv.paste(imgs["b_empty.bmp"], BATT_BAR[:2])
    w = round(BATT_BAR[2] * level / 100)
    if w:
        pv.paste(fill.crop((0, 0, w, BATT_BAR[3])), BATT_BAR[:2])


def screen_usb(imgs, charging=True):
    pv = imgs["m_backdrop.bmp"].copy()
    text(pv, "header", "USB", WHITE)
    status(pv, imgs, level=64, charging=charging)
    pv.paste(imgs["m_usb.bmp"], USB_ICON[:2])
    text(pv, "u_l1", "Connected to computer", WHITE, "c")
    text(pv, "u_l2", "Rockbox is in USB mode", MUTED, "c")
    pv.paste(imgs["m_dot.bmp"], U_DOT)
    text(pv, "u_c1", "Don't unplug yet", WHITE)
    text(pv, "u_c2", "Eject the iPod on your computer first", MUTED)
    return pv


def screen_quick(imgs, items, title="Quick settings"):
    """Rockbox's own quick screen layout (apps/gui/quickscreen.c) inside the 'full' UI viewport."""
    pv = imgs["m_backdrop.bmp"].copy()
    d = ImageDraw.Draw(pv)
    text(pv, "header", title, WHITE)
    status(pv, imgs)
    ui = RB[3]
    x, y, w, h = FULL_VP
    lines = h // ui.height
    ch = h // lines                       # 9 lines < 10: no extra margin
    top, left, right, bottom = items
    for (t, v), yy in ((top, y), (bottom, y + h - 2 * ch)):
        ui.draw(pv, (x + w // 2, yy), t, WHITE, align="c")
        ui.draw(pv, (x + w // 2, yy + ch), v, WHITE, align="c")
    pad = 10
    my = y + h // 2 - ch
    ui.draw(pv, (x + pad, my), left[0], WHITE); ui.draw(pv, (x + pad, my + ch), left[1], WHITE)
    ui.draw(pv, (x + w - pad, my), right[0], WHITE, align="r")
    ui.draw(pv, (x + w - pad, my + ch), right[1], WHITE, align="r")
    cx, cy = x + w // 2, y + 2 * ch + (h - 4 * ch) // 2
    for ax, ay, pts in ((cx, cy - 40, [(-4, 3), (4, 3), (0, -3)]), (cx, cy + 40, [(-4, -3), (4, -3), (0, 3)]),
                        (cx - 60, cy, [(3, -4), (3, 4), (-3, 0)]), (cx + 60, cy, [(-3, -4), (-3, 4), (3, 0)])):
        d.polygon([(ax + a, ay + b) for a, b in pts], fill=WHITE)
    return pv


def screen_wps(imgs, eq_frame=0, progress=0.03, volume=None, next_up=None, liked=True,
               elapsed="0:06", total="3:47", track=("Voyager", "Daft Punk", "Discovery"), scroll=0):
    pv = imgs["backdrop.bmp"].copy()
    d = ImageDraw.Draw(pv)
    pv.paste(imgs["logo.bmp"], LOGO[:2])
    paste_strip(pv, imgs["eq.bmp"], 4, eq_frame, *WPS_EQ)
    text(pv, "pos", "3 / 14", MUTED, "r")
    art = sample_art(ART[2])
    mask = imgs["artmask.bmp"]
    px, mk = art.load(), mask.load()
    for yy in range(ART[2]):
        for xx in range(ART[2]):
            if mk[xx, yy] != MAGENTA:
                px[xx, yy] = mk[xx, yy]
    pv.paste(art, ART[:2])
    text(pv, "title", track[0], WHITE, scroll=scroll)
    paste_strip(pv, imgs["heart.bmp"], 2, 1 if liked else 0, HEART[0], HEART[1])
    text(pv, "artist", track[1], MUTED)
    if next_up:
        text(pv, "album", "Next: " + next_up, GREEN)
    else:
        text(pv, "album", track[2], MUTED)
    d.rectangle((12, 162, 307, 165), fill=TRACK)
    d.rectangle((12, 162, int(12 + 295 * progress), 165), fill=WHITE)
    text(pv, "times", elapsed, MUTED)
    text(pv, "times", total, MUTED, "r")
    cy = CTRL_Y
    if volume is None:
        paste_strip(pv, imgs["shuffle.bmp"], 2, 1, SHUF[0], cy + SHUF[1])
        pv.paste(imgs["prev.bmp"], (PREV[0], cy + PREV[1]))
        paste_strip(pv, imgs["playpause.bmp"], 2, 1, PLAY[0], cy + PLAY[1])
        pv.paste(imgs["next.bmp"], (NEXT[0], cy + NEXT[1]))
        paste_strip(pv, imgs["repeat.bmp"], 3, 0, REP[0], cy + REP[1])
    else:
        pv.paste(imgs["speaker.bmp"], (VOL_ICON[0], cy + VOL_ICON[1]))
        d.rectangle((52, cy + 22, 255, cy + 25), fill=TRACK)
        d.rectangle((52, cy + 22, int(52 + 203 * volume), cy + 25), fill=WHITE)
        text(pv, "vol_db", f"{round(-74 + 80 * volume)} dB", WHITE, "r")
    return pv


ZOOM = 2


def sheet(cells, cols, path):
    pad, lab = 24, 40
    cw, ch = W * ZOOM, H * ZOOM
    rows = (len(cells) + cols - 1) // cols
    out = Image.new("RGB", (cols * cw + (cols + 1) * pad, rows * (ch + lab + pad) + pad), (18, 18, 18))
    d = ImageDraw.Draw(out)
    for i, (name, im) in enumerate(cells):
        x = pad + (i % cols) * (cw + pad)
        y = pad + (i // cols) * (ch + lab + pad)
        d.text((x, y), name, font=font(22, "Bold"), fill=WHITE)
        out.paste(im.resize((cw, ch), Image.NEAREST), (x, y + lab))
    out.save(path)


g = built["spotify"]
menu = ["Files", "Database", "Now Playing", "Settings", "Recent Bookmarks", "Playlists", "Plugins", "System"]
music = ["Đen Vâu", "Hà Anh Tuấn", "Mỹ Tâm", "Sơn Tùng M-TP", "Tlinh", "Vũ.", "Daft Punk", "The Weeknd"]
vn_track = ("Nơi này có anh", "Sơn Tùng M-TP", "Single")
sheet([
    ("Main menu (greeting)", screen_list(g, "Good evening", menu, 0)),
    ("File browser", screen_list(g, "Music", music, 3, track=vn_track[:2], eq_frame=2, stat={"level": 15})),
    ("Now Playing", screen_wps(g)),
    ("Tiếng Việt", screen_wps(g, eq_frame=2, track=vn_track, progress=0.3, elapsed="1:12", total="4:20")),
    ("Volume popup", screen_wps(g, eq_frame=1, volume=0.62, progress=0.4, elapsed="1:31")),
    ("Last 15 s: Next up", screen_wps(g, eq_frame=3, next_up="Digital Love", progress=0.95, elapsed="3:34")),
], 3, os.path.join(ROOT, "preview.png"))
sheet([(n, screen_wps(built[n], liked=False)) for n in VARIANTS], 2, os.path.join(ROOT, "preview-colors.png"))
qs_items = (("Volume", "-20 dB"), ("Shuffle", "Off"), ("Repeat", "All"), ("Show Files", "Music"))
sheet([
    ("USB (spotify)", screen_usb(g)),
    ("Quick Screen (spotify)", screen_quick(g, qs_items)),
    ("USB (spotify-red)", screen_usb(built["spotify-red"])),
    ("Quick Screen (spotify-purple)", screen_quick(built["spotify-purple"], qs_items)),
], 2, os.path.join(ROOT, "preview-screens.png"))
sheet([
    ("Battery 86%", screen_list(g, "Home", menu, 0)),
    ("Charging", screen_list(g, "Home", menu, 0, stat={"level": 52, "charging": True})),
    ("Battery low (15%)", screen_list(g, "Home", menu, 0, stat={"level": 15})),
    ("Hold switch on", screen_list(g, "Home", menu, 0, stat={"level": 86, "locked": True})),
], 2, os.path.join(ROOT, "preview-status.png"))

frames = []
for i in range(36):
    vol = 0.45 + 0.02 * (i - 18) if 18 <= i < 30 else None
    secs = 6 + i // 7
    fr = screen_wps(g, eq_frame=i % 4, progress=secs / 227, volume=vol, elapsed=f"0:{secs:02d}")
    frames.append(fr.resize((W * ZOOM, H * ZOOM), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=128))
frames[0].save(os.path.join(ROOT, "preview-effects.gif"), save_all=True, append_images=frames[1:],
               duration=150, loop=0, optimize=True)

# ------------------------------------------------------------------ zip
zpath = os.path.join(ROOT, "rockbox-spotify-theme.zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for base, _, files in os.walk(THEME_ROOT):
        for fn in sorted(files):
            full = os.path.join(base, fn)
            z.write(full, os.path.relpath(full, THEME_ROOT))
print("ok")
