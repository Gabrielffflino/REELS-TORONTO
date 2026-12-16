"""Reel dinâmico: cenas ilustradas por tema, cortes rápidos, zoom, carimbo de veredito, transições."""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_reel import (W, H, FPS, BG, BG2, ACC, WHITE, GREY, font, ease, wrap, car, tts, make_music)

RED = (235, 64, 64)
GREEN = (40, 200, 110)
BEAT = 0.6

def back_out(t):
    t = max(0.0, min(1.0, t)); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def text_img(text, fnt, color, pad=10):
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    x0, y0, x1, y1 = tmp.textbbox((0, 0), text, font=fnt)
    im = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - x0, pad - y0), text, font=fnt, fill=color)
    return im

def paste_c(img, piece, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    p = piece
    if abs(scale - 1) > 0.01:
        p = p.resize((max(1, int(p.width * scale)), max(1, int(p.height * scale))), Image.BICUBIC)
    if rot:
        p = p.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = p.getchannel("A").point(lambda v: int(v * alpha))
        p = p.copy(); p.putalpha(a)
    img.alpha_composite(p, (int(cx - p.width / 2), int(cy - p.height / 2)))

def kinetic(img, text, fnt, y, t, start, color=WHITE, maxw=W - 160, lh=1.12, hl=None):
    """Palavras entram uma a uma com pulo; hl = palavras destacadas em amarelo."""
    d = ImageDraw.Draw(img)
    lines = wrap(d, text, fnt, maxw)
    k = 0
    sp = d.textlength(" ", font=fnt)
    for line in lines:
        words = line.split()
        lw = d.textlength(line, font=fnt)
        x = (W - lw) / 2
        for w in words:
            ww = d.textlength(w, font=fnt)
            p = (t - start - k * 0.07) / 0.3
            if p > 0:
                col = ACC if hl and w.strip("?!.,").lower() in hl else color
                paste_c(img, text_img(w, fnt, col), x + ww / 2, y + fnt.size * 0.6,
                        scale=0.4 + 0.6 * back_out(p), alpha=min(1, p * 2))
            x += ww + sp
            k += 1
        y += int(fnt.size * lh)
    return y

def background(t, hue=0):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)
    pulse = math.exp(-((t % BEAT) / BEAT) * 5)
    c2 = tuple(min(255, int(v + 14 * pulse)) for v in BG2)
    off = (t * 220) % 240
    for k in range(-4, 14):
        x0 = k * 240 + off
        d.polygon([(x0, 0), (x0 + 60, 0), (x0 - 700, H), (x0 - 760, H)], fill=c2 + (255,))
    rnd = random.Random(3)
    for i in range(40):
        px = (rnd.random() * W - t * (60 + rnd.random() * 200)) % W
        py = rnd.random() * H
        r = 2 + rnd.random() * 3
        d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 176, 32, 70))
    img.alpha_composite(glow_cache(int(18 + 22 * pulse)))
    return img

_GC = {}
def glow_cache(a):
    a = a // 4 * 4
    if a not in _GC:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([W / 2 - 600, H * 0.42 - 600, W / 2 + 600, H * 0.42 + 600], fill=(255, 176, 32, a))
        _GC[a] = g.filter(ImageFilter.GaussianBlur(160))
    return _GC[a]

def car_layer(s, wheel_rot=0.0, color=ACC):
    lay = Image.new("RGBA", (int(520 * s), int(260 * s)), (0, 0, 0, 0))
    car(ImageDraw.Draw(lay), lay.width / 2, lay.height * 0.55, s, color=color, wheel_rot=wheel_rot)
    return lay

def speed_lines(d, t, cx, cy, n=10, length=260):
    rnd = random.Random(int(t * 10))
    for i in range(n):
        y = cy - 120 + rnd.random() * 240
        x = cx - 260 - rnd.random() * 200
        d.line([x - length * rnd.uniform(0.4, 1), y, x, y], fill=(255, 255, 255, 120), width=5)

# ---------- ilustrações ----------
def ill_ladeira(img, t, cy, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ang = math.radians(18)
    x0, y0 = -100, cy - 60
    x1, y1 = W + 100, y0 + (W + 200) * math.tan(ang)
    d.polygon([(x0, y0), (x1, y1), (x1, y1 + 340), (x0, y0 + 340)], fill=(48, 52, 62, 255))
    d.line([(x0, y0), (x1, y1)], fill=(90, 94, 106, 255), width=10)
    for k in range(9):
        f = ((k / 8) + t * 0.6) % 1
        xa = x0 + f * (x1 - x0)
        ya = y0 + f * (y1 - y0) + 150
        d.line([(xa, ya), (xa + 70, ya + 70 * math.tan(ang))], fill=(200, 200, 210, 255), width=10)
    for k in range(5):
        tx = 80 + k * 240
        ty = y0 + (tx - x0) * math.tan(ang) - 20
        d.polygon([(tx, ty - 170), (tx - 55, ty), (tx + 55, ty)], fill=(40, 120, 80, 255))
        d.rectangle([tx - 8, ty, tx + 8, ty + 25], fill=(90, 60, 40, 255))
    img.alpha_composite(lay)
    f = (t * 0.22) % 1.0
    cx = 120 + f * (W - 240)
    ccy = y0 + (cx - x0) * math.tan(ang) - 70
    paste_c(img, car_layer(0.85, wheel_rot=-t * 10), cx, ccy, rot=-18, alpha=a)
    gx, gy = W - 190, cy - 300
    gl = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.ellipse([10, 10, 230, 230], fill=(30, 33, 40, 255), outline=ACC, width=8)
    gd.text((120, 122), "N", font=font("InterDisplay-Black.otf", 120), fill=RED, anchor="mm")
    paste_c(img, gl, gx, gy, scale=1 + 0.06 * math.sin(t * 8), alpha=a)

def ill_motor(img, t, cy, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    sx, sy, r = 360, cy, 210
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(30, 33, 40, 255), outline=WHITE, width=12)
    d.rectangle([sx - 30, sy - r - 60, sx + 30, sy - r - 10], fill=WHITE)
    for k in range(12):
        ang = k * math.pi / 6
        d.line([sx + math.sin(ang) * (r - 40), sy - math.cos(ang) * (r - 40),
                sx + math.sin(ang) * (r - 15), sy - math.cos(ang) * (r - 15)], fill=GREY, width=8)
    sweep = (t * 120) % 360
    d.pieslice([sx - r + 25, sy - r + 25, sx + r - 25, sy + r - 25], -90, -90 + sweep, fill=(255, 176, 32, 110))
    hand = math.radians(sweep)
    d.line([sx, sy, sx + math.sin(hand) * (r - 50), sy - math.cos(hand) * (r - 50)], fill=ACC, width=14)
    d.ellipse([sx - 18, sy - 18, sx + 18, sy + 18], fill=ACC)
    tx, ty = 800, cy
    d.rounded_rectangle([tx - 45, ty - 230, tx + 45, ty + 130], radius=45, fill=(30, 33, 40, 255), outline=WHITE, width=10)
    d.ellipse([tx - 85, ty + 80, tx + 85, ty + 250], fill=(30, 33, 40, 255), outline=WHITE, width=10)
    lvl = 0.25 + 0.6 * ease((t % 3.0) / 2.5)
    top = ty + 130 - lvl * 340
    col = (int(80 + 175 * lvl), int(160 - 100 * lvl), int(255 - 200 * lvl), 255)
    d.rounded_rectangle([tx - 22, top, tx + 22, ty + 150], radius=22, fill=col)
    d.ellipse([tx - 62, ty + 103, tx + 62, ty + 227], fill=col)
    for k in range(3):
        wy = ty - 260 - k * 10
        ph = t * 6 + k
        pts = [(tx - 120 + j * 20, wy - k * 30 + math.sin(ph + j * 0.8) * 10) for j in range(13)]
        d.line(pts, fill=(255, 255, 255, 90), width=6)
    if a < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)

def ill_odometro(img, t, cy, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, r = W / 2, 330
    d.pieslice([cx - r, cy - r, cx + r, cy + r], 160, 380, fill=(30, 33, 40, 255))
    d.arc([cx - r, cy - r, cx + r, cy + r], 160, 380, fill=WHITE, width=14)
    for k in range(11):
        ang = math.radians(160 + k * 22)
        d.line([cx + math.cos(ang) * (r - 60), cy + math.sin(ang) * (r - 60),
                cx + math.cos(ang) * (r - 20), cy + math.sin(ang) * (r - 20)], fill=GREY, width=8)
    nv = math.radians(170 + 25 * (0.5 + 0.5 * math.sin(t * 2.2)))
    d.line([cx, cy, cx + math.cos(nv) * (r - 70), cy + math.sin(nv) * (r - 70)], fill=RED, width=16)
    d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=RED)
    fd = font("InterDisplay-Black.otf", 74)
    digs = "001250"
    bx = cx - 6 * 70 / 2
    for i, ch in enumerate(digs):
        x = bx + i * 70
        d.rounded_rectangle([x + 4, cy + 90, x + 66, cy + 190], radius=10, fill=(14, 16, 20, 255), outline=(70, 74, 84), width=4)
        roll = ease((t - 0.2 - i * 0.1) / 0.6)
        dy = (1 - roll) * 80
        d.text((x + 35, cy + 140 + dy), ch, font=fd, fill=WHITE if i < 5 else ACC, anchor="mm")
    d.text((cx + 6 * 35 + 30, cy + 140), "km", font=font("Inter-Bold.otf", 50), fill=GREY, anchor="lm")
    wx, wy = cx - r - 10, cy - r + 20
    for k in range(4):
        d.line([wx, wy, wx + 220 * math.cos(k * 0.45), wy + 220 * math.sin(k * 0.45)], fill=(200, 200, 210, 120), width=3)
    for rr in (60, 110, 160):
        pts = [(wx + rr * math.cos(k * 0.45), wy + rr * math.sin(k * 0.45)) for k in range(4)]
        d.line(pts, fill=(200, 200, 210, 120), width=3)
    bx2, by2 = cx + r - 80, cy - r - 40
    d.rounded_rectangle([bx2, by2, bx2 + 180, by2 + 100], radius=12, outline=WHITE, width=8)
    d.rectangle([bx2 + 180, by2 + 30, bx2 + 196, by2 + 70], fill=WHITE)
    if int(t * 3) % 2 == 0:
        d.rectangle([bx2 + 14, by2 + 14, bx2 + 50, by2 + 86], fill=RED)
    if a < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)

def ill_estrada(img, t, cy, a=1.0):
    d = ImageDraw.Draw(img)
    d.rectangle([0, cy + 110, W, cy + 120], fill=(60, 64, 74))
    off = (t * 900) % 200
    for k in range(-1, 8):
        x = k * 200 - off
        d.rectangle([x, cy + 160, x + 110, cy + 172], fill=(80, 84, 94))
    speed_lines(d, t, W / 2, cy)
    paste_c(img, car_layer(1.1, wheel_rot=-t * 12), W / 2 + math.sin(t * 3) * 20, cy - 10, alpha=a)


def _fade(lay, a):
    if a < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    return lay

def ill_grafico(img, t, cy, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line([150, cy + 250, W - 150, cy + 250], fill=GREY, width=8)
    hs = [0.35, 0.5, 0.45, 0.7, 1.0]
    for k, h in enumerate(hs):
        g = ease((t - 0.2 - k * 0.12) / 0.5) * h * 480
        x = 190 + k * 150
        d.rounded_rectangle([x, cy + 250 - g, x + 100, cy + 250], radius=14, fill=ACC if k == 4 else (90, 96, 110, 255))
    pts = [(240 + k * 150, cy + 200 - ease((t - 0.2 - k * 0.12) / 0.5) * h * 480) for k, h in enumerate(hs)]
    d.line(pts, fill=WHITE, width=8)
    x, y = pts[-1]
    d.polygon([(x - 30, y + 10), (x + 30, y + 10), (x, y - 40)], fill=WHITE)
    img.alpha_composite(_fade(lay, a))

def ill_dinheiro(img, t, cy, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fs = font("InterDisplay-Black.otf", 90)
    for k in range(6):
        p = ((t * 0.8 + k / 6) % 1)
        x = 220 + (k % 3) * 320 + math.sin(t * 2 + k) * 30
        y = cy - 350 + p * 600
        d.rounded_rectangle([x - 110, y - 55, x + 110, y + 55], radius=12, fill=(40, 160, 90, int(230 * math.sin(p * math.pi))))
        d.text((x, y), "R$", font=fs, fill=(220, 255, 230, int(255 * math.sin(p * math.pi))), anchor="mm")
    for k in range(5):
        cx = W / 2 - 160 + k * 80
        d.ellipse([cx - 60, cy + 250 - k * 6, cx + 60, cy + 290 - k * 6], fill=ACC, outline=(200, 130, 10), width=6)
    img.alpha_composite(_fade(lay, a))

def ill_eletrico(img, t, cy, a=1.0):
    d = ImageDraw.Draw(img)
    paste_c(img, car_layer(1.0, color=(70, 170, 255)), W / 2 - 160, cy + 60, alpha=a)
    px, py = W - 230, cy - 80
    d.rounded_rectangle([px - 70, py - 160, px + 70, py + 260], radius=24, fill=(30, 33, 40), outline=WHITE, width=8)
    lvl = (t * 0.4) % 1
    d.rounded_rectangle([px - 45, py - 130, px + 45, py - 30], radius=10, outline=GREEN, width=6)
    d.rectangle([px - 37, py - 38 - lvl * 84, px + 37, py - 38], fill=GREEN)
    d.line([px, py + 260, px - 60, cy + 120, W / 2 + 40, cy + 60], fill=WHITE, width=10)
    bolt = [(0, -60), (-30, 10), (-5, 10), (-20, 70), (35, -10), (8, -10), (25, -60)]
    bx, by = W / 2 - 160, cy - 160
    sc = 1 + 0.15 * math.sin(t * 8)
    d.polygon([(bx + x * 1.6 * sc, by + y * 1.6 * sc) for x, y in bolt], fill=ACC)

def ill_podio(img, t, cy, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fs = font("InterDisplay-Black.otf", 110)
    for pos, x, h in ((2, W / 2 - 300, 260), (1, W / 2, 380), (3, W / 2 + 300, 180)):
        g = ease((t - 0.2 - pos * 0.15) / 0.5) * h
        d.rectangle([x - 140, cy + 300 - g, x + 140, cy + 300], fill=ACC if pos == 1 else (90, 96, 110, 255))
        if g > 120:
            d.text((x, cy + 300 - g + 80), str(pos), font=fs, fill=BG if pos == 1 else WHITE, anchor="mm")
        car(d, x, cy + 300 - g - 70, 0.55, color=WHITE if pos == 1 else GREY)
    img.alpha_composite(_fade(lay, a))

def ill_versus(img, t, cy, a=1.0):
    p = ease(t / 0.6)
    paste_c(img, car_layer(0.8, color=ACC), -300 + p * 560, cy - 120, alpha=a)
    paste_c(img, car_layer(0.8, color=(70, 170, 255)).transpose(Image.FLIP_LEFT_RIGHT), W + 300 - p * 560, cy + 180, alpha=a)
    vs = text_img("X", font("InterDisplay-Black.otf", 200), WHITE)
    paste_c(img, vs, W / 2, cy + 30, scale=max(0.01, back_out((t - 0.4) / 0.3)) * (1 + 0.06 * math.sin(t * 9)), alpha=a)

ILL = {"ladeira": ill_ladeira, "motor": ill_motor, "odometro": ill_odometro, "estrada": ill_estrada,
       "grafico": ill_grafico, "dinheiro": ill_dinheiro, "eletrico": ill_eletrico, "podio": ill_podio, "versus": ill_versus}

def stamp(img, word, color, t, start, cx, cy, size=170):
    p = (t - start) / 0.28
    if p <= 0:
        return
    fs = font("InterDisplay-Black.otf", size)
    ti = text_img(word, fs, WHITE, pad=30)
    box = Image.new("RGBA", (ti.width + 60, ti.height + 30), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, box.width - 1, box.height - 1], radius=28, fill=color + (255,))
    box.alpha_composite(ti, (30, 15))
    sc = 2.4 - 1.4 * ease(p) if p < 1 else 1 + 0.03 * math.sin((t - start) * 9)
    paste_c(img, box, cx, cy, scale=sc, alpha=min(1, p * 1.5), rot=-6)

def wipe(img, t, dur):
    """Painel diagonal amarelo cobrindo a entrada (sai) e a saída (entra) da cena."""
    d = ImageDraw.Draw(img)
    if t < 0.22:
        p = ease(t / 0.22)
        x = -200 + p * (W + 900)
        d.polygon([(x, 0), (W + 900, 0), (W + 900, H), (x - 500, H)], fill=ACC)
    rest = dur - t
    if rest < 0.18:
        p = ease(1 - rest / 0.18)
        x = -800 + p * (W + 1000)
        d.polygon([(-800, 0), (x + 500, 0), (x, H), (-800, H)], fill=ACC)

# ---------- cenas ----------
def scene_hook(img, t, R, dur):
    d = ImageDraw.Draw(img)
    p = ease(t / 0.8)
    cx = -350 + p * (W / 2 + 350)
    road_y = 1480
    d.rectangle([0, road_y, W, road_y + 8], fill=(60, 64, 74))
    off = (t * 1200) % 200
    for k in range(-1, 8):
        d.rectangle([k * 200 - off, road_y + 40, k * 200 - off + 110, road_y + 52], fill=(80, 84, 94))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    speed_lines(ImageDraw.Draw(lay), t, cx, 1380, n=14)
    img.alpha_composite(lay)
    bounce = math.sin(t * 14) * 4 if p >= 1 else 0
    paste_c(img, car_layer(1.25, wheel_rot=-t * 14), cx, 1370 + bounce)
    fb = font("InterDisplay-Black.otf", 118)
    y = kinetic(img, R["gancho"], fb, 330, t, 0.15, hl=set(R.get("destaques", [])))
    p2 = back_out((t - 0.9) / 0.35)
    if t > 0.9:
        fs = font("Inter-Bold.otf", 60)
        tw = d.textlength(R["subgancho"], font=fs)
        pill = Image.new("RGBA", (int(tw + 80), 110), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle([0, 0, pill.width - 1, 109], radius=55, fill=ACC)
        pd.text((40, 55), R["subgancho"], font=fs, fill=BG, anchor="lm")
        paste_c(img, pill, W / 2, y + 110, scale=max(0.01, p2), rot=3 * math.sin(t * 4))

def scene_tip(img, t, R, i, dur, t_verd):
    d = ImageDraw.Draw(img)
    dica = R["dicas"][i]
    n = len(R["dicas"])
    fnum = font("InterDisplay-Black.otf", 200)
    paste_c(img, text_img(str(i + 1), fnum, ACC), 150, 250, scale=back_out(t / 0.3))
    fsm = font("Inter-SemiBold.otf", 44)
    d.text((270, 250), f"{R.get('rotulo', 'DICA')} {i + 1} DE {n}", font=fsm, fill=GREY, anchor="lm")
    ft = font("InterDisplay-ExtraBold.otf", 96)
    y = kinetic(img, dica["titulo"], ft, 400, t, 0.15, hl={w.lower() for w in dica.get("destaques", [])})
    ill = ILL.get(dica.get("cena", "estrada"), ill_estrada)
    if t < t_verd + 0.3:
        a = 1.0 if t < t_verd else 1 - ease((t - t_verd) / 0.3)
        sl = (1 - ease(t / 0.45)) * 500
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ill(lay, t, 1180 + sl, 1.0)
        if a < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(lay)
    if t >= t_verd:
        v = (dica.get("veredito") or dica.get("selo") or "").upper()
        if v:
            col = RED if v.startswith("MITO") else GREEN if v.startswith("VERDADE") else (60, 130, 240)
            stamp(img, v + ("!" if v in ("MITO", "VERDADE") else ""), col, t, t_verd, W / 2, y + 170)
        fx = font("Inter-SemiBold.otf", 58)
        lines = wrap(d, dica["texto"], fx, W - 180)
        yy = y + 380
        for k, line in enumerate(lines):
            p = ease((t - t_verd - 0.35 - k * 0.12) / 0.35)
            if p > 0:
                paste_c(img, text_img(line, fx, (230, 232, 238)), W / 2 + (1 - p) * 300, yy + 35, alpha=p)
            yy += int(58 * 1.4)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ill(lay, t, 1640, 1.0)
        small = lay.resize((W // 2, H // 2)).crop((0, 600, W // 2, H // 2))
        pa = ease((t - t_verd - 0.6) / 0.4)
        if pa > 0:
            small.putalpha(small.getchannel("A").point(lambda v: int(v * 0.55 * pa)))
            img.alpha_composite(small, (W // 4, H - small.height - 60))

def heart(d, cx, cy, s, col):
    d.ellipse([cx - s, cy - s * 0.6, cx, cy + s * 0.4], fill=col)
    d.ellipse([cx, cy - s * 0.6, cx + s, cy + s * 0.4], fill=col)
    d.polygon([(cx - s * 0.97, cy), (cx + s * 0.97, cy), (cx, cy + s * 1.1)], fill=col)

def scene_cta(img, t, R, dur):
    d = ImageDraw.Draw(img)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    rnd = random.Random(11)
    for k in range(14):
        st = rnd.random() * 2
        x = (60 + rnd.random() * 150) if k % 4 < 2 else (W - 60 - rnd.random() * 150)
        pr = ((t - st) % 2.4) / 2.4
        yv = 1850 - pr * 1300
        al = int(200 * math.sin(pr * math.pi))
        if k % 2:
            heart(ld, x, yv, 26 + rnd.random() * 20, (235, 64, 90, al))
        else:
            ld.rounded_rectangle([x - 34, yv - 24, x + 34, yv + 24], radius=18, fill=(255, 176, 32, al))
            ld.polygon([(x - 10, yv + 22), (x - 26, yv + 44), (x + 6, yv + 22)], fill=(255, 176, 32, al))
    img.alpha_composite(lay)
    p = ease(t / 0.6)
    paste_c(img, car_layer(1.35, wheel_rot=-(1 - p) * 20), W / 2 + (1 - p) * -700, 640)
    fb = font("InterDisplay-Black.otf", 108)
    y = kinetic(img, R["cta"], fb, 900, t, 0.2)
    fs = font("Inter-Medium.otf", 52)
    for k, line in enumerate(wrap(d, R["cta_sub"], fs, W - 220)):
        pa = ease((t - 0.7 - k * 0.1) / 0.35)
        if pa > 0:
            paste_c(img, text_img(line, fs, GREY), W / 2, y + 60 + k * 68, alpha=pa)
    y += 60 + 2 * 68
    if t > 1.0:
        fbtn = font("Inter-Bold.otf", 56)
        lbl = "SEGUIR  " + R["marca"]
        tw = d.textlength(lbl, font=fbtn)
        btn = Image.new("RGBA", (int(tw + 120), 120), (0, 0, 0, 0))
        bd = ImageDraw.Draw(btn)
        bd.rounded_rectangle([0, 0, btn.width - 1, 119], radius=60, fill=ACC)
        bd.text((60, 60), lbl, font=fbtn, fill=BG, anchor="lm")
        sc = back_out((t - 1.0) / 0.35) * (1 + 0.05 * math.sin((t - 1.0) * 2 * math.pi / BEAT))
        paste_c(img, btn, W / 2, y + 130, scale=sc)

def header(img, marca, prog):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 12], fill=(40, 44, 52))
    d.rectangle([0, 0, int(W * prog), 12], fill=ACC)
    d.text((W - 90, 80), marca, font=font("Inter-SemiBold.otf", 36), fill=GREY, anchor="ra")

def frame(R, scene, t, dur, elapsed, total, extra):
    img = background(elapsed + t)
    kind = scene[0]
    if kind == "hook":
        scene_hook(img, t, R, dur)
    elif kind == "cta":
        scene_cta(img, t, R, dur)
    else:
        scene_tip(img, t, R, scene[1], dur, extra)
    header(img, R["marca"], (elapsed + t) / total)
    z = 1 + 0.07 * (1 - ease(t / 0.35))
    if kind == "tip" and extra <= t < extra + 0.25:
        z += 0.03 * (1 - (t - extra) / 0.25)
    if z > 1.001:
        cw, ch = int(W / z), int(H / z)
        img = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
    if kind == "tip" and extra <= t < extra + 0.22:
        rnd = random.Random(int(t * 100))
        dx, dy = rnd.randint(-18, 18), rnd.randint(-18, 18)
        base = Image.new("RGBA", (W, H), BG + (255,))
        base.alpha_composite(img, (dx, dy)) if dx >= 0 and dy >= 0 else base.paste(img, (dx, dy))
        img = base
    wipe(img, t, dur)
    return img

def verdict_time(fala, dur_voz, lead):
    low = fala.lower()
    if "|" in fala:
        return lead + dur_voz * low.find("|") / max(1, len(low)) - 0.1
    for key in ("mito", "verdade"):
        k = low.find(key)
        if k > 0:
            return lead + dur_voz * k / max(1, len(low)) - 0.1
    return lead + dur_voz * 0.45

def render(R, out, workdir):
    os.makedirs(workdir, exist_ok=True)
    falas = [R["fala_gancho"]] + [d["fala"] for d in R["dicas"]] + [R["fala_cta"]]
    vozes, vd = [], []
    for k, f in enumerate(falas):
        wav = os.path.join(workdir, f"voz{k}.wav")
        vozes.append(wav); vd.append(tts(" ".join(f.replace("|", " ").split()), wav))
    nd = len(R["dicas"])
    base = [4.5] + [6.0] * nd + [6.0]
    lead = [1.3] + [0.9] * nd + [0.8]
    tail = [0.9] + [1.3] * nd + [2.6]
    durs = [max(b, lead[k] + vd[k] + tail[k]) for k, b in enumerate(base)]
    scenes = [("hook", None)] + [("tip", i) for i in range(nd)] + [("cta", None)]
    extras = [None] + [verdict_time(R["dicas"][i]["fala"], vd[i + 1], lead[i + 1]) for i in range(nd)] + [None]
    total = sum(durs)
    files, elapsed = [], 0.0
    for idx, sc in enumerate(scenes):
        dur = durs[idx]
        part = os.path.join(workdir, f"s{idx}.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", part]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(int(round(dur * FPS))):
            pr.stdin.write(frame(R, sc, f / FPS, dur, elapsed, total, extras[idx]).convert("RGB").tobytes())
        pr.stdin.close()
        if pr.wait() != 0:
            sys.exit("falha no render")
        files.append(part); elapsed += dur
    lst = os.path.join(workdir, "list.txt")
    open(lst, "w").writelines(f"file '{os.path.abspath(p)}'\n" for p in files)
    silent = os.path.join(workdir, "silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    music = os.path.join(workdir, "music.wav")
    make_music(total, music)
    # efeitos: "whoosh" nas transições e "impacto" nos carimbos
    import numpy as np, wave
    SR = 44100
    n = int(total * SR) + SR
    fx = np.zeros(n)
    rng = np.random.default_rng(5)
    acc = 0.0
    for idx in range(len(scenes)):
        s0 = int(acc * SR)
        L = int(0.35 * SR)
        tt = np.arange(L) / SR
        wn = rng.standard_normal(L) * np.sin(np.pi * tt / 0.35) ** 2
        wn = np.convolve(wn, np.ones(12) / 12, mode="same")
        fx[s0:s0 + L] += 0.5 * wn[: max(0, min(L, n - s0))]
        if extras[idx] is not None:
            s1 = int((acc + extras[idx]) * SR)
            L2 = int(0.4 * SR)
            t2 = np.arange(L2) / SR
            boom = np.sin(2 * np.pi * (45 + 120 * np.exp(-t2 * 30)) * t2) * np.exp(-t2 * 9)
            fx[s1:s1 + L2] += 0.9 * boom[: max(0, min(L2, n - s1))]
        acc += durs[idx]
    fx /= np.max(np.abs(fx)) + 1e-9
    fxw = os.path.join(workdir, "fx.wav")
    with wave.open(fxw, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((fx * 0.7 * 32767).astype(np.int16).tobytes())
    starts, acc = [], 0.0
    for k in range(len(scenes)):
        starts.append(acc + lead[k]); acc += durs[k]
    inputs, filt = ["-i", fxw], []
    for k, wav in enumerate(vozes):
        inputs += ["-i", wav]
        ms = int(starts[k] * 1000)
        filt.append(f"[{k + 3}:a]adelay={ms}|{ms},aformat=channel_layouts=stereo[v{k}]")
    filt.append("".join(f"[v{k}]" for k in range(len(vozes))) + f"amix=inputs={len(vozes)}:normalize=0,apad[voz]")
    filt.append("[voz]asplit[voz1][voz2]")
    filt.append(f"[1:a]volume=0.36,atrim=0:{total},afade=t=in:d=1.2,afade=t=out:st={total - 2.8}:d=2.8[mus]")
    filt.append("[mus][voz1]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[duck]")
    filt.append(f"[2:a]volume=0.35,aformat=channel_layouts=stereo[fx]")
    filt.append(f"[duck][voz2][fx]amix=inputs=3:normalize=0,atrim=0:{total},alimiter=limit=0.95[aout]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", music] + inputs +
                   ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    R = json.load(open(sys.argv[1], encoding="utf-8"))
    if len(sys.argv) > 3 and sys.argv[3] == "--stills":
        b = os.path.splitext(sys.argv[2])[0]
        shots = [("hook", None, 2.0, 2.8, None)] + \
                [("tip", i, tt, 4.5, 1.6) for i in range(len(R["dicas"])) for tt in (1.0, 3.2)] + [("cta", None, 2.5, 3.5, None)]
        for k, (kind, i, t, dur, ex) in enumerate(shots):
            frame(R, (kind, i), t, dur, 0, 10, ex).convert("RGB").save(f"{b}_{k}.png")
    else:
        render(R, sys.argv[2], os.path.splitext(sys.argv[2])[0] + "_parts")
