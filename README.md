# Marcs Nachrichten (Podcast)

Tägliche Nachrichten als Hörfassung mit Kapiteln, erzeugt von Claude (entwickelt von Anthropic) mit einer Computerstimme.

- Feed für die Podcast-App: https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/feed.xml
- Apple Podcasts: Mediathek → „…“ → „Sendung per URL folgen“ → Feed-Adresse einfügen.
- Folgen älter als 30 Tage werden entfernt.
- Quelle der Texte: Nachrichten-Archiv im (privaten) Repo Claude-skills, Branch `nachrichten-archiv`.
- Video-Feed (zu jeder Folge ein Video): https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/feed-video.xml (Videos liegen auf dem Zweig `video`).

## Eigener Podcast: Marcs KI-Radar
Getrennt von den Nachrichten (Marc, 08.12.2026). Zweimal pro Woche Neues zu Claude und KI.
- Feed: https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/feed-ki-radar.xml
- Dateien: `feed-ki-radar.xml`, `ki-radar.json`, `folgen-ki-radar/`, `cover-ki-radar.png`, Werkzeug `werkzeuge/ki_radar_podcast.py` (Folgen 60 Tage).
- Auftrag des Radars: Repo `ki-setup`, Ordner `radar/`.

## Eigener Feed: Marcs Geopolitik der Woche
Wunsch von Marc (Idee 23, 26.12.2026): ein eigener Feed für Geopolitisches, **wöchentlich (sonntags, nach dem Wochenrückblick) und bei besonderen Ereignissen**. Getrennt von den Nachrichten und vom KI-Radar.
- **Definition „Geopolitik“ (Vorschlag, wartet auf Marcs Ja):** Krieg und Frieden, Außen- und Sicherheitspolitik, Bündnisse, Sanktionen, Handelskonflikte zwischen Staaten.
- Feed: https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/feed-geopolitik.xml (noch leer, bis die erste Folge erscheint)
- Dateien: `feed-geopolitik.xml`, `geopolitik.json`, `folgen-geopolitik/`, `cover-geopolitik.png`, Werkzeug `werkzeuge/geopolitik_podcast.py` (Folgen 90 Tage, optional Quellenzeilen als 7. Argument).
