# Video-Version einer Podcast-Folge (auf Anfrage)

Marc (30.11.2026): Zu einer Folge soll es auf Wunsch ein Video geben: Studio mit gezeichnetem Sprecher, Bauchbinden, Laufband und Symbolbildern, im Stil „A, Klassisches Studio“ (dunkelblau, rote Akzente). **Nur auf Anfrage**, nicht jede Nacht.

## Aufruf
```
python3 werkzeuge/video/video.py 2026-11-30-0530 --repo . --out folge-2026-11-30.mp4 --cache /tmp/bild-cache
```
- Braucht `ffmpeg`, `python3` mit `numpy` und `pillow`, Schrift DejaVu. Kein TTS nötig: **Ton und Kapitel kommen aus der Folge** (`folgen/ID.m4a`, `ID.chapters.json`).
- Dauer: etwa 5 bis 6 Minuten für eine 10-Minuten-Folge (20 Bilder pro Sekunde). Ergebnis etwa 20 MB. Dazu entsteht `…quellen.txt` mit allen Bildquellen.
- Das Video wird **nicht ins Repository committet** (die Git-Historie würde dauerhaft wachsen). Es wird Marc per `SendUserFile` geschickt (oder auf seinen Wunsch an einen anderen Ort gelegt).

## Was das Video zeigt
- Sprecher: gezeichnete Figur, **als KI gekennzeichnet**. Der Mund folgt der Lautstärke der echten Stimme, dazu Blinzeln und leichte Kopfbewegung.
- Je Kapitel eine **Bauchbinde** mit dem Kapiteltitel, dazu ein **Laufband** mit allen Themen und die Uhrzeit der Folge.
- Bildfläche: **Symbolbilder**, aus dem Ortsnamen im Kapiteltitel abgeleitet (`bilder.py`, Wörterbuch `ORTE`). Bei Konflikten und Kriegen **nur Karten**, bei ruhigen Themen ein Wahrzeichen. Ohne Treffer eine Textkarte mit dem Thema.
- Abspann mit **Bildquellen, Autor und Lizenz**. Zusätzlich steht an jedem Bild „Symbolbild, nicht vom Ereignis“ mit Lizenz und Autor.

## Regeln für Bilder (nicht lockern)
- Nur **frei lizenzierte** Bilder von Wikimedia Commons: CC0, gemeinfrei, CC BY, CC BY-SA. Keine Agenturfotos (dpa, Reuters, AP, AFP).
- **Keine Kriegs-, Gewalt-, Zerstörungs- oder Opferfotos**, keine historischen oder satirischen Karten, keine KI-Bilder von echten Ereignissen. Dafür sorgt der Filter `SPERRE` in `bilder.py`. Wer ihn ändert, muss Marc fragen.
- Jedes Bild muss als Symbolbild gekennzeichnet sein. Der Sprecher muss als KI gekennzeichnet sein.
- Anfragen an Wikimedia mit allgemeinem User-Agent, ohne persönliche Daten.
- Immer die Bilder im fertigen Video ansehen (mindestens einige Einzelbilder nach Kapitelanfängen), bevor es an Marc geht.

## Eigene Suchbegriffe je Kapitel (optional)
`--bilder bilder.json` mit Kapitelnummer als Schlüssel und einer Liste englischer Suchbegriffe:
```
{"3": ["Ukraine location map"], "8": ["Frankfurt skyline"]}
```
Begriffe mit „location map“ werden streng auf moderne Karten geprüft.
