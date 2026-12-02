# Werkzeuge

1. `pip install edge-tts` (Stimme: de-DE-ConradNeural).
2. Je Kapitel eine Textdatei, dann `python3 sprich.py de-DE-ConradNeural kapitel.txt kapitel.mp3`.
3. Kapitel mit 1,2 s Pause per ffmpeg zusammenfügen (concat), Kapitelmarken per FFMETADATA, Ausgabe AAC 64k als .m4a; dazu `chapters.json` (Podcasting 2.0).
4. `python3 -I podcast.py REPO AUDIO.m4a chapters.json "Titel" "Beschreibung" JJJJ-MM-TT-HHMM` – fügt die Folge hinzu, entfernt Folgen älter als 30 Tage, schreibt feed.xml und index.html.
5. Commit und Push auf main.

6. Video auf Anfrage: siehe `werkzeuge/video/LIESMICH.md`.

## Aussprache und zweite Stimme (neu)
- `aussprache.json` + `aussprache.py`: Namen werden vor dem Vorlesen in Lautschrift-Schreibweise umgeschrieben (z. B. Xi → Schi, „Leo XIV.“ → „Leo der Vierzehnte“). Nur im Sprechtext, nie im geschriebenen Text. Neue Fälle (Marc meldet Falschaussprache) dort eintragen.
- `regierungschefs.json`: Staats- und Regierungschefs (Wikipedia-Stand, ungeprüft) als Namensliste zum Abgleichen.
- `sprich.py STIMME TEXT AUSGABE.mp3 [ZITATSTIMME]`: Zitate im Sprechtext als `[[Z]]…[[/Z]]` markieren, dann liest die zweite Stimme sie. `SPRICH_MOCK=1` testet ohne Netz. **Zitatstimme: `de-DE-KatjaNeural`** (geprüft 02.12.2026: Katja, Tanja und Christoph liefern eigenständigen Ton; Katja als Frauenstimme hebt sich am deutlichsten von Conrad ab). Aufruf: `python3 sprich.py de-DE-ConradNeural kNN.txt kNN.mp3 de-DE-KatjaNeural`.
- `index.html` ist jetzt eine feste Webseite (Audio/Video-Umschalter), `podcast.py` überschreibt sie nicht mehr. Videos: 14 Tage, Audio: 30 Tage.
