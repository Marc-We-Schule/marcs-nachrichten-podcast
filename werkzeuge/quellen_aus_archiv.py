#!/usr/bin/env python3
# Nutzung: python3 -I werkzeuge/quellen_aus_archiv.py REPO ARCHIVORDNER
#
# Zweck: Trägt zu jeder Folge in folgen.json die Quellen der Ausgabe ein (Feld "quellen")
# und schreibt danach feed.xml neu (über podcast.py ohne weitere Argumente).
# So steht in jeder Folgenbeschreibung "Quellen: ...", und die Webseite kann sie zeigen.
#
# ARCHIVORDNER = Ordner nachrichten/archiv des (privaten) Nachrichten-Archivs mit den
# Tagesdateien JJJJ-MM-TT.md. Das Archiv selbst kommt NICHT ins öffentliche Repo;
# übernommen werden nur die Namen der Medien aus dem Abschnitt "Quellenübersicht".
#
# Idempotent: Folgen, die schon "quellen" haben, bleiben unverändert.
import sys, os, re, json, subprocess

# Welches Wort steht in der Überschrift (## ...) des Archivs zu welcher Folgenart?
# Schlüssel = Ende der Folgen-ID (nach dem Datum), Wert = Suchwort in der Überschrift.
ART = {"0530": "Morgenausgabe", "1100": "Zwischenstand", "2000": "Abendausgabe",
       "wochenrueckblick": "Wochenrückblick", "xxl": "XXL", "1340-brennpunkt": "Brennpunkt"}

def abschnitt(text, suchwort):
    """Gibt den Teil des Tagesarchivs zurück, dessen '## '-Überschrift das Suchwort enthält."""
    teile = re.split(r"(?m)^## ", text)          # jede Ausgabe beginnt mit '## '
    for t in teile[1:]:
        kopf = t.split("\n", 1)[0]
        if suchwort.lower() in kopf.lower():
            return t
    return None

# Adresse des (privaten) Archivs auf GitHub. Der Link öffnet nur für Marc, wenn er bei GitHub angemeldet ist;
# für alle anderen zeigt GitHub "nicht gefunden". Im öffentlichen Repo steht nur diese Adresse, kein Archivtext.
ARCHIV_URL = "https://github.com/Marc-We-Schule/Claude-skills/blob/nachrichten-archiv/nachrichten/archiv/"

def anker(sektion):
    """Baut den Sprunganker wie GitHub ihn für die Überschrift '## ...' der Ausgabe erzeugt:
    klein schreiben, alles außer Buchstaben, Ziffern, Leerzeichen und Bindestrichen weglassen, Leerzeichen zu '-'."""
    kopf = sektion.split("\n", 1)[0].strip().lower()
    kopf = "".join(ch for ch in kopf if ch.isalnum() or ch in " -_")
    return kopf.replace(" ", "-")

def quellen_von(sektion):
    """Liest die Zeilen '- **Region:** Medium, Medium' unter '### Quellenübersicht'."""
    # Die Aufzählung endet an der ersten Leerzeile (danach folgen Erreichbarkeitstest usw.).
    m = re.search(r"(?m)^### Quellenübersicht\s*\n(.*?)(?=\n\n|\n###|\Z)", sektion, re.S)
    if not m:
        return []
    ergebnis = []
    for zeile in m.group(1).splitlines():
        z = re.match(r"^- \*\*(.+?):\*\*\s*(.+)$", zeile.strip())
        if z:
            ergebnis.append(f"{z.group(1)}: {z.group(2).strip()}")
    return ergebnis

def main():
    repo, archiv = sys.argv[1], sys.argv[2]
    pfad = os.path.join(repo, "folgen.json")
    folgen = json.load(open(pfad, encoding="utf-8"))
    neu, neu_links, offen = 0, 0, []
    for f in folgen:
        datum, art = f["id"][:10], f["id"][11:]
        wort = ART.get(art)
        text, tagesdatei = None, None
        # Tagesdatei suchen; Sammelfolgen (xxl) liegen im Archiv am Folgetag
        for tag in (datum, "%s-%02d" % (datum[:7], int(datum[8:]) + 1)):
            datei = os.path.join(archiv, tag + ".md")
            if os.path.exists(datei):
                sek = abschnitt(open(datei, encoding="utf-8").read(), wort) if wort else None
                if sek:
                    text, tagesdatei = sek, tag
                    break
        # Archiv-Link (Wunsch von Marc, 02.01.2027): Tagesdatei plus Anker der Ausgabe; nur eintragen, wenn noch keiner da ist
        if text and not f.get("archiv"):
            f["archiv"] = ARCHIV_URL + tagesdatei + ".md#" + anker(text)
            neu_links += 1
        if f.get("quellen"):
            continue                                    # Quellen sind schon eingetragen
        q = quellen_von(text) if text else []
        if q:
            f["quellen"] = q
            neu += 1
        else:
            offen.append(f["id"])
    json.dump(folgen, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{neu} Folgen mit Quellen ergänzt, {neu_links} Archiv-Links ergänzt, {len(offen)} ohne Fund: {', '.join(offen) or '-'}")
    # Feed neu schreiben (podcast.py ohne Folge: liest folgen.json, schreibt feed.xml)
    hier = os.path.dirname(os.path.abspath(__file__))
    subprocess.check_call([sys.executable, "-I", os.path.join(hier, "podcast.py"), repo])

main()
