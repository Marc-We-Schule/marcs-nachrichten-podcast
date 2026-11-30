#!/usr/bin/env python3
"""Baut aus einer Podcast-Folge ein Nachrichtenvideo (Look A, Klassisches Studio).
Ton und Kapitel kommen aus der Folge. Symbolbilder: frei lizenziert (Wikimedia Commons), mit Quellenangabe.
Der Sprecher ist eine gezeichnete, als KI gekennzeichnete Figur; der Mund folgt der Lautstärke der Stimme.

Aufruf: python3 video.py FOLGEN_ID --repo PODCAST_REPO --out video.mp4 [--bilder bilder.json] [--cache ordner] [--fps 20] [--max 60]
"""
import argparse, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bilder

W, H = 1280, 720
PX0, PY0, PX1, PY1 = 600, 136, 1240, 500                    # Bildfläche
FONTDIRS = ["/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", "/usr/share/fonts/TTF/"]
def F(name, size):
    for d in FONTDIRS:
        if os.path.exists(d + name): return ImageFont.truetype(d + name, size)
    return ImageFont.load_default()
C = dict(bg=((10, 25, 60), (30, 70, 130)), floor=(14, 28, 66), desk=(28, 44, 92), desk_top=(205, 214, 232), panel=(255, 255, 255),
         panel_fg=(15, 25, 50), accent=(220, 30, 40), lt_bg=(255, 255, 255), lt_fg=(10, 25, 60), text=(255, 255, 255), navy=(10, 25, 60),
         suit=(18, 22, 38), suit2=(30, 36, 58), shirt=(245, 245, 250), tie=(220, 30, 40), hair=(60, 40, 30), hair2=(88, 62, 46), skin=(236, 196, 168), skin2=(226, 176, 148))
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]

def lerp(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def hintergrund():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=lerp(C["bg"][0], C["bg"][1], y / H))
    d.rectangle([0, 560, W, H], fill=C["floor"])
    for i in range(0, W, 80): d.line([(i, 0), (i - 200, 560)], fill=lerp(C["bg"][0], C["bg"][1], .5), width=2)
    return im

# ---------- Sprecher: verbesserte Zeichnung, 7 Mundstufen x Augen offen/zu ----------
def sprecher(mund, augen_zu):
    S = 3; w, h = 420, 560
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = lambda *v: [x * S for x in v]
    d.rounded_rectangle(s(20, 330, 400, 660), radius=100 * S, fill=C["suit"])                       # Sakko
    d.polygon(s(150, 335, 210, 440, 270, 335, 250, 330, 210, 372, 170, 330), fill=C["shirt"])        # Hemd
    d.polygon(s(150, 335, 130, 470, 205, 400), fill=C["suit2"]); d.polygon(s(270, 335, 290, 470, 215, 400), fill=C["suit2"])   # Revers
    d.polygon(s(198, 372, 222, 372, 230, 470, 210, 495, 190, 470), fill=C["tie"])                    # Krawatte
    d.polygon(s(195, 358, 225, 358, 218, 380, 202, 380), fill=C["tie"])                              # Knoten
    d.rectangle(s(178, 285, 242, 345), fill=C["skin2"])                                              # Hals
    for ex in (112, 308): d.ellipse(s(ex - 14, 190, ex + 14, 238), fill=C["skin"])                   # Ohren
    d.ellipse(s(120, 105, 300, 322), fill=C["skin"])                                                 # Kopf
    d.pieslice(s(112, 86, 308, 262), 180, 360, fill=C["hair"])                                       # Haare
    d.polygon(s(112, 175, 132, 140, 160, 120, 200, 112, 150, 135, 128, 190), fill=C["hair2"])        # Haarsträhne
    d.rectangle(s(112, 170, 128, 212), fill=C["hair"]); d.rectangle(s(292, 170, 308, 212), fill=C["hair"])
    d.ellipse(s(132, 235, 162, 255), fill=(240, 170, 150)); d.ellipse(s(258, 235, 288, 255), fill=(240, 170, 150))   # Wangen
    for ex in (170, 250):
        if augen_zu: d.arc(s(ex - 14, 204, ex + 14, 226), 200, 340, fill=(40, 30, 30), width=3 * S)
        else:
            d.ellipse(s(ex - 12, 203, ex + 12, 226), fill=(255, 255, 255)); d.ellipse(s(ex - 6, 206, ex + 6, 222), fill=(50, 70, 90)); d.ellipse(s(ex - 2, 210, ex + 2, 214), fill=(10, 10, 14))
    d.line(s(150, 188, 188, 184), fill=C["hair"], width=5 * S); d.line(s(232, 184, 270, 188), fill=C["hair"], width=5 * S)   # Brauen
    d.line(s(210, 228, 204, 252), fill=C["skin2"], width=3 * S); d.line(s(204, 252, 214, 253), fill=C["skin2"], width=3 * S)   # Nase
    oh = [1, 5, 10, 16, 22, 27, 32][mund]; ow = 32 - mund * 1.6                                      # Mund: Höhe und Breite
    cy = 276
    if mund == 0: d.arc(s(190, cy - 6, 230, cy + 8), 20, 160, fill=(150, 70, 70), width=3 * S)
    else:
        d.ellipse(s(210 - ow, cy - oh / 3, 210 + ow, cy + oh), fill=(110, 35, 45))
        if mund >= 2: d.rectangle(s(210 - ow * .7, cy - oh / 3 + 1, 210 + ow * .7, cy - oh / 3 + 6), fill=(250, 250, 250))
        if mund >= 4: d.ellipse(s(210 - ow * .5, cy + oh * .45, 210 + ow * .5, cy + oh - 2), fill=(190, 80, 90))
    return im.resize((w, h), Image.LANCZOS)

# ---------- Ton -> Mundbewegung ----------
def mundkurve(audio, fps, sek):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    n = int(math.ceil(sek * fps)); win = 8000 // fps
    rms = np.array([np.sqrt(np.mean(x[i * win:(i + 1) * win] ** 2)) if x[i * win:(i + 1) * win].size else 0 for i in range(n)])
    p = max(np.percentile(rms, 92), 1e-4)
    e = np.clip(rms / p, 0, 1) ** 0.8; e[rms < 0.004] = 0
    out, m = [], 0.0
    for v in e: m = max(v, m * 0.55); out.append(m)
    return np.array(out)

# ---------- Kapitel und Texte ----------
def kapitel_lesen(chap_json, dauer):
    d = json.load(open(chap_json, encoding="utf-8"))["chapters"]; kap = []
    for i, c in enumerate(d):
        t = re.sub(r"^\d+\.\s*", "", c["title"]); m = re.match(r"^(Mitternacht|Neu)\s*:\s*(.*)$", t)
        tag, thema = ({"Mitternacht": "MITTERNACHT", "Neu": "NEU SEIT MITTERNACHT"}[m.group(1)], m.group(2)) if m else ("THEMA", t)
        kap.append(dict(start=float(c["startTime"]), ende=float(d[i + 1]["startTime"]) if i + 1 < len(d) else dauer, tag=tag, thema=thema, roh=c["title"]))
    return kap

def umbruch(text, font, breite, d):
    zeilen, cur = [], ""
    for w_ in text.split():
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=font) <= breite: cur = t
        else: zeilen.append(cur); cur = w_
    if cur: zeilen.append(cur)
    return zeilen

class Bildfolge:
    """Plan: Welches Symbolbild (oder welche Karte) ist wann in der Bildfläche?"""
    def __init__(self, kap, folge_id, cache, bilder_json):
        self.slots, self.credits = [], []
        override = json.load(open(bilder_json, encoding="utf-8")) if bilder_json and os.path.exists(bilder_json) else {}
        datum = re.match(r"(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})", folge_id)
        for i, k in enumerate(kap):
            begriffe = override.get(str(i + 1)) or override.get(k["roh"]) or ([] if i == 0 else bilder.begriffe_fuer(k["thema"]))
            funde = []
            for b in begriffe:
                for f in bilder.suche(b, cache)[:1]:
                    if f["datei"] not in [x["datei"] for x in funde]: funde.append(f)
            if i == 0 or not funde:
                self.slots.append(dict(von=k["start"], bis=k["ende"], art="karte", kap=i, titel=k["thema"]))
            else:
                teil = (k["ende"] - k["start"]) / len(funde)
                for j, f in enumerate(funde):
                    self.slots.append(dict(von=k["start"] + j * teil, bis=k["start"] + (j + 1) * teil, art="bild", kap=i, f=f, j=j, img=Image.open(f["datei"]).convert("RGB")))
                    if f not in self.credits: self.credits.append(f)
    def slot_bei(self, t):
        for i, s in enumerate(self.slots):
            if s["von"] <= t < s["bis"]: return i
        return len(self.slots) - 1

def fit_crop(img, zoom, richtung, w=PX1 - PX0, h=PY1 - PY0):
    iw, ih = img.size; sc = max(w / iw, h / ih) * zoom
    cw, ch = w / sc, h / sc; mx, my = iw - cw, ih - ch
    x0 = mx * (0.5 + 0.5 * richtung * 0.6); y0 = my * 0.5
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.BILINEAR)

class Studio:
    def __init__(self, kap, plan, folge_id, dauer, fps, audio, ticker_titel):
        self.kap, self.plan, self.fps = kap, plan, fps
        self.bg = hintergrund(); self.fh = F("DejaVuSans-Bold.ttf", 40); self.ft = F("DejaVuSans-Bold.ttf", 24); self.fb = F("DejaVuSans.ttf", 24)
        self.fm = F("DejaVuSans.ttf", 30); self.fs = F("DejaVuSans.ttf", 20); self.fc = F("DejaVuSans.ttf", 17); self.fbig = F("DejaVuSans-Bold.ttf", 58)
        self.sprites = {(m, z): sprecher(m, z) for m in range(7) for z in (0, 1)}
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})", folge_id)
        y, mo, da, hh, mi = (int(v) for v in m.groups())
        import datetime
        self.datum = datetime.date(y, mo, da); self.uhr = f"{da:02d}.{mo:02d}.{y} · {hh}:{mi:02d} Uhr"
        self.tag_lang = f"{WOCHENTAGE[self.datum.weekday()]}, {da}. {MONATE[mo - 1]}"
        self.mund = mundkurve(audio, fps, dauer)
        ticker = "   +++ " + " +++ ".join(t["thema"] for t in kap[1:]) + " +++   "
        tmp = ImageDraw.Draw(Image.new("RGB", (4, 4))); self.tw = int(tmp.textlength(ticker, font=self.ft))
        self.tk = Image.new("RGB", (self.tw, 56), C["accent"]); ImageDraw.Draw(self.tk).text((0, 28), ticker, font=self.ft, fill=(255, 255, 255), anchor="lm")
        self.dauer = dauer

    def panel(self, t):
        pi = self.plan.slot_bei(t); s = self.plan.slots[pi]
        def zeige(s, tt):
            if s["art"] == "karte":
                im = Image.new("RGB", (PX1 - PX0, PY1 - PY0), C["navy"]); d = ImageDraw.Draw(im)
                d.rectangle([0, 0, PX1 - PX0, 8], fill=C["accent"])
                if s["kap"] == 0:
                    d.text(((PX1 - PX0) // 2, 130), "Nachrichten vom", font=self.fm, fill=(200, 210, 235), anchor="mm")
                    zl = umbruch(self.tag_lang, self.fbig, 600, d)
                    for i, ln in enumerate(zl): d.text(((PX1 - PX0) // 2, 195 + i * 70), ln, font=self.fbig, fill=(255, 255, 255), anchor="mm")
                    d.text(((PX1 - PX0) // 2, 195 + len(zl) * 70 + 30), "Marcs Nachrichten", font=self.ft, fill=(255, 120, 130), anchor="mm")
                else:
                    for i, ln in enumerate(umbruch(s["titel"], self.fbig, 590, d)[:3]): d.text(((PX1 - PX0) // 2, 130 + i * 68), ln, font=self.fbig, fill=(255, 255, 255), anchor="mm")
                return im
            p = (tt - s["von"]) / max(1.0, s["bis"] - s["von"]); p = max(0, min(1, p))
            im = fit_crop(s["img"], 1.0 + 0.08 * p, 1 if s["j"] % 2 == 0 else -1)
            d = ImageDraw.Draw(im, "RGBA"); f = s["f"]
            d.rectangle([0, im.size[1] - 56, im.size[0], im.size[1]], fill=(0, 0, 0, 170))
            d.text((10, im.size[1] - 40), "Symbolbild, nicht vom Ereignis · " + f["lizenz"], font=self.fc, fill=(255, 255, 255), anchor="lm")
            d.text((10, im.size[1] - 16), ("Foto/Grafik: " + f["autor"] + " · Wikimedia Commons")[:70], font=self.fc, fill=(220, 225, 235), anchor="lm")
            return im
        cur = zeige(s, t)
        if pi > 0 and t - s["von"] < 0.6:
            prev = zeige(self.plan.slots[pi - 1], t); cur = Image.blend(prev, cur, ease((t - s["von"]) / 0.6))
        return cur

    def frame(self, n):
        t = n / self.fps; d0 = self.bg.copy(); d = ImageDraw.Draw(d0)
        d.rectangle([0, 480, 640, 560], fill=C["desk"]); d.rectangle([0, 474, 640, 488], fill=C["desk_top"])
        lv = min(6, int(self.mund[min(n, len(self.mund) - 1)] * 6.99))
        zu = 1 if ((t % 3.7) < 0.14 or ((t + 1.3) % 5.3) < 0.12) else 0
        sp = self.sprites[(lv, zu)]; bx, by = int(2 * math.sin(t * 0.9)), int(2.5 * math.sin(t * 1.7))
        d0.paste(sp, (110 + bx, 80 + by), sp); d.rectangle([0, 500, 640, 560], fill=C["desk"])
        d.rectangle([30, 22, 390, 66], fill=C["accent"]); d.text((210, 44), "MARCS NACHRICHTEN", font=self.ft, fill=(255, 255, 255), anchor="mm")
        d.text((W - 30, 44), self.uhr, font=self.fb, fill=C["text"], anchor="rm")
        d.rounded_rectangle([40, 440, 290, 470], radius=8, fill=C["lt_bg"]); d.text((165, 455), "KI-Sprecher (gezeichnet)", font=self.fs, fill=C["lt_fg"], anchor="mm")
        d.rectangle([PX0, PY0 - 36, PX1, PY0], fill=C["accent"]); d.text((PX0 + 16, PY0 - 18), "SYMBOLBILD · FREI LIZENZIERT" if self.plan.slots[self.plan.slot_bei(t)]["art"] == "bild" else "ÜBERSICHT", font=self.fs, fill=(255, 255, 255), anchor="lm")
        d0.paste(self.panel(t), (PX0, PY0))
        # Bauchbinde
        ci = max(i for i, k in enumerate(self.kap) if k["start"] <= t) if t >= 0 else 0; k = self.kap[ci]
        x = int(-900 + 940 * ease((t - k["start"]) / 0.6))
        d.rectangle([x, 520, x + 880, 640], fill=C["lt_bg"]); d.rectangle([x, 520, x + 880, 556], fill=C["accent"])
        d.text((x + 20, 538), k["tag"] if ci else "HEUTE", font=self.ft, fill=(255, 255, 255), anchor="lm")
        txt = k["thema"] if ci else f"{self.tag_lang}, {self.uhr.split('· ')[1]}"
        for i, ln in enumerate(umbruch(txt, self.fm, 840, d)[:2]): d.text((x + 20, 582 + i * 34), ln, font=self.fm, fill=C["lt_fg"], anchor="lm")
        # Laufband
        d.rectangle([0, 650, W, H], fill=C["accent"]); d.rectangle([0, 650, 215, H], fill=C["navy"]); d.text((107, 685), "THEMEN", font=self.ft, fill=(255, 255, 255), anchor="mm")
        off = int((t * 130) % self.tw); strip = Image.new("RGB", (W - 215, 56))
        for q in range(int((W - 215) / self.tw) + 3): strip.paste(self.tk, (q * self.tw - off, 0))
        d0.paste(strip, (215, 653))
        return d0

def abspann(credits, folge_id, sek_pro_seite=6, pro_seite=7):
    seiten = []
    zeilen = [(f["titel"], f["autor"], f["lizenz"], f["seite"]) for f in credits]
    for i in range(0, max(1, len(zeilen)), pro_seite): seiten.append(zeilen[i:i + pro_seite])
    ft, fs, fb = F("DejaVuSans-Bold.ttf", 34), F("DejaVuSans.ttf", 19), F("DejaVuSans.ttf", 22)
    out = []
    for pi, z in enumerate(seiten):
        im = hintergrund(); d = ImageDraw.Draw(im)
        d.rectangle([0, 60, W, 640], fill=C["lt_bg"]); d.rectangle([0, 60, W, 72], fill=C["accent"])
        d.text((W // 2, 110), f"Bildquellen und Kennzeichnung ({pi + 1}/{len(seiten)})", font=ft, fill=C["lt_fg"], anchor="mm")
        y = 160
        for (t, a, l, u) in z:
            d.text((50, y), t[:70], font=fb, fill=C["lt_fg"], anchor="lm"); d.text((50, y + 26), f"{a[:40]} · {l} · {u.replace('https://', '')[:60]}", font=fs, fill=(80, 90, 110), anchor="lm"); y += 62
        d.text((W // 2, 595), "Symbolbilder: frei lizenziert, nicht vom Ereignis. Sprecher: KI-gezeichnet, Stimme: Computerstimme.", font=fs, fill=C["lt_fg"], anchor="mm")
        out.append(im)
    return out, sek_pro_seite

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("folge"); ap.add_argument("--repo", required=True); ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--bilder"); ap.add_argument("--cache", default="bild-cache"); ap.add_argument("--fps", type=int, default=20); ap.add_argument("--max", type=float, default=0)
    a = ap.parse_args()
    audio = os.path.join(a.repo, "folgen", a.folge + ".m4a"); chap = os.path.join(a.repo, "folgen", a.folge + ".chapters.json")
    dauer = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio], capture_output=True, text=True).stdout)
    if a.max: dauer = min(dauer, a.max)
    kap = [k for k in kapitel_lesen(chap, dauer) if k["start"] < dauer]
    plan = Bildfolge(kap, a.folge, a.cache, a.bilder)
    print("Kapitel:", len(kap), "· Bilder:", len(plan.credits), "· Dauer:", round(dauer), "s", flush=True)
    st = Studio(kap, plan, a.folge, dauer, a.fps, audio, None)
    seiten, sps = abspann(plan.credits, a.folge)
    n_audio = int(math.ceil(dauer * a.fps)); n_end = int(len(seiten) * sps * a.fps)
    meta = ";FFMETADATA1\n" + "".join(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(k['start']*1000)}\nEND={int(k['ende']*1000)}\ntitle={k['roh']}\n" for k in kap)
    mp = a.out + ".meta"; open(mp, "w", encoding="utf-8").write(meta)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-i", audio, "-i", mp,
           "-map", "0:v", "-map", "1:a", "-map_metadata", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27", "-preset", "medium", "-c:a", "aac", "-b:a", "64k",
           "-af", f"apad=pad_dur={len(seiten) * sps}", "-t", str(dauer + len(seiten) * sps), "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(n_audio):
        p.stdin.write(st.frame(n).tobytes())
        if n % (a.fps * 30) == 0: print(f"  {n / a.fps:6.0f} s / {dauer:.0f} s", flush=True)
    for im in seiten:
        b = im.tobytes()
        for _ in range(sps * a.fps): p.stdin.write(b)
    p.stdin.close(); p.wait(); os.remove(mp)
    with open(os.path.splitext(a.out)[0] + ".quellen.txt", "w", encoding="utf-8") as f:
        f.write("Bildquellen (Wikimedia Commons, frei lizenziert; Symbolbilder, nicht vom Ereignis)\n\n")
        for c in plan.credits: f.write(f"- {c['titel']} | {c['autor']} | {c['lizenz']} | {c['seite']}\n")
    print("fertig:", a.out, round(os.path.getsize(a.out) / 1e6, 1), "MB", flush=True)

if __name__ == "__main__": main()
