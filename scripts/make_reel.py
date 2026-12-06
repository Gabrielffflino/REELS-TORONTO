import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (14, 16, 20)
BG2 = (26, 29, 36)
ACC = (255, 176, 32)
WHITE = (245, 246, 248)
GREY = (160, 166, 178)
FD = "/usr/share/fonts/opentype/inter/"

def font(name, size):
    return ImageFont.truetype(FD + name, size)

def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= maxw:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def text_block(img, lines, fnt, y, color, t, delay=0.0, lh=1.18, align="left", x=90, step=0.18, dur=0.6):
    d = ImageDraw.Draw(img)
    size = fnt.size
    for i, line in enumerate(lines):
        p = ease((t - delay - i * step) / dur)
        if p <= 0:
            y += int(size * lh)
            continue
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        dy = int((1 - p) * 60)
        lx = x if align == "left" else (W - ld.textlength(line, font=fnt)) / 2
        ld.text((lx, y + dy), line, font=fnt, fill=color + (int(255 * p),))
        img.alpha_composite(layer)
        y += int(size * lh)
    return y

def background(t):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)
    off = (t * 80) % 240
    for k in range(-4, 14):
        x0 = k * 240 + off
        d.polygon([(x0, 0), (x0 + 60, 0), (x0 - 700, H), (x0 - 760, H)], fill=BG2 + (255,))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(30):
        a = int(150 * (i / 30) ** 2)
        sd.rectangle([0, H - 600 + i * 20, W, H - 580 + i * 20], fill=(0, 0, 0, a))
    img.alpha_composite(shade)
    return img

def car(d, cx, cy, s, color=ACC, wheel_rot=0.0):
    body = [cx - 210 * s, cy - 40 * s, cx + 210 * s, cy + 40 * s]
    d.rounded_rectangle(body, radius=int(36 * s), fill=color)
    d.polygon([(cx - 120 * s, cy - 38 * s), (cx - 70 * s, cy - 105 * s),
               (cx + 80 * s, cy - 105 * s), (cx + 140 * s, cy - 38 * s)], fill=color)
    d.polygon([(cx - 98 * s, cy - 44 * s), (cx - 60 * s, cy - 92 * s),
               (cx - 2 * s, cy - 92 * s), (cx - 2 * s, cy - 44 * s)], fill=BG)
    d.polygon([(cx + 12 * s, cy - 44 * s), (cx + 12 * s, cy - 92 * s),
               (cx + 72 * s, cy - 92 * s), (cx + 116 * s, cy - 44 * s)], fill=BG)
    d.rounded_rectangle([cx + 180 * s, cy - 20 * s, cx + 206 * s, cy - 4 * s], radius=4, fill=WHITE)
    for wx in (cx - 125 * s, cx + 125 * s):
        r = 46 * s
        d.ellipse([wx - r, cy + 40 * s - r, wx + r, cy + 40 * s + r], fill=(20, 20, 24))
        r2 = 20 * s
        d.ellipse([wx - r2, cy + 40 * s - r2, wx + r2, cy + 40 * s + r2], fill=GREY)
        for k in range(3):
            a = wheel_rot + k * 2 * math.pi / 3
            d.line([wx, cy + 40 * s, wx + math.cos(a) * r2, cy + 40 * s + math.sin(a) * r2],
                   fill=(60, 60, 66), width=max(2, int(5 * s)))

def road(d, t, y):
    d.rectangle([0, y, W, y + 8], fill=(60, 64, 74))
    off = (t * 900) % 200
    for k in range(-1, 8):
        x = k * 200 - off
        d.rectangle([x, y + 40, x + 110, y + 52], fill=(80, 84, 94))

def header(img, marca, prog):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=(40, 44, 52))
    d.rectangle([0, 0, int(W * prog), 10], fill=ACC)
    f = font("Inter-SemiBold.otf", 38)
    d.text((90, 90), marca, font=f, fill=GREY)

def scene_hook(img, t, R):
    d = ImageDraw.Draw(img)
    p = ease(t / 1.8)
    cx = -300 + p * (W / 2 + 300)
    road(d, t if p < 1 else 1.8 + (t - 1.8) * 0.15, 1460)
    car(d, cx, 1360, 1.15, wheel_rot=-cx / 40)
    fb = font("InterDisplay-Black.otf", 112)
    lines = wrap(d, R["gancho"], fb, W - 180)
    y = text_block(img, lines, fb, 380, WHITE, t, delay=0.9)
    fs = font("Inter-Bold.otf", 56)
    p2 = ease((t - 1.9) / 0.5)
    if p2 > 0:
        tw = d.textlength(R["subgancho"], font=fs)
        d.rounded_rectangle([90, y + 40, 90 + (tw + 60) * p2, y + 40 + 96], radius=48, fill=ACC)
        if p2 > 0.7:
            d.text((120, y + 54), R["subgancho"], font=fs, fill=BG)

def scene_tip(img, t, R, i):
    d = ImageDraw.Draw(img)
    dica = R["dicas"][i]
    n = len(R["dicas"])
    p = ease(t / 0.4)
    fnum = font("InterDisplay-Black.otf", 360)
    num = f"{i + 1}"
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((70, 260 - (1 - p) * 80), num, font=fnum, fill=ACC + (int(255 * p),))
    img.alpha_composite(layer)
    fsm = font("Inter-SemiBold.otf", 44)
    d.text((340 + (1 - p) * 40, 520), f"{R.get('rotulo', 'DICA')} {i + 1} DE {n}", font=fsm, fill=GREY)
    ft = font("InterDisplay-ExtraBold.otf", 92)
    y = text_block(img, wrap(d, dica["titulo"], ft, W - 180), ft, 760, WHITE, t, delay=0.4)
    pb = ease((t - 1.0) / 0.5)
    d.rectangle([90, y + 30, 90 + 160 * pb, y + 42], fill=ACC)
    fx = font("Inter-Medium.otf", 54)
    text_block(img, wrap(d, dica["texto"], fx, W - 180), fx, y + 100, (215, 218, 226), t, delay=1.4, lh=1.35, step=0.35)
    road(d, t, 1700)
    car(d, -200 + ((t * 260) % (W + 400)), 1661, 0.45, wheel_rot=-t * 8)

def scene_cta(img, t, R):
    d = ImageDraw.Draw(img)
    p = ease(t / 0.9)
    car(d, W / 2, 700 - (1 - p) * 60, 1.3, wheel_rot=0)
    fb = font("InterDisplay-Black.otf", 104)
    y = text_block(img, wrap(d, R["cta"], fb, W - 180), fb, 1000, WHITE, t, delay=0.4, align="center")
    fs = font("Inter-Medium.otf", 52)
    y = text_block(img, wrap(d, R["cta_sub"], fs, W - 220), fs, y + 40, GREY, t, delay=1.1, align="center", lh=1.3)
    pb = ease((t - 1.8) / 0.5)
    if pb > 0:
        fbtn = font("Inter-Bold.otf", 54)
        label = R["marca"]
        tw = d.textlength(label, font=fbtn)
        bw = (tw + 120) * pb
        d.rounded_rectangle([W / 2 - bw / 2, y + 80, W / 2 + bw / 2, y + 190], radius=55, fill=ACC)
        if pb > 0.8:
            d.text((W / 2 - tw / 2, y + 104), label, font=fbtn, fill=BG)

VOICE = os.environ.get("REEL_VOICE", "/home/claude/voices/pt_BR-cadu-medium.onnx")
SR = 44100
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def tts(text, out_wav):
    from voz_br import melhor_fala
    raw = out_wav + ".raw.wav"
    nota, ouvido = melhor_fala(VOICE, text, raw)
    print(f"[locução] nota {nota if nota is None else round(nota, 2)} | {ouvido}", file=sys.stderr)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                    "aecho=0.9:0.6:4|9:0.25|0.15,flanger=delay=1:depth=0.5:regen=25:speed=0.2,"
                    "highpass=f=90,equalizer=f=2800:t=q:w=1:g=3,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
                    "loudnorm=I=-15:TP=-1.5:LRA=7", "-ar", str(SR), "-ac", "1", out_wav], check=True)
    os.remove(raw)
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_wav],
                         capture_output=True, text=True, check=True).stdout
    return float(out)

def make_music(total, out_wav, bpm=100):
    import numpy as np, wave
    n = int(total * SR) + SR
    t = np.arange(n) / SR
    beat = 60 / bpm
    bar = beat * 4
    chords = [(57, 60, 64), (53, 57, 60), (48, 55, 64), (55, 59, 62)]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    mix = np.zeros(n)
    idx = (t // bar).astype(int) % 4
    for c in range(4):
        mask = idx == c
        tt = t[mask]
        pad = sum(sum(np.sin(2 * np.pi * hz(m) * h * tt) / h ** 1.6 for h in (1, 2, 3)) for m in chords[c])
        bass = np.sin(2 * np.pi * hz(chords[c][0] - 24) * tt)
        bp = (tt % beat) / beat
        bass *= np.exp(-3 * bp)
        mix[mask] += 0.05 * pad + 0.22 * bass
    perc = np.zeros(n)
    pb = t % beat
    perc += 0.6 * np.sin(2 * np.pi * (50 + 90 * np.exp(-pb * 40)) * pb) * np.exp(-pb * 14)
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n)
    noise = noise - np.concatenate([[0], noise[:-1]])
    ph = (t + beat / 2) % beat
    perc += 0.05 * noise * np.exp(-ph * 60)
    mix += perc * np.clip((t - 1.5) / 2.5, 0, 1)
    pulse = 0.85 + 0.15 * np.sin(2 * np.pi * t / bar)
    mix *= pulse
    mix /= np.max(np.abs(mix)) + 1e-9
    intro = np.clip(t / 0.8, 0, 1) ** 2
    mix *= intro
    mix /= np.max(np.abs(mix)) + 1e-9
    stereo = np.stack([mix, np.roll(mix, 220)], axis=1)
    data = (stereo * 0.8 * 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())

def render(R, out, workdir):
    os.makedirs(workdir, exist_ok=True)
    falas = [R.get("fala_gancho") or f'{R["gancho"]} {R["subgancho"]}.']
    falas += [d.get("fala") or f'{d["titulo"]}. {d["texto"]}' for d in R["dicas"]]
    falas.append(R.get("fala_cta") or f'{R["cta"]} {R["cta_sub"]}')
    vozes, durs = [], []
    for k, fala in enumerate(falas):
        wav = os.path.join(workdir, f"voz{k}.wav")
        vozes.append(wav)
        durs.append(tts(fala, wav))
    base = [4.5] + [6.0] * len(R["dicas"]) + [6.0]
    lead = [1.3] + [0.9] * len(R["dicas"]) + [0.8]
    tail = [0.9] + [1.3] * len(R["dicas"]) + [2.6]
    durs = [max(b, lead[k] + durs[k] + tail[k]) for k, b in enumerate(base)]
    scenes = [("hook", durs[0], lambda im, t: scene_hook(im, t, R))]
    for i in range(len(R["dicas"])):
        scenes.append((f"tip{i}", durs[i + 1], lambda im, t, i=i: scene_tip(im, t, R, i)))
    scenes.append(("cta", durs[-1], lambda im, t: scene_cta(im, t, R)))
    total = sum(s[1] for s in scenes)
    files, elapsed = [], 0.0
    for name, dur, fn in scenes:
        tmp = os.path.join(workdir, f"{name}.tmp.mp4")
        final = os.path.join(workdir, f"{name}.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19",
               "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        nf = int(round(dur * FPS))
        for f in range(nf):
            t = f / FPS
            img = background(elapsed + t)
            fn(img, t)
            header(img, R["marca"], (elapsed + t) / total)
            fin = 0.9 if name == "hook" else 0.25
            fout = 1.2 if name == "cta" else 0.25
            a = min(1.0, t / fin, (dur - t) / fout)
            if a < 1:
                img = Image.blend(Image.new("RGBA", (W, H), BG + (255,)), img, max(0.0, a))
            pr.stdin.write(img.convert("RGB").tobytes())
        pr.stdin.close()
        if pr.wait() != 0:
            sys.exit(f"falha ao renderizar {name}")
        os.replace(tmp, final)
        files.append(final)
        elapsed += dur
    lst = os.path.join(workdir, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in files)
    silent = os.path.join(workdir, "silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", silent], check=True)
    music = os.path.join(workdir, "music.wav")
    make_music(total, music)
    inputs, filt, starts, acc = [], [], [], 0.0
    for k, (name, dur, _) in enumerate(scenes):
        starts.append(acc + lead[k]); acc += dur
    for k, wav in enumerate(vozes):
        inputs += ["-i", wav]
        ms = int(starts[k] * 1000)
        filt.append(f"[{k + 2}:a]adelay={ms}|{ms},aformat=channel_layouts=stereo[v{k}]")
    vmix = "".join(f"[v{k}]" for k in range(len(vozes)))
    filt.append(f"{vmix}amix=inputs={len(vozes)}:normalize=0,apad[voz]")
    filt.append("[voz]asplit[voz1][voz2]")
    filt.append(f"[1:a]volume=0.32,atrim=0:{total},afade=t=in:d=1.2,afade=t=out:st={total - 2.8}:d=2.8[mus]")
    filt.append("[mus][voz1]sidechaincompress=threshold=0.03:ratio=5:attack=60:release=600[duck]")
    filt.append(f"[duck][voz2]amix=inputs=2:normalize=0,atrim=0:{total},alimiter=limit=0.95[aout]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", music] + inputs +
                   ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)

def still(R, scene, t, out):
    img = background(1.0)
    fns = {"hook": lambda: scene_hook(img, t, R), "cta": lambda: scene_cta(img, t, R)}
    if scene.startswith("tip"):
        scene_tip(img, t, R, int(scene[3:]))
    else:
        fns[scene]()
    header(img, R["marca"], 0.5)
    img.convert("RGB").save(out)

if __name__ == "__main__":
    R = json.load(open(sys.argv[1], encoding="utf-8"))
    if len(sys.argv) > 3 and sys.argv[3] == "--stills":
        base = os.path.splitext(sys.argv[2])[0]
        still(R, "hook", 4.0, base + "_hook.png")
        still(R, "tip0", 5.5, base + "_tip0.png")
        still(R, "cta", 4.5, base + "_cta.png")
    else:
        render(R, sys.argv[2], os.path.splitext(sys.argv[2])[0] + "_parts")
