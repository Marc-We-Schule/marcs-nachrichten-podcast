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
