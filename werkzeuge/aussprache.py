#!/usr/bin/env python3
"""Aussprachehilfe für die Computerstimme (wird von sprich.py vor dem Sprechen angewendet).

Löst Probleme wie „Xi“ → die Stimme liest „elf“ (römische Ziffer XI), oder „Leo XIV.“ → „Leo vierzehn“.
Ersetzungen stehen in aussprache.json (Schlüssel „woerter“: Schreibweise → Aussprache-Schreibweise).
Nur Wörter eintragen, bei denen die Aussprache wirklich schlecht ist; jede Zeile wirkt in ALLEN Folgen.

Aufruf zum Testen:  python3 aussprache.py "Text mit Xi Jinping und Papst Leo XIV."
"""
import json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
ORDINAL = {"I": "der Erste", "II": "der Zweite", "III": "der Dritte", "IV": "der Vierte", "V": "der Fünfte", "VI": "der Sechste",
           "VII": "der Siebte", "VIII": "der Achte", "IX": "der Neunte", "X": "der Zehnte", "XI": "der Elfte", "XII": "der Zwölfte",
           "XIII": "der Dreizehnte", "XIV": "der Vierzehnte", "XV": "der Fünfzehnte", "XVI": "der Sechzehnte", "XVII": "der Siebzehnte",
           "XVIII": "der Achtzehnte", "XIX": "der Neunzehnte", "XX": "der Zwanzigste"}

HERRSCHER = {"Leo", "Pius", "Johannes", "Paul", "Benedikt", "Franziskus", "Gregor", "Clemens", "Charles", "Elisabeth", "Wilhelm", "Friedrich", "Ludwig",
             "Heinrich", "Karl", "Philipp", "Philippe", "Felipe", "Frederik", "Haakon", "Harald", "Carl", "Gustaf", "Albert", "Mswati", "Letsie",
             "Abdullah", "Mohammed", "Hamad", "Hans-Adam", "Guillaume", "Alexander", "Nikolaus", "Georg", "Edward", "Henry", "Tupou", "Willem"}

def laden(pfad=None, stimme=None):
    """Grundliste „woerter“; für eine Stimme mit eigenem Abschnitt in „stimmen“ gilt dieser:
    basis=false: nur die Stimmen-Liste (z. B. englische Stimme, die englische Namen ohnehin richtig spricht),
    sonst Grundliste plus Stimmen-Liste (leerer Wert = Eintrag der Grundliste für diese Stimme abschalten)."""
    pfad = pfad or os.path.join(HIER, "aussprache.json")
    d = json.load(open(pfad, encoding="utf-8")) if os.path.exists(pfad) else {}
    w = dict(d.get("woerter", {}))
    st = d.get("stimmen", {}).get(stimme) if stimme else None
    if st:
        if st.get("basis") is False: w = {}
        w.update(st.get("woerter", {}))
    return {k: v for k, v in w.items() if v}

def anwenden(text, woerter=None, stimme=None):
    woerter = laden(stimme=stimme) if woerter is None else woerter
    # 1) römische Ordnungszahlen nach Eigennamen: „Leo XIV.“ -> „Leo der Vierzehnte“ (Nominativ; für Fälle wie „von Leo XIV.“ nicht perfekt)
    # Nur bei Herrschern und Päpsten (Vornamen-Liste oder Titel davor). „Plattform X“, „Typ V“, „Phase II“ bleiben unverändert (Marc, 08.12.2026: „X“ wurde „der Zehnte“ gelesen).
    def rom(m):
        titel, name, z = m.group(1), m.group(2), m.group(3)
        if z not in ORDINAL or not (titel or name in HERRSCHER): return m.group(0)
        rest = m.string[m.end():].lstrip()
        punkt = "." if m.group(0).endswith(".") and (not rest or not rest[0].islower()) else ""   # Satzpunkt behalten, Ordnungspunkt weglassen
        return f"{(titel or '') + name} {ORDINAL[z]}{punkt}"
    text = re.sub(r"\b((?:Papst|König|Königin|Kaiser|Kaiserin|Fürst|Prinz|Zar|Sultan|Emir|Scheich|Großherzog|Patriarch|Kardinal)\s+)?([A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)?)\s+([IVX]{1,5})\b\.?", rom, text)
    # 1b) Klammer-Bindestrich-Schreibung: „(Welt-)All“ -> „Weltall“ (sonst liest eine mehrsprachige Stimme „All“ englisch)
    text = re.sub(r"\(([A-Za-zÄÖÜäöüß]+)-\)([A-Za-zÄÖÜäöüß]+)", lambda m: m.group(1) + m.group(2).lower(), text)
    # 2) Wortliste, längste Einträge zuerst, nur ganze Wörter
    for schreib in sorted(woerter, key=len, reverse=True):
        text = re.sub(r"(?<![\wäöüÄÖÜß-])" + re.escape(schreib) + r"(?![\wäöüÄÖÜß-])", woerter[schreib], text)
    return text

if __name__ == "__main__":
    print(anwenden(" ".join(sys.argv[1:])))
