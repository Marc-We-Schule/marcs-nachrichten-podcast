# Werkzeuge

1. `pip install edge-tts`. **Hauptstimme seit 02.12.2026 (Marc): `en-US-BrianMultilingualNeural`** (mehrsprachige US-Stimme, spricht Deutsch; vorher de-DE-ConradNeural).
2. Je Kapitel eine Textdatei, dann `python3 sprich.py en-US-BrianMultilingualNeural kapitel.txt kapitel.mp3`.
3. Kapitel mit 1,2 s Pause per ffmpeg zusammenfügen (concat), Kapitelmarken per FFMETADATA, Ausgabe AAC 64k als .m4a; dazu `chapters.json` (Podcasting 2.0).
4. `python3 -I podcast.py REPO AUDIO.m4a chapters.json "Titel" "Beschreibung" JJJJ-MM-TT-HHMM` – fügt die Folge hinzu, entfernt Folgen älter als 30 Tage, schreibt feed.xml und index.html.
5. Commit und Push auf main.

6. Video auf Anfrage: siehe `werkzeuge/video/LIESMICH.md`.

## Aussprache und zweite Stimme (neu)
- `aussprache.json` + `aussprache.py`: Namen werden vor dem Vorlesen in Lautschrift-Schreibweise umgeschrieben (z. B. Xi → Schi, „Leo XIV.“ → „Leo der Vierzehnte“). Nur im Sprechtext, nie im geschriebenen Text. Neue Fälle (Marc meldet Falschaussprache) dort eintragen.
- `regierungschefs.json`: Staats- und Regierungschefs (Wikipedia-Stand, ungeprüft) als Namensliste zum Abgleichen.
- `sprich.py STIMME TEXT AUSGABE.mp3 [ZITATSTIMME]`: **Zweite Stimme abgeschaltet (Marc, 02.12.2026: gefällt ihm nicht).** Keine `[[Z]]`-Marker setzen und ohne viertes Argument aufrufen: `python3 sprich.py de-DE-ConradNeural kNN.txt kNN.mp3`. Die Technik bleibt im Werkzeug (getestete Zitatstimme war `de-DE-KatjaNeural`). `SPRICH_MOCK=1` testet ohne Netz.
- `index.html` ist jetzt eine feste Webseite (Audio/Video-Umschalter), `podcast.py` überschreibt sie nicht mehr. Videos: 14 Tage, Audio: 30 Tage.

- **Aussprache je Stimme (02.12.2026):** `aussprache.json` hat einen Abschnitt `stimmen`. Für Brian gilt nur die eigene Liste (`basis: false`), weil die deutschen Umschreibungen (z. B. „Schi Dschinping“) bei einer englischen Stimme schlechter klingen. Die Einträge stammen aus einem Rückwärtstest (vertonen, mit faster-whisper zurücktranskribieren, beste Schreibweise wählen), nicht aus Anhören. Neue Namen für Brian dort eintragen.
- **Akzent bei Brian (Marc, 02.12.2026):** Brian wählt die Sprache je Satz selbst. Sätze mit vielen fremden Namen und wenigen deutschen Wörtern (z. B. „Chinas Staatschef Xi Jinping empfing Nordkoreas Machthaber Kim Jong Un.“) spricht er mit fremdem Akzent; eine Spracherkennung hielt sie für Niederländisch. Abhilfe: solche Sätze deutscher formulieren („Der chinesische Staatschef … empfing den nordkoreanischen Machthaber …“), Genitive wie „Chinas“, „Nordkoreas“ vor Namen meiden, Namen nicht häufen. „Xi“ nie unverändert sprechen lassen (wird als römische 11 gelesen), die Aussprache-Liste macht daraus „Shi“.
- **„Die“ am Satzanfang (Marc, 12.12.2026):** Brian sprach großgeschriebenes „Die“ am Satzanfang in etwa 8 % der Fälle wie das englische „die“ („dai“); kleines „die“ mitten im Satz war nie betroffen (Formant-Messung über 35 Folgen, 0 von 1.061). Die Aussprache-Liste macht deshalb aus „Die“ (nur groß, nur ganzes Wort) „Dieh“; im Gegentest kippte danach keines mehr. Gleicher Effekt bei sehr kurzen Sätzen: ein Satz aus nur einem Wort wie „Nachher.“ wird englisch gelesen („Nature“). Solche Ein-Wort-Sätze vermeiden und in einen vollständigen Satz einbetten („Und so klingt es neu.“).

## Neue Stimme: Pocket TTS „juergen“ (Marc, 27.12.2026)
Marc hat nach Hörproben die deutsche Stimme **juergen** gewählt (Pocket TTS von Kyutai, MIT-Lizenz, läuft nur auf der CPU). Marcs geklonte Stimme klang gut, war aber mit Qwen3-TTS etwa 3-mal langsamer als die Sprechdauer; Pocket TTS ist etwa 3-mal schneller als die Sprechdauer.
- **Einrichten (einmal):** `pip install pocket-tts "tokenizers<1"` und PyTorch für CPU (`pip install torch --index-url https://download.pytorch.org/whl/cpu`). `tokenizers` 1.x passt noch nicht zu pocket-tts 4.0.1 (Fehler `get_vocab_size`). Das deutsche Modell lädt sich beim ersten Lauf selbst (ohne Anmeldung). Nur das Klon-Modell wäre bei Hugging Face gesperrt, wird hier nicht gebraucht.
- **Aufruf:** `python3 sprich.py pocket:juergen kapitel.txt kapitel.mp3` (statt `en-US-BrianMultilingualNeural`). Zitatstimme (4. Argument) bleibt aus.
- **Aussprache:** Für `pocket:juergen` gilt die deutsche Grundliste in `aussprache.json` („Schi Dschinping“ usw.), weil die Stimme deutsch ist. Die Brian-Sonderlisten (z. B. „Die“ → „Dieh“) gehören nur zu Brian. Die Einträge sind für juergen **noch nicht angehört**: erste Folgen prüfen, Namen mit falscher Aussprache melden.
- **Tempo:** 42 Sekunden Sprache in etwa 13 Sekunden Rechenzeit (4 Kerne, Cloud-Umgebung). Eine 10-Minuten-Folge braucht daher etwa 3 bis 4 Minuten.
- **Englische Originalzitate (Marc, 02.01.2027):** im Text mit `[[Z]]…[[/Z]]` markieren und `en-US-AndrewNeural` als 4. Argument angeben. Deutsche Zitate ohne Marker. Andrew hat in `aussprache.json` eine eigene leere Liste, damit die deutsche Liste das Englische nicht verfälscht.
- **Lautstärke:** `sprich.py` hebt juergen auf etwa -20 LUFS an (so laut wie die edge-tts-Stimmen).
- Auf Marcs Hetzner-Server nicht laufen lassen (2 Kerne, 4 GB RAM, dort laufen schon andere Apps).
