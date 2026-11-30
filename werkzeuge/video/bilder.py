#!/usr/bin/env python3
"""Sucht frei lizenzierte Symbolbilder (Karten, Wahrzeichen) auf Wikimedia Commons.
Behält nur CC0, gemeinfrei, CC BY und CC BY-SA. Speichert Autor, Lizenz und Seite zu jedem Bild."""
import html, json, os, re, subprocess, time, urllib.parse

UA = "NachrichtenVideo/1.0 (Schulprojekt, Symbolbilder fuer Nachrichtenvideo)"
API = "https://commons.wikimedia.org/w/api.php"
OK_LIZENZ = re.compile(r"^(CC0|CC[- ]BY(-SA)?[- ]\d|Public domain|PD)", re.I)
VERBOTEN = re.compile(r"-NC|-ND|fair use|GFDL only", re.I)
# Titel-Wörter, bei denen wir nie ein Bild nehmen (keine Gewalt- oder Kriegsfotos als Symbolbild)
SPERRE = re.compile(r"\b(war|battle|attack|attacks|bomb|bombing|strike|killed|dead|corpse|massacre|weapon|weapons|missile|soldier|soldiers|military|fight|fighting|riot|protest|nude|crash|fire|explosion|victim|victims|wreck|destroyed|destruction|damage|damaged|ruins|rubble|aftermath|refugee|refugees|wounded|casualties|hostage|hostages|terror|terrorist|genocide|famine|starvation|body|bodies|injured|funeral|coffin|execution|prisoner|prisoners|gun|guns|tank|tanks|army|troops)\b", re.I)

# Stichwort im Kapiteltitel -> Suchbegriffe. Bei Konflikten bewusst nur Karten, keine Ereignisfotos.
ORTE = {
 "spanien": ["Madrid skyline"], "schweiz": ["Bern Bundeshaus"], "deutschland": ["Berlin Reichstag building"],
 "ukraine": ["Ukraine location map"], "europa": ["Europe location map"], "israel": ["Israel location map"],
 "gaza": ["Gaza Strip location map"], "nahost": ["Middle East location map"], "iran": ["Iran location map"],
 "jemen": ["Yemen location map"], "asien": ["Asia location map"], "pazifik": ["Pacific Ocean location map"],
 "afrika": ["Africa location map"], "amerika": ["Americas location map"], "usa": ["Washington Capitol building"],
 "china": ["China location map"], "russland": ["Russia location map"], "frankreich": ["Paris skyline"],
 "italien": ["Rome skyline"], "großbritannien": ["London skyline"], "polen": ["Warsaw skyline"],
 "türkei": ["Turkey location map"], "syrien": ["Syria location map"], "libanon": ["Lebanon location map"],
 "sudan": ["Sudan location map"], "japan": ["Tokyo skyline"], "indien": ["India location map"],
 "brasilien": ["Brazil location map"], "venezuela": ["Venezuela location map"], "kolumbien": ["Colombia location map"],
 "mexiko": ["Mexico location map"], "kanada": ["Canada location map"], "australien": ["Sydney Opera House"],
 "niederlande": ["Amsterdam canal houses"], "österreich": ["Vienna skyline"], "belgien": ["Brussels Grand Place"],
 "wirtschaft": ["Frankfurt skyline"], "börse": ["Frankfurt Stock Exchange building"], "eu ": ["European Parliament Strasbourg"],
}

def _curl(url, out=None, params=None):
    cmd = ["curl", "-sS", "-m", "60", "-A", UA, "-L"]
    if params:
        for k, v in params.items(): cmd += ["--data-urlencode", f"{k}={v}"]
        cmd += ["-G", url]
    else:
        cmd += [url]
    if out: cmd += ["-f", "-o", out]       # -f: bei HTTP-Fehler (z. B. 429) fehlschlagen statt eine Fehlerseite zu speichern
    r = subprocess.run(cmd, capture_output=True, timeout=90)
    return r.stdout if not out else r.returncode == 0

def _download(url, datei):
    for versuch in range(4):
        if _curl(url, out=datei) and os.path.getsize(datei) >= 5000: return True
        time.sleep(3 + 4 * versuch)
    return False

def _clean(s, n=60):
    s = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
    return (s[:n - 1] + "…") if len(s) > n else s

def suche(begriff, cache_dir, limit=15):
    """Mit Ausweichbegriffen: bei Karten notfalls 'X map', 'X locator map', 'X political map'."""
    if "location map" in begriff.lower():
        ort = re.sub(r"\s*location map\s*$", "", begriff, flags=re.I).strip()
        for v in (begriff, ort + " map", ort + " locator map", ort + " political map"):
            for versuch in range(2):
                r = _suche(v, cache_dir, limit, begriff)
                if r: return r
                time.sleep(4)
        return []
    return _suche(begriff, cache_dir, limit, begriff)

def _suche(begriff, cache_dir, limit, schluessel):
    """Gibt eine Liste geeigneter Bilder zurück (Dicts mit Datei, Titel, Autor, Lizenz, Seite)."""
    os.makedirs(cache_dir, exist_ok=True)
    key = re.sub(r"\W+", "_", schluessel.lower())
    meta_p = os.path.join(cache_dir, key + ".json")
    if os.path.exists(meta_p):
        return json.load(open(meta_p, encoding="utf-8"))
    time.sleep(0.6)
    raw = _curl(API, params={"action": "query", "generator": "search", "gsrsearch": begriff, "gsrnamespace": "6",
                             "gsrlimit": str(limit), "prop": "imageinfo", "iiprop": "url|extmetadata|mime|size",
                             "iiurlwidth": "1280", "format": "json"})
    pages = None
    for versuch in range(3):
        try: pages = json.loads(raw)["query"]["pages"].values(); break
        except Exception:
            time.sleep(2 + 3 * versuch)
            raw = _curl(API, params={"action": "query", "generator": "search", "gsrsearch": begriff, "gsrnamespace": "6",
                                     "gsrlimit": str(limit), "prop": "imageinfo", "iiprop": "url|extmetadata|mime|size",
                                     "iiurlwidth": "1280", "format": "json"})
    if pages is None: return []          # Netzwerkfehler: nicht zwischenspeichern
    pages = sorted(pages, key=lambda p: p.get("index", 99))
    treffer = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata", {}); titel = p.get("title", "")
        lic = (m.get("LicenseShortName", {}).get("value") or "")
        if not OK_LIZENZ.search(lic) or VERBOTEN.search(lic) or SPERRE.search(titel): continue
        if "map" in begriff.lower():     # Kartensuche: nur echte, moderne Karten (keine Fotos, keine historischen Karten)
            ort = re.sub(r"\s*location map\s*$", "", begriff.lower()).strip()
            if not re.search(r"map|karte|locator", titel, re.I) or re.search(r"\b1[0-8]\d\d\b|histor|ancient|antique|old\b|wall map|serio|comic|cartoon|caricature|satir|propaganda|vintage|puzzle", titel, re.I): continue
            if re.search(r"[-_ ](ar|he|fa|ru|zh|ja|ko)\.(svg|png|jpg)$", titel, re.I): continue   # keine Karten mit nichtlateinischer Beschriftung
            if not re.match(re.escape(ort) + r"\b", titel.replace("File:", "").lower()): continue   # Titel muss mit dem Ort beginnen ('Africa', nicht 'South Africa')
        w, h = ii.get("thumbwidth") or ii.get("width") or 0, ii.get("thumbheight") or ii.get("height") or 0
        mime = ii.get("mime", "")
        if not ii.get("thumburl") or not (h and 1.0 <= w / h <= 2.6): continue
        if mime not in ("image/jpeg", "image/png", "image/svg+xml"): continue
        if mime != "image/svg+xml" and (ii.get("width") or 0) < 1000: continue
        if SPERRE.search(_clean(m.get("ImageDescription", {}).get("value"), 200)): continue
        ext = ".png" if ii["thumburl"].lower().endswith(".png") else ".jpg"
        datei = os.path.join(cache_dir, f"{key}_{len(treffer)}{ext}")
        if not _download(ii["thumburl"], datei): continue
        treffer.append({"datei": datei, "titel": _clean(titel.replace("File:", ""), 70),
                        "autor": re.sub(r"\s*(derivative work|Derivative work).*$", "", _clean(m.get("Artist", {}).get("value"), 60)) or "Unbekannt",
                        "lizenz": lic, "seite": ii.get("descriptionurl", ""), "begriff": begriff})
        if len(treffer) >= 3: break
        time.sleep(1.0)
    if treffer: json.dump(treffer, open(meta_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return treffer

def begriffe_fuer(thema):
    t = " " + thema.lower() + " "
    out = []
    for k, v in ORTE.items():
        if k in t and v[0] not in out: out += v
    return out[:3]

if __name__ == "__main__":
    import sys
    for b in sys.argv[1:]:
        for x in suche(b, "cache"): print(b, "->", x["titel"], "|", x["autor"], "|", x["lizenz"])
