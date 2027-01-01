#!/usr/bin/env python3
"""Baut aus einer Podcast-Folge ein Nachrichtenvideo (Look A, Klassisches Studio).

Ton und Kapitel kommen aus der Folge. Der Inhalt (Meldungen mit Quellen, Zitate, Zahlen, Grafiken, Eilmeldungen)
steht in einer Datei inhalt.json (Format: siehe LIESMICH.md). Wann eine Meldung im Ton beginnt, wird mit einer
Spracherkennung (faster-whisper) bestimmt, damit Bild, Zitat und Grafik genau zur gesprochenen Stelle erscheinen.
Wo es zu einer Meldung kein passendes Bild und keine Grafik gibt, bleibt die Bildfläche leer.

Aufruf: python3 video.py FOLGEN_ID --repo PODCAST_REPO --inhalt inhalt.json --out video.mp4 [--woerter woerter.json] [--cache ordner] [--fps 20] [--max 60]
"""
import argparse, datetime, shutil, json, math, os, re, subprocess, sys
from difflib import SequenceMatcher
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bilder

W, H = 1280, 720
PX0, PY0, PX1, PY1 = 600, 136, 1240, 500; PW, PH = PX1 - PX0, PY1 - PY0
FONTDIRS = ["/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", "/usr/share/fonts/TTF/"]
_fc = {}
def F(name, size):
    if (name, size) not in _fc:
        for d in FONTDIRS:
            if os.path.exists(d + name): _fc[(name, size)] = ImageFont.truetype(d + name, size); break
        else: _fc[(name, size)] = ImageFont.load_default()
    return _fc[(name, size)]
B, R, S_, SB = "DejaVuSans-Bold.ttf", "DejaVuSans.ttf", "DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf"
C = dict(bg=((10, 25, 60), (30, 70, 130)), floor=(14, 28, 66), desk=(28, 44, 92), desk_top=(205, 214, 232), navy=(10, 25, 60), accent=(220, 30, 40),
         white=(255, 255, 255), lt_bg=(255, 255, 255), lt_fg=(10, 25, 60), grey=(90, 100, 120),
         suit=(18, 22, 38), suit2=(30, 36, 58), shirt=(245, 245, 250), tie=(220, 30, 40), hair=(60, 40, 30), hair2=(88, 62, 46), skin=(236, 196, 168), skin2=(226, 176, 148))
PARTEI = {"pp": (40, 110, 210), "psoe": (225, 55, 55), "vox": (110, 180, 60), "grau": (150, 160, 175)}
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]

def lerp(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))

def umbruch(text, font, breite, d, max_zeilen=None):
    zeilen, cur = [], ""
    for w_ in text.split():
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=font) <= breite: cur = t
        else: zeilen.append(cur); cur = w_
    if cur: zeilen.append(cur)
    if max_zeilen and len(zeilen) > max_zeilen:
        zeilen = zeilen[:max_zeilen]; z = zeilen[-1]
        while d.textlength(z + "…", font=font) > breite and len(z) > 1: z = z[:-1]
        zeilen[-1] = z.rstrip() + "…"
    return zeilen

def hintergrund():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=lerp(C["bg"][0], C["bg"][1], y / H))
    d.rectangle([0, 560, W, H], fill=C["floor"])
    for i in range(0, W, 80): d.line([(i, 0), (i - 200, 560)], fill=lerp(C["bg"][0], C["bg"][1], .5), width=2)
    return im

# ---------- Sprecher ----------
def sprecher(mund, augen_zu):
    S = 3; w, h = 420, 560
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = lambda *v: [x * S for x in v]
    d.rounded_rectangle(s(20, 330, 400, 660), radius=100 * S, fill=C["suit"])
    d.polygon(s(150, 335, 210, 440, 270, 335, 250, 330, 210, 372, 170, 330), fill=C["shirt"])
    d.polygon(s(150, 335, 130, 470, 205, 400), fill=C["suit2"]); d.polygon(s(270, 335, 290, 470, 215, 400), fill=C["suit2"])
    d.polygon(s(198, 372, 222, 372, 230, 470, 210, 495, 190, 470), fill=C["tie"]); d.polygon(s(195, 358, 225, 358, 218, 380, 202, 380), fill=C["tie"])
    d.rectangle(s(178, 285, 242, 345), fill=C["skin2"])
    for ex in (112, 308): d.ellipse(s(ex - 14, 190, ex + 14, 238), fill=C["skin"])
    d.ellipse(s(120, 105, 300, 322), fill=C["skin"]); d.pieslice(s(112, 86, 308, 262), 180, 360, fill=C["hair"])
    d.polygon(s(112, 175, 132, 140, 160, 120, 200, 112, 150, 135, 128, 190), fill=C["hair2"])
    d.rectangle(s(112, 170, 128, 212), fill=C["hair"]); d.rectangle(s(292, 170, 308, 212), fill=C["hair"])
    d.ellipse(s(132, 235, 162, 255), fill=(240, 170, 150)); d.ellipse(s(258, 235, 288, 255), fill=(240, 170, 150))
    for ex in (170, 250):
        if augen_zu: d.arc(s(ex - 14, 204, ex + 14, 226), 200, 340, fill=(40, 30, 30), width=3 * S)
        else:
            d.ellipse(s(ex - 12, 203, ex + 12, 226), fill=(255, 255, 255)); d.ellipse(s(ex - 6, 206, ex + 6, 222), fill=(50, 70, 90)); d.ellipse(s(ex - 2, 210, ex + 2, 214), fill=(10, 10, 14))
    d.line(s(150, 188, 188, 184), fill=C["hair"], width=5 * S); d.line(s(232, 184, 270, 188), fill=C["hair"], width=5 * S)
    d.line(s(210, 228, 204, 252), fill=C["skin2"], width=3 * S); d.line(s(204, 252, 214, 253), fill=C["skin2"], width=3 * S)
    oh = [1, 5, 10, 16, 22, 27, 32][mund]; ow = 32 - mund * 1.6; cy = 276
    if mund == 0: d.arc(s(190, cy - 6, 230, cy + 8), 20, 160, fill=(150, 70, 70), width=3 * S)
    else:
        d.ellipse(s(210 - ow, cy - oh / 3, 210 + ow, cy + oh), fill=(110, 35, 45))
        if mund >= 2: d.rectangle(s(210 - ow * .7, cy - oh / 3 + 1, 210 + ow * .7, cy - oh / 3 + 6), fill=(250, 250, 250))
        if mund >= 4: d.ellipse(s(210 - ow * .5, cy + oh * .45, 210 + ow * .5, cy + oh - 2), fill=(190, 80, 90))
    return im.resize((w, h), Image.LANCZOS)

# An den Kapitelgrenzen hat die Tondatei winzige Zeitlücken (je etwa 0,06 s, bei 36 Kapiteln zusammen 2,2 s).
# Ohne diesen Filter lässt ffmpeg sie beim Umwandeln weg, und Mund und Ton laufen auseinander. Er füllt sie mit Stille.
LUECKEN = "aresample=async=1:min_hard_comp=0.01:first_pts=0"

def mundkurve(audio, fps, sek):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-af", LUECKEN, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    n = int(math.ceil(sek * fps))
    # Fenstergrenzen aus der echten Zeit berechnen (i / fps Sekunden = i * 8000 / fps Samples).
    # Früher stand hier eine feste, ganzzahlig abgerundete Fensterlänge (8000 // fps). Bei 15 Bildern pro Sekunde
    # ist das 533 statt 533,33 Samples: Der Mund lief dadurch pro Sekunde ein Stück hinter dem Ton her
    # (nach 20 Minuten etwa 0,75 s, nach 33 Minuten etwa 1,2 s). Gemeldet von Marc am 01.01.2027 (Abendausgabe 31.12.).
    g = [int(round(i * 8000 / fps)) for i in range(n + 1)]
    rms = np.array([np.sqrt(np.mean(x[g[i]:g[i + 1]] ** 2)) if x[g[i]:g[i + 1]].size else 0 for i in range(n)])
    p = max(np.percentile(rms, 92), 1e-4); e = np.clip(rms / p, 0, 1) ** 0.8; e[rms < 0.004] = 0
    out, m = [], 0.0
    for v in e: m = max(v, m * 0.55); out.append(m)
    return np.array(out)

# ---------- Zeitpunkte: Spracherkennung und Anker ----------
def woerter_holen(audio, pfad):
    if pfad and os.path.exists(pfad): return json.load(open(pfad, encoding="utf-8"))
    try:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "transkript.py"), audio, pfad or "woerter.json", "small"], check=True, capture_output=True)
        return json.load(open(pfad or "woerter.json", encoding="utf-8"))
    except Exception as e:
        print("Hinweis: keine Spracherkennung, Zeitpunkte werden nach Textlänge geschätzt:", type(e).__name__, flush=True); return None

def norm(w): return re.sub(r"[^0-9a-zäöüß]", "", w.lower())
def anker_suche(anker, ws, ab, bis):
    toks = [norm(t) for t in anker.split() if norm(t)]; best = (0.0, None)
    for i in range(max(ab, 0), min(bis, len(ws)) - len(toks) + 1):
        sc = sum(SequenceMatcher(None, t, ws[i + j][0]).ratio() for j, t in enumerate(toks)) / len(toks)
        if sc > best[0]: best = (sc, i)
    return best

def zeitplan(kap_json, inhalt, woerter, dauer):
    """Meldungen mit Start- und Endzeit. Jede Meldung beginnt im Ton bei ihrem Anker; ohne Treffer: nach Textlänge geschätzt."""
    segs = []; chap = inhalt["kapitel"]
    for ki, k in enumerate(kap_json):
        meld = chap.get(str(ki + 1)) or [{"titel": k["thema"], "inhalt": ""}]
        ws = [(norm(x["w"]), x["s"]) for x in (woerter or []) if k["start"] - 0.3 <= x["s"] < k["ende"] + 0.3 and norm(x["w"])]
        starts, pos = [], 0
        for mi, m in enumerate(meld):
            if mi == 0: starts.append(k["start"]); continue
            sc, i = anker_suche(m.get("anker", ""), ws, pos, len(ws)) if (m.get("anker") and ws) else (0, None)
            if i is not None and sc >= 0.68: starts.append(max(ws[i][1] - 0.15, max(x for x in starts if x is not None) + 1.5)); pos = i + 1
            else: starts.append(None)
        # Lücken (kein Treffer): nach Textlänge zwischen den Nachbarn verteilen
        for mi in range(1, len(meld)):
            if starts[mi] is None:
                a = max(j for j in range(mi) if starts[j] is not None); b = next((j for j in range(mi + 1, len(meld)) if starts[j] is not None), None)
                ende = starts[b] if b is not None else k["ende"]; idx = list(range(a, b if b is not None else len(meld)))
                gew = [max(20, len(meld[j].get("inhalt", "")) + len(meld[j].get("titel", ""))) for j in idx]
                acc = starts[a]; tot = sum(gew)
                for j, g in zip(idx, gew):
                    if j != a: starts[j] = acc
                    acc += (ende - starts[a]) * g / tot
        for mi, m in enumerate(meld):
            segs.append(dict(m, kap=ki, von=starts[mi], bis=(starts[mi + 1] if mi + 1 < len(meld) else k["ende"]), tag=k["tag"], thema=k["thema"]))
    return segs

def kapitel_lesen(chap_json, dauer, rubriken=None):
    # rubriken (optional, aus inhalt.json): Vorsilbe des Kapiteltitels -> Beschriftung, z. B. {"Neu": "NEU SEIT 10:48 UHR"}
    rub = {"Mitternacht": "AUSGABE VON MITTERNACHT", "Neu": "NEU SEIT MITTERNACHT"}; rub.update(rubriken or {})
    d = json.load(open(chap_json, encoding="utf-8"))["chapters"]; kap = []
    for i, c in enumerate(d):
        t = re.sub(r"^\d+\.\s*", "", c["title"]); m = re.match(r"^(" + "|".join(map(re.escape, rub)) + r")\s*:\s*(.*)$", t)
        tag, thema = (rub[m.group(1)], m.group(2)) if m else ("HEUTE", t)
        kap.append(dict(start=float(c["startTime"]), ende=float(d[i + 1]["startTime"]) if i + 1 < len(d) else dauer, tag=tag, thema=thema, roh=c["title"]))
    return kap

# ---------- Bildfläche: Karten, Zahlen, Zitate, Grafiken ----------
def quelle_zeile(d, text, y, fnt, farbe):
    if text: d.text((22, y), "Quelle: " + text, font=fnt, fill=farbe, anchor="lm")

def legende(d, v, unten=None):
    """Kleine Legende unten (ausgeschriebene Abkürzungen, Erklärungen), höchstens 3 Zeilen."""
    t = v.get("legende")
    if not t: return 0
    zl = umbruch(t, F(R, 14), PW - 36, d, 3); y0 = (unten or PH - 30) - 16 * len(zl)
    for i, ln in enumerate(zl): d.text((18, y0 + 8 + i * 16), ln, font=F(R, 14), fill=(120, 130, 150), anchor="lm")
    return 16 * len(zl)

def v_leer(p):
    im = Image.new("RGB", (PW, PH), (14, 30, 70)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, PW, 6], fill=(30, 50, 100))
    d.text((PW // 2, PH // 2 - 14), "MARCS", font=F(B, 40), fill=(32, 52, 100), anchor="mm"); d.text((PW // 2, PH // 2 + 30), "NACHRICHTEN", font=F(B, 40), fill=(32, 52, 100), anchor="mm")
    return im

def v_zahl(v, p):
    im = Image.new("RGB", (PW, PH), C["navy"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    z = v["zahl"]; fs = 120 if v.get("legende") else 150
    while d.textlength(z, font=F(B, fs)) > PW - 60 and fs > 40: fs -= 6
    k = ease(p / 0.5); lg = bool(v.get("legende")); yy = int(PH * (0.26 if lg else 0.36) + (1 - k) * 30)
    d.text((PW // 2, yy), z, font=F(B, fs), fill=lerp(C["navy"], (255, 255, 255), k), anchor="mm")
    cf = F(R, 25 if lg else 28)
    for i, ln in enumerate(umbruch(v["text"], cf, PW - 70, d, 3)): d.text((PW // 2, int(PH * (0.49 if lg else 0.62)) + i * (31 if lg else 36)), ln, font=cf, fill=(215, 224, 242), anchor="mm")
    if lg:
        zl = umbruch(v["legende"], F(R, 14), PW - 36, d, 3)
        for i, ln in enumerate(zl): d.text((18, PH - 74 + i * 16), ln, font=F(R, 14), fill=(170, 182, 210), anchor="lm")
    quelle_zeile(d, v.get("quelle"), PH - 22, F(R, 18), (150, 165, 195)); return im

def v_zahlen(v, p):
    im = Image.new("RGB", (PW, PH), C["navy"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    for i, ln in enumerate(umbruch(v.get("titel", ""), F(B, 26), PW - 50, d, 2)): d.text((PW // 2, 44 + i * 32), ln, font=F(B, 26), fill=(255, 255, 255), anchor="mm")
    n = len(v["zahlen"]); bw = (PW - 40) / n
    for i, (z, lab) in enumerate(v["zahlen"]):
        k = ease((p - 0.15 * i) / 0.5); cx = int(20 + bw * (i + 0.5)); fs = 76
        while d.textlength(z, font=F(B, fs)) > bw - 16 and fs > 30: fs -= 4
        d.text((cx, 190 + int((1 - k) * 25)), z, font=F(B, fs), fill=lerp(C["navy"], (255, 255, 255), k), anchor="mm")
        d.text((cx, 255), lab, font=F(R, 26), fill=lerp(C["navy"], (215, 224, 242), k), anchor="mm")
    quelle_zeile(d, v.get("quelle"), PH - 22, F(R, 18), (150, 165, 195)); return im

def v_zitat(v, p):
    im = Image.new("RGB", (PW, PH), C["lt_bg"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    d.text((24, 6), "“", font=F(SB, 120), fill=C["accent"], anchor="la")
    txt = v["text"]; fs = 34
    while fs > 20:
        zl = umbruch(txt, F(S_, fs), PW - 90, d)
        if 96 + len(zl) * (fs + 8) + 14 + 36 + 30 <= PH - 36 - (40 if v.get("legende") else 0): break
        fs -= 2
    zl = umbruch(txt, F(S_, fs), PW - 90, d, 6)
    for i, ln in enumerate(zl): d.text((44, 96 + i * (fs + 8)), ln, font=F(S_, fs), fill=C["lt_fg"], anchor="la")
    y = 96 + len(zl) * (fs + 8) + 14; k = ease((p - 0.3) / 0.4)
    d.text((44, y), "— " + v["name"], font=F(B, 28), fill=lerp(C["lt_bg"], C["accent"], k), anchor="la")
    for i, ln in enumerate(umbruch(v.get("rolle", ""), F(R, 21), PW - 90, d, 1)): d.text((44, y + 36 + i * 26), ln, font=F(R, 21), fill=lerp(C["lt_bg"], C["grey"], k), anchor="la")
    legende(d, v, PH - 28); quelle_zeile(d, v.get("quelle"), PH - 20, F(R, 17), C["grey"]); return im

def v_balken(v, p):
    im = Image.new("RGB", (PW, PH), C["lt_bg"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    d.text((26, 36), v.get("titel", ""), font=F(B, 26), fill=C["lt_fg"], anchor="lm")
    mx = max(x[1] for x in v["daten"]) * 1.2; n = len(v["daten"]); zh = (PH - 168) / n
    for i, row in enumerate(v["daten"]):
        name, wert, lab = row[0], row[1], row[2]; farbe = PARTEI.get(row[3], C["navy"]) if len(row) > 3 else C["navy"]; zusatz = row[4] if len(row) > 4 else ""
        k = ease((p - 0.2 - 0.25 * i) / 0.9); y0 = 70 + i * zh; bl = 140; bw = int((PW - bl - 130) * wert / mx * k)
        d.text((20, y0 + zh * 0.40), name, font=F(B, 30), fill=C["lt_fg"], anchor="lm")
        if zusatz and k > 0.6: d.text((20, y0 + zh * 0.40 + 28), zusatz, font=F(R, 17), fill=C["grey"], anchor="lm")
        d.rounded_rectangle([bl, y0 + 6, bl + max(bw, 4), y0 + zh - 14], radius=6, fill=farbe)
        if k > 0.7: d.text((bl + bw + 12, y0 + zh * 0.40), lab, font=F(B, 30), fill=C["lt_fg"], anchor="lm")
    legende(d, v, PH - 30); quelle_zeile(d, v.get("quelle"), PH - 20, F(R, 17), C["grey"]); return im

def v_sitze(v, p):
    im = Image.new("RGB", (PW, PH), C["lt_bg"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    d.text((26, 24), v.get("titel", ""), font=F(B, 21), fill=C["lt_fg"], anchor="lm")
    total = v["gesamt"]; rows = 8; cx, cy, Ro, Ri = PW // 2, 236, 188, 80; dr = (Ro - Ri) / (rows - 1)
    rad = [Ri + i * dr for i in range(rows)]; sm = sum(rad); n_row = [int(round(total * r / sm)) for r in rad]; n_row[-1] += total - sum(n_row)
    pts = []
    for i, (r, n) in enumerate(zip(rad, n_row)):
        for k in range(n): pts.append((math.pi - math.pi * (k + 0.5) / n, r, i))
    pts.sort(key=lambda a: (-a[0], a[1]))
    farben = []; 
    for name, anz, f in v["partei"]: farben += [PARTEI.get(f, (120, 120, 120))] * anz
    farben = (farben + [(200, 200, 200)] * total)[:total]
    zeig = int(total * ease(p / 1.4)); dot = dr * 0.36
    for i, (a, r, _) in enumerate(pts):
        x, y = cx + r * math.cos(a), cy - r * math.sin(a)
        d.ellipse([x - dot, y - dot, x + dot, y + dot], fill=farben[i] if i < zeig else (225, 228, 235))
    koal = sum(a for n, a, f in v["partei"] if n in v.get("koalition", [])); 
    if v.get("koalition") and p > 1.0:
        d.text((cx, cy - 40), str(koal), font=F(B, 50), fill=C["lt_fg"], anchor="mm")
        d.text((cx, cy - 8), " + ".join(v["koalition"]), font=F(B, 18), fill=C["grey"], anchor="mm")
        d.text((cx, cy + 12), f"Mehrheit: {v['mehrheit']}", font=F(R, 16), fill=C["grey"], anchor="mm")
    x = 18
    for name, anz, f in v["partei"]:
        d.rectangle([x, PH - 100, x + 18, PH - 82], fill=PARTEI.get(f, (120, 120, 120))); t = f"{name} {anz}"
        d.text((x + 26, PH - 91), t, font=F(B, 21), fill=C["lt_fg"], anchor="lm"); x += 26 + int(d.textlength(t, font=F(B, 21))) + 22
    legende(d, v, PH - 38)
    d.text((18, PH - 18), ("Quelle: " + v.get("quelle", ""))[:110], font=F(R, 14), fill=C["grey"], anchor="lm")
    return im

def liste_zeiten(punkte, von, bis, woerter):
    """Startzeit je Listenpunkt als Anteil (0..1) der Abschnittsdauer, passend zum gesprochenen Text.
    Ein Punkt kann Text oder {"text": …, "anker": "Wörter im Ton"} sein. Ohne Treffer wird nach Textlänge zwischen den Nachbarn verteilt."""
    n = len(punkte); dauer = max(1e-6, bis - von)
    texte = [(pt["text"] if isinstance(pt, dict) else pt) for pt in punkte]
    ws = [(norm(x["w"]), x["s"]) for x in (woerter or []) if von - 0.3 <= x["s"] < bis + 0.3 and norm(x["w"])]
    st = [None] * n; st[0] = von; pos = 0
    for i in range(1, n):
        anker = (punkte[i].get("anker") if isinstance(punkte[i], dict) else None) or " ".join(texte[i].split()[:4])
        sc, j = anker_suche(anker, ws, pos, len(ws)) if ws else (0, None)
        if j is not None and sc >= 0.62: st[i] = max(ws[j][1] - 0.4, max(x for x in st if x is not None) + 0.5); pos = j + 1
    for i in range(1, n):
        if st[i] is None:
            a = max(j for j in range(i) if st[j] is not None); b = next((j for j in range(i + 1, n) if st[j] is not None), None)
            ende = st[b] if b is not None else bis; idx = list(range(a, b if b is not None else n))
            gew = [max(20, len(texte[j])) for j in idx]; acc = st[a]; tot = sum(gew)
            for j, g in zip(idx, gew):
                if j != a: st[j] = acc
                acc += (ende - st[a]) * g / tot
    return [min(1.0, max(0.0, (t - von) / dauer)) for t in st]

def v_liste(v, p):
    # Passt die Liste nicht auf die Fläche, wird sie auf Seiten verteilt (Schrift bleibt groß). Das Umblättern folgt dem Sprecher:
    # v["_starts"] = Startanteile der Punkte (aus liste_zeiten); ohne sie gleichmäßig über die Dauer.
    dm = ImageDraw.Draw(Image.new("RGB", (PW, PH)))
    fs = 28; gap = 24
    fnt = F(R, fs); zh = fs + 6
    seiten, akt, y = [], [], 104
    for idx, pt in enumerate(v["punkte"]):
        pt = pt["text"] if isinstance(pt, dict) else pt
        zl = umbruch(pt, fnt, PW - 100, dm, 2); h = zh * len(zl) + gap
        if akt and y + h - gap > PH - 40: seiten.append(akt); akt, y = [], 104
        akt.append((idx, zl)); y += h
    if akt: seiten.append(akt)
    n = max(1, len(seiten)); starts = v.get("_starts")
    if starts and len(starts) == len(v["punkte"]): si = max([k for k, sd in enumerate(seiten) if starts[sd[0][0]] <= p] or [0])
    else: si = min(n - 1, int(p * n))
    im = Image.new("RGB", (PW, PH), C["navy"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    titel = v.get("titel", "") + (f"  ({si + 1}/{n})" if n > 1 else "")
    d.text((28, 48), titel, font=F(B, 34), fill=(255, 255, 255), anchor="lm"); y = 104
    dur = v.get("_dur") or 1.0
    for idx, zl in (seiten[si] if seiten else []):
        if starts and len(starts) == len(v["punkte"]): k = ease((p - starts[idx]) * dur / 0.5)
        else: k = ease((p * n - si - 0.1 * (idx - seiten[si][0][0])) / 0.3) if n > 1 else ease((p - 0.15 * (idx - seiten[si][0][0])) / 0.3)
        if k > 0:
            d.ellipse([30, y + 8, 48, y + 26], fill=lerp(C["navy"], C["accent"], k))
            for j, ln in enumerate(zl): d.text((64, y + 17 + j * zh), ln, font=fnt, fill=lerp(C["navy"], (255, 255, 255), k), anchor="lm")
        y += zh * len(zl) + gap
    quelle_zeile(d, v.get("quelle"), PH - 22, F(R, 18), (150, 165, 195)); return im

def sammel_seiten(items, d):
    """Verteilt Meldungen (Titel, Aussage) auf Blätter: so viele pro Blatt wie passen. Gibt Liste von Blättern mit je (Index, Titelzeile, Aussagezeilen)."""
    ft, fi = F(B, 21), F(R, 19); seiten, akt, y = [], [], 18
    for i, (titel, text) in enumerate(items):
        tz = umbruch(titel, ft, PW - 56, d, 1) or [""]; zl = umbruch(text, fi, PW - 56, d, 2); h = 28 + 23 * len(zl) + 10
        if akt and y + h > PH - 10: seiten.append(akt); akt, y = [], 18
        akt.append((i, tz[0], zl)); y += h
    if akt: seiten.append(akt)
    return seiten

def v_sammel(items, aktiv, p):
    """Sammelblatt für Meldungen ohne eigene Grafik: Titel und Aussage stehen lesbar, die gerade gesprochene ist hervorgehoben.
    Alle Meldungen eines Kapitels stehen gebündelt auf einem Blatt; nur wenn es nicht passt, wird umgeblättert."""
    im = Image.new("RGB", (PW, PH), C["navy"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    seiten = sammel_seiten(items, d); si = next((k for k, sd in enumerate(seiten) if any(i == aktiv for i, _, _ in sd)), 0)
    n = len(seiten)
    if n > 1: d.text((PW - 20, PH - 14), f"Seite {si + 1}/{n}", font=F(R, 16), fill=(150, 165, 195), anchor="rm")
    y = 18
    for i, tz, zl in seiten[si]:
        h = 28 + 23 * len(zl) + 10; an = (i == aktiv)
        if an: d.rectangle([14, y + 2, PW - 14, y + h - 6], fill=(24, 46, 96)); d.rectangle([14, y + 2, 20, y + h - 6], fill=C["accent"])
        d.text((34, y + 14), tz, font=F(B, 21), fill=(255, 255, 255) if an else (200, 210, 230), anchor="lm")
        for j, ln in enumerate(zl): d.text((34, y + 38 + j * 23), ln, font=F(R, 19), fill=(235, 240, 250) if an else (150, 165, 195), anchor="lm")
        y += h
    return im

def v_zeitleiste(v, p):
    """Senkrechte Zeitleiste mit bis zu 6 Ereignissen: [["Datum/Zeit", "Ereignis"], ...]. Die Ereignisse erscheinen nacheinander."""
    im = Image.new("RGB", (PW, PH), C["lt_bg"]); d = ImageDraw.Draw(im); d.rectangle([0, 0, PW, 8], fill=C["accent"])
    d.text((26, 36), v.get("titel", "Zeitleiste"), font=F(B, 26), fill=C["lt_fg"], anchor="lm")
    ev = v["ereignisse"][:6]; n = len(ev); top, bot = 78, PH - (50 if v.get("legende") else 34)
    zh = (bot - top) / max(n, 1); x0 = 190
    d.line([(x0, top + 6), (x0, top + zh * (n - 1) + 6 if n > 1 else top + 6)], fill=(190, 198, 215), width=4)
    for i, (dat, txt) in enumerate(ev):
        k = ease((p - 0.35 * i) / 0.5); y = int(top + zh * i + 6)
        if k <= 0: continue
        col = lerp(C["lt_bg"], C["accent"], k)
        d.ellipse([x0 - 9, y - 9, x0 + 9, y + 9], fill=col)
        d.text((x0 - 24, y), dat, font=F(B, 20), fill=lerp(C["lt_bg"], C["lt_fg"], k), anchor="rm")
        for j, ln in enumerate(umbruch(txt, F(R, 22), PW - x0 - 40, d, 2)): d.text((x0 + 22, y - 10 + j * 26), ln, font=F(R, 22), fill=lerp(C["lt_bg"], (40, 50, 75), k), anchor="lm" if j == 0 else "lm")
    if v.get("legende"): legende(d, v, PH - 22)
    quelle_zeile(d, v.get("quelle"), PH - 12, F(R, 15), C["grey"]); return im

def fit_crop(img, zoom, richtung):
    iw, ih = img.size; sc = max(PW / iw, PH / ih) * zoom; cw, ch = PW / sc, PH / sc; mx, my = iw - cw, ih - ch
    x0 = mx * (0.5 + 0.5 * richtung * 0.6); y0 = my * 0.5
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((PW, PH), Image.BILINEAR)

def v_bild(v, p, f=None, img=None, rich=1):
    if img is None: return v_leer(p)
    im = fit_crop(img, 1.0 + 0.08 * clamp(p / 8.0), rich); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, PH - 56, PW, PH], fill=(0, 0, 0, 170))
    d.text((10, PH - 40), "Symbolbild, nicht vom Ereignis · " + f["lizenz"], font=F(R, 17), fill=(255, 255, 255), anchor="lm")
    d.text((10, PH - 16), ("Foto/Grafik: " + f["autor"] + " · Wikimedia Commons")[:70], font=F(R, 17), fill=(220, 225, 235), anchor="lm"); return im

KOPF = {"zahl": "ZAHL", "zahlen": "ZAHLEN", "zitat": "ZITAT", "balken": "GRAFIK", "sitze": "GRAFIK", "liste": "ÜBERBLICK", "zeitleiste": "ZEITLEISTE", "bild": "SYMBOLBILD · FREI LIZENZIERT", "sammel": "WEITERE MELDUNGEN"}

class Studio:
    def __init__(self, kap, segs, ticker, folge_id, dauer, fps, audio, cache, woerter=None):
        self.kap, self.segs, self.fps, self.dauer = kap, segs, fps, dauer
        self.bg = hintergrund(); self.sprites = {(m, z): sprecher(m, z) for m in range(7) for z in (0, 1)}
        # Folgen-ID mit Uhrzeit (JJJJ-MM-TT-HHMM) oder ohne (z. B. Geopolitik: JJJJ-MM-TT, -willkommen, -sonder): dann nur das Datum zeigen
        y, mo, da, hh, mi = (int(v) if v else None for v in re.match(r"(\d{4})-(\d{2})-(\d{2})(?:-(\d{2})(\d{2}))?", folge_id).groups())
        self.uhr = f"{da:02d}.{mo:02d}.{y}" + (f" · {hh}:{mi:02d} Uhr" if hh is not None else ""); self.mund = mundkurve(audio, fps, dauer)
        tmp = ImageDraw.Draw(Image.new("RGB", (4, 4))); ft = F(B, 23); txt = "   " + "   +++   ".join(ticker) + "   +++   "
        self.tw = int(tmp.textlength(txt, font=ft)); self.tk = Image.new("RGB", (self.tw, 56), C["accent"]); ImageDraw.Draw(self.tk).text((0, 28), txt, font=ft, fill=(255, 255, 255), anchor="lm")
        self.credits = []; self.bilder = {}
        for i, s in enumerate(segs):
            v = s.get("visual")
            if v and v.get("art") == "bild":
                funde = [f for q in v.get("suche", []) for f in bilder.suche(q, cache)[:1]]
                if funde: s["_f"] = funde[0]; s["_img"] = Image.open(funde[0]["datei"]).convert("RGB"); self.credits.append(funde[0]) if funde[0] not in self.credits else None
                else: s["visual"] = None           # kein Bild gefunden: Bildfläche bleibt leer
        for x in segs:   # Listen: Seitenwechsel parallel zum gesprochenen Text
            v = x.get("visual")
            if v and v.get("art") == "liste" and v.get("punkte"):
                v["_starts"] = liste_zeiten(v["punkte"], x["von"], x["bis"], woerter); v["_dur"] = x["bis"] - x["von"]
        # Meldungen ohne eigene Grafik: Aussage zeigen, je Kapitel gebündelt auf einem Sammelblatt (Marc, 02.12.2026)
        run = []
        def schliesse():
            if run and any(x.get("inhalt") for x in run):
                items = [(x["titel"], x.get("inhalt", "")) for x in run]
                for j, x in enumerate(run): x["_sammel"] = (items, j)
            run.clear()
        for x in segs:
            if x.get("visual") is None and (not run or run[-1]["kap"] == x["kap"]): run.append(x)
            else:
                schliesse()
                if x.get("visual") is None: run.append(x)
        schliesse()
        self.cache_v = {}

    def seg_bei(self, t):
        for i, s in enumerate(self.segs):
            if s["von"] <= t < s["bis"]: return i
        return len(self.segs) - 1

    def visual(self, s, t):
        v = s.get("visual"); p = t - s["von"]
        if not v:
            if s.get("_sammel"): return "sammel", v_sammel(s["_sammel"][0], s["_sammel"][1], p)
            return None, v_leer(p)
        art = v["art"]
        if art == "liste": return art, v_liste(v, p / max(1e-6, s["bis"] - s["von"]))  # v_liste erwartet den Anteil 0..1 der Abschnittsdauer (Umblättern)
        if art == "bild": return art, v_bild(v, p, s["_f"], s["_img"], 1 if s["kap"] % 2 == 0 else -1)
        return art, {"zahl": v_zahl, "zahlen": v_zahlen, "zitat": v_zitat, "balken": v_balken, "sitze": v_sitze, "liste": v_liste, "zeitleiste": v_zeitleiste}[art](v, p)

    def frame(self, n):
        t = n / self.fps; im = self.bg.copy(); d = ImageDraw.Draw(im)
        d.rectangle([0, 480, 640, 560], fill=C["desk"]); d.rectangle([0, 474, 640, 488], fill=C["desk_top"])
        lv = min(6, int(self.mund[min(n, len(self.mund) - 1)] * 6.99)); zu = 1 if ((t % 3.7) < 0.14 or ((t + 1.3) % 5.3) < 0.12) else 0
        sp = self.sprites[(lv, zu)]; im.paste(sp, (110 + int(2 * math.sin(t * 0.9)), 80 + int(2.5 * math.sin(t * 1.7))), sp); d.rectangle([0, 500, 640, 560], fill=C["desk"])
        d.rectangle([30, 22, 390, 66], fill=C["accent"]); d.text((210, 44), SENDUNG, font=F(B, 24), fill=C["white"], anchor="mm")
        d.text((W - 30, 44), self.uhr, font=F(R, 24), fill=C["white"], anchor="rm")
        d.rounded_rectangle([40, 440, 290, 470], radius=8, fill=C["lt_bg"]); d.text((165, 455), "KI-Sprecher (gezeichnet)", font=F(R, 20), fill=C["lt_fg"], anchor="mm")
        si = self.seg_bei(t); s = self.segs[si]; art, pan = self.visual(s, t)
        if si > 0 and t - s["von"] < 0.4:
            pa, pp = self.visual(self.segs[si - 1], t); pan = Image.blend(pp, pan, ease((t - s["von"]) / 0.4))
        im.paste(pan, (PX0, PY0))
        if art:
            d.rectangle([PX0, PY0 - 36, PX1, PY0], fill=C["accent"]); d.text((PX0 + 16, PY0 - 18), KOPF[art], font=F(R, 20), fill=C["white"], anchor="lm")
        # Bauchbinde
        k = self.kap[s["kap"]]; x = int(-1300 + 1280 * ease((t - k["start"]) / 0.6)) if t - k["start"] < 0.6 else 20
        x = min(x, 20); d.rectangle([x, 500, x + 1240, 646], fill=C["lt_bg"]); d.rectangle([x, 500, x + 1240, 528], fill=C["accent"])
        d.text((x + 16, 514), s["tag"] + (" · " + s["thema"] if s["kap"] else ""), font=F(B, 21), fill=C["white"], anchor="lm")
        d.text((x + 16, 551), (umbruch(s["titel"], F(B, 31), 1200, d, 1) or [""])[0], font=F(B, 31), fill=C["lt_fg"], anchor="lm")
        for i, ln in enumerate(umbruch(s.get("inhalt", ""), F(R, 22), 1200, d, 2)): d.text((x + 16, 578 + i * 25), ln, font=F(R, 22), fill=(40, 50, 75), anchor="lm")
        if s.get("quellen"): d.text((x + 16, 632), "Quellen: " + " · ".join(s["quellen"]), font=F(B, 17), fill=C["accent"], anchor="lm")
        # Laufband
        d.rectangle([0, 650, W, H], fill=C["accent"]); d.rectangle([0, 650, 215, H], fill=C["navy"]); d.text((107, 685), "EILMELDUNGEN", font=F(B, 19), fill=C["white"], anchor="mm")
        return im

def ticker_dateien(st, ordner):
    """Der Ticker als sich wiederholender Streifen (PNG) und das Beschriftungsfeld, die ffmpeg flüssig darüberlegt."""
    k = int((W - 215) / st.tw) + 3; streifen = Image.new("RGB", (st.tw * k, 56), C["accent"])
    for q in range(k): streifen.paste(st.tk, (q * st.tw, 0))
    sp = os.path.join(ordner, "ticker.png"); streifen.save(sp)
    lab = Image.new("RGB", (215, H - 650), C["navy"]); ImageDraw.Draw(lab).text((107, 35), "EILMELDUNGEN", font=F(B, 19), fill=C["white"], anchor="mm")
    lp = os.path.join(ordner, "label.png"); lab.save(lp); return sp, lp

def abspann(credits, sek_pro_seite=6, pro_seite=6):
    seiten = []; zeilen = [(f["titel"], f["autor"], f["lizenz"], f["seite"]) for f in credits]
    for i in range(0, max(1, len(zeilen)), pro_seite): seiten.append(zeilen[i:i + pro_seite])
    out = []
    for pi, z in enumerate(seiten):
        im = hintergrund(); d = ImageDraw.Draw(im); d.rectangle([0, 60, W, 640], fill=C["lt_bg"]); d.rectangle([0, 60, W, 72], fill=C["accent"])
        d.text((W // 2, 110), f"Bildquellen und Kennzeichnung ({pi + 1}/{len(seiten)})", font=F(B, 34), fill=C["lt_fg"], anchor="mm"); y = 160
        for (t, a, l, u) in z:
            d.text((50, y), t[:70], font=F(R, 22), fill=C["lt_fg"], anchor="lm"); d.text((50, y + 26), f"{a[:40]} · {l} · {u.replace('https://', '')[:60]}", font=F(R, 19), fill=(80, 90, 110), anchor="lm"); y += 62
        for i, ln in enumerate(["Symbolbilder: frei lizenziert, nicht vom Ereignis. Zitate, Zahlen und Grafiken stammen aus den genannten Quellen.",
                                "Sprecher: KI-gezeichnet. Stimme: Computerstimme. Inhalt zusammengestellt von Claude (Anthropic)."]):
            d.text((W // 2, 570 + i * 28), ln, font=F(R, 19), fill=C["lt_fg"], anchor="mm")
        out.append(im)
    return out, sek_pro_seite

SENDUNG = "MARCS NACHRICHTEN"          # Name oben links im Bild; mit --sendung änderbar (z. B. für Marcs Geopolitik)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("folge"); ap.add_argument("--repo", required=True); ap.add_argument("--folgen-ordner", default="folgen", help="Ordner im Repo mit ID.m4a und ID.chapters.json (z. B. folgen-geopolitik)"); ap.add_argument("--sendung", default="MARCS NACHRICHTEN", help="Name oben links im Bild"); ap.add_argument("--inhalt", required=True); ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--woerter"); ap.add_argument("--cache", default="bild-cache"); ap.add_argument("--fps", type=int, default=20); ap.add_argument("--crf", type=int, default=26); ap.add_argument("--max", type=float, default=0); ap.add_argument("--von", type=float, default=0, help="Ausschnitt: Start in Sekunden (für Entwürfe)"); ap.add_argument("--bis", type=float, default=0, help="Ausschnitt: Ende in Sekunden")
    a = ap.parse_args()
    global SENDUNG; SENDUNG = a.sendung
    if 30 % a.fps: a.fps = 15           # nur Teiler von 30 (10, 15, 30)
    audio = os.path.join(a.repo, a.folgen_ordner, a.folge + ".m4a"); chap = os.path.join(a.repo, a.folgen_ordner, a.folge + ".chapters.json"); inhalt = json.load(open(a.inhalt, encoding="utf-8"))
    dauer = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio], capture_output=True, text=True).stdout)
    if a.max: dauer = min(dauer, a.max)
    for kn, ml in inhalt.get("kapitel", {}).items():          # Zitate: Auslassungen nur als [...] (Marc, 30.11.2026)
        for m in ml:
            t = (m.get("visual") or {}).get("text", "") if (m.get("visual") or {}).get("art") == "zitat" else ""
            if "…" in t or re.search(r"(?<!\[)\.\.\.(?!\])", t): print(f"WARNUNG Kapitel {kn}, Zitat von {m['visual'].get('name')}: Auslassung bitte als [...] schreiben, nicht als … oder ...", flush=True)
    kap = [k for k in kapitel_lesen(chap, dauer, inhalt.get("rubriken")) if k["start"] < dauer]
    woerter = woerter_holen(audio, a.woerter); segs = [s for s in zeitplan(kap, inhalt, woerter, dauer) if s["von"] < dauer]
    for s in segs: s["bis"] = min(s["bis"], dauer)
    print("Kapitel:", len(kap), "· Meldungen:", len(segs), "· Dauer:", round(dauer), "s", flush=True)
    for s in segs: print(f"  {s['von']:6.1f}–{s['bis']:6.1f}  K{s['kap'] + 1:<2} {s['titel'][:60]}  [{(s.get('visual') or {}).get('art', '-')}]", flush=True)
    st = Studio(kap, segs, inhalt.get("eilmeldungen", []), a.folge, dauer, a.fps, audio, a.cache, woerter)
    ausschnitt = bool(a.von or a.bis); von = a.von; bis = min(a.bis or dauer, dauer)
    seiten, sps = ([], 6) if ausschnitt else abspann(st.credits)
    n0 = int(von * a.fps); n_audio = int(math.ceil(bis * a.fps))
    meta = ";FFMETADATA1\n" + "".join(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(k['start'] * 1000)}\nEND={int(k['ende'] * 1000)}\ntitle={k['roh']}\n" for k in kap)
    mp = a.out + ".meta"; open(mp, "w", encoding="utf-8").write(meta)
    import tempfile
    tdir = tempfile.mkdtemp(prefix="ticker-"); tkp, lbp = ticker_dateien(st, tdir)
    TEMPO = 90                                                    # Pixel pro Sekunde, die das Laufband wandert
    haupt = bis - von                                             # Länge des Teils mit Laufband (ohne Abspann)
    fg = (f"[0:v][1:v]overlay=x='215-round(mod((t+{von})*{TEMPO}+0.001,{st.tw}))':y=653:eval=frame:enable='between(t,0,{haupt})':format=rgb[c];"
          f"[c][2:v]overlay=0:650:enable='between(t,0,{haupt})':format=rgb[v]")
    basis = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
             "-loop", "1", "-framerate", "30", "-i", tkp, "-loop", "1", "-framerate", "30", "-i", lbp]
    kodek = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-crf", str(a.crf), "-preset", "medium", "-c:a", "aac", "-b:a", "64k"]
    if ausschnitt:
        cmd = basis + ["-ss", str(von), "-t", str(bis - von), "-i", audio, "-filter_complex", fg, "-map", "[v]", "-map", "3:a"] + kodek + ["-shortest", "-movflags", "+faststart", a.out]
    else:
        cmd = basis + ["-i", audio, "-i", mp, "-filter_complex", fg, "-map", "[v]", "-map", "3:a", "-map_metadata", "4"] + kodek + [
               "-af", f"{LUECKEN},apad=pad_dur={len(seiten) * sps}", "-t", str(dauer + len(seiten) * sps), "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    dup = 30 // a.fps          # jedes Studiobild wird so oft geschrieben, dass der Strom 30 Bilder pro Sekunde hat (das Laufband bewegt sich mit 30)
    for n in range(n0, n_audio):
        b = st.frame(n).tobytes()
        for _ in range(dup): p.stdin.write(b)
        if n % (a.fps * 30) == 0: print(f"  {n / a.fps:6.0f} s / {bis:.0f} s", flush=True)
    for im in seiten:
        b = im.tobytes()
        for _ in range(sps * 30): p.stdin.write(b)
    p.stdin.close(); p.wait(); os.remove(mp); shutil.rmtree(tdir, ignore_errors=True)
    with open(os.path.splitext(a.out)[0] + ".quellen.txt", "w", encoding="utf-8") as f:
        f.write("Bildquellen (Wikimedia Commons, frei lizenziert; Symbolbilder, nicht vom Ereignis)\n\n")
        for c in st.credits: f.write(f"- {c['titel']} | {c['autor']} | {c['lizenz']} | {c['seite']}\n")
        f.write("\nMeldungen mit Quellen\n\n")
        for s in segs: f.write(f"- {s['von']:.0f} s | {s['titel']} | {', '.join(s.get('quellen', []))}\n")
    print("fertig:", a.out, round(os.path.getsize(a.out) / 1e6, 1), "MB", flush=True)

if __name__ == "__main__": main()
