# Nutzung: python3 sprich.py STIMME TEXTDATEI AUSGABE.mp3 [ZITATSTIMME]
# - Wendet vor dem Sprechen die Aussprachehilfe an (aussprache.py / aussprache.json).
# - Zitate (Marc, 02.12.2026): Text zwischen [[Z]] und [[/Z]] spricht die ZITATSTIMME (zweite Stimme, damit man hört, dass jetzt
#   die zitierte Person „spricht“). Ohne Marken oder ohne ZITATSTIMME wird alles mit STIMME gesprochen wie bisher.
#   Beispiel: ... sagte Sánchez: [[Z]]Heute ist eine traurige Nacht für unser Land.[[/Z]] Feijóo dagegen ...
# - Test ohne Netz: SPRICH_MOCK=1 (erzeugt stattdessen Stille in passender Länge).
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aussprache

def synth(text, stimme, out):
    if os.environ.get("SPRICH_MOCK"):
        sek = max(0.5, len(text) / 15)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{sek:.2f}", "-q:a", "9", out], check=True)
        return
    import certifi
    certifi.where = lambda: '/root/.ccr/ca-bundle.crt'
    import asyncio, edge_tts
    asyncio.run(edge_tts.Communicate(text, stimme, rate='+0%').save(out))

def teile(text):
    """Zerlegt in (Text, ist_zitat)-Stücke anhand der Marken [[Z]]...[[/Z]]."""
    out, pos = [], 0
    for m in re.finditer(r"\[\[Z\]\](.*?)\[\[/Z\]\]", text, re.S):
        if text[pos:m.start()].strip(): out.append((text[pos:m.start()].strip(), False))
        if m.group(1).strip(): out.append((m.group(1).strip(), True))
        pos = m.end()
    if text[pos:].strip(): out.append((text[pos:].strip(), False))
    return out

def main():
    v, tf, out = sys.argv[1:4]  # Hauptstimme seit 02.12.2026 (Marc): en-US-BrianMultilingualNeural
    zv = sys.argv[4] if len(sys.argv) > 4 else None
    roh = open(tf, encoding="utf-8").read()
    if "[[Z]]" not in roh or not zv:
        synth(aussprache.anwenden(re.sub(r"\[\[/?Z\]\]", "", roh), stimme=v), v, out); return
    tmp = tempfile.mkdtemp(prefix="sprich-"); liste = []
    stille = os.path.join(tmp, "stille.mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.25", "-q:a", "9", stille], check=True)
    for i, (t, zitat) in enumerate(teile(roh)):
        f = os.path.join(tmp, f"{i:03d}.mp3"); t = aussprache.anwenden(t, stimme=zv if zitat else v)
        try: synth(t, zv if zitat else v, f)
        except Exception as e:
            if not zitat: raise
            print(f"Hinweis: Zitatstimme {zv} nicht verfügbar ({type(e).__name__}), Zitat mit Hauptstimme", file=sys.stderr); synth(t, v, f)
        if zitat or (i and liste): liste.append(stille)
        liste.append(f)
        if zitat: liste.append(stille)
    lst = os.path.join(tmp, "liste.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in liste))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "libmp3lame", "-q:a", "4", out], check=True)

if __name__ == "__main__": main()
