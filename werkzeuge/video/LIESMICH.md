# Video-Version einer Podcast-Folge (auf Anfrage)

Marc (30.11.2026): Zu einer Folge soll es auf Wunsch ein Video geben: Studio mit gezeichnetem Sprecher, Bauchbinden mit Inhalt und Quellen, Eilmeldungen im Laufband, Zitate mit Namen, Zahlen und Grafiken, im Stil „A, Klassisches Studio“. **Nur auf Anfrage**, nicht jede Nacht.

## Ablauf
**Ab 30.11.2026 (Marc): Zu jeder Podcast-Folge entsteht auch ein Video** (Folge um 5:30 und jeder von Marc angeforderte Zwischenstand, also jede Ausgabe mit Ton). Die Ausgabe um 0:00 hat keine Hörfassung und damit kein Video.

1. **Inhalt zusammenstellen** (`inhalt.json`, Format unten) aus dem Nachrichten-Archiv (Branch `nachrichten-archiv`, Tagesdatei). **Nur eintragen, was dort steht**: Wortlaut von Zitaten, Zahlen, Namen, Quellen. Nichts erfinden, nichts schätzen. Berechnete Werte (zum Beispiel „Übrige = 350 minus drei Parteien“) in der Quellenzeile als berechnet kennzeichnen.
2. **Video bauen:**
   ```
   python3 werkzeuge/video/video.py 2026-11-30-0530 --repo . --inhalt inhalt.json --woerter /tmp/woerter.json --cache /tmp/bild-cache --out folge-2026-11-30.mp4
   ```
   - Braucht `ffmpeg`, `python3` mit `numpy`, `pillow` und `faster-whisper`, Schrift DejaVu.
   - **Ton und Kapitel kommen aus der Folge** (`folgen/ID.m4a`, `ID.chapters.json`).
   - Ohne `--woerter` wird der Ton mit `transkript.py` (Spracherkennung, Modell „small“) in Wörter mit Zeitstempeln umgewandelt (ca. 2 Minuten, Modell-Download beim ersten Mal). Daran wird bestimmt, **wann jede Meldung im Ton beginnt**. Fehlt `faster-whisper`, werden die Zeitpunkte nach Textlänge geschätzt (ungenauer, im Prüfstatus sagen).
   - Dauer: etwa 6 Minuten für eine 10-Minuten-Folge. Ergebnis etwa 17 bis 20 MB, dazu `…quellen.txt`.
   **Entwurf als Ausschnitt (Wunsch von Marc, 30.11.2026):** Zum Abstimmen von Änderungen zuerst nur einen kurzen Abschnitt bauen, etwa 1 bis 2 Minuten, mit `--von 343 --bis 409` (Sekunden in der Folge, zum Beispiel ein Kapitel mit Grafik und Zitaten). Das dauert etwa eine halbe Minute, hat keinen Abspann und lässt Marc schnell Rückmeldung geben. Das ganze Video erst nach seiner Rückmeldung.
3. **Ansehen vor dem Senden:** mindestens 8 bis 10 Einzelbilder an verschiedenen Stellen (Kapitelanfänge, Zitate, Grafiken). Prüfen, ob Bild und Text zusammenpassen, nichts abgeschnitten ist und Zahlen mit dem Archiv übereinstimmen. Dauer mit `ffprobe` gegen den Ton prüfen.
4. **Video in die Podcast-App (Marc, 30.11.2026, Weg über den Zweig `video`):** Releases dürfen Cloud-Sitzungen nicht anlegen, deshalb liegen die Videos auf einem eigenen Zweig `video` desselben Repos (immer nur **ein** Commit, damit das Repo nicht wächst). Nach dem Bauen: `python3 -I werkzeuge/video/video_feed.py . VIDEO.mp4 FOLGEN_ID` (die Podcast-Folge muss vorher mit `podcast.py` in `folgen.json` stehen). Das Skript pusht den Zweig `video`, entfernt Videos älter als 30 Tage und schreibt `feed-video.xml` und `videos.json`; diese beiden danach auf **main** committen und pushen. Video-Feed für Apple Podcasts („Sendung per URL folgen“): `https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/feed-video.xml`. Für kleine Dateien (ca. 13 MB je 10-Minuten-Folge) mit `--fps 15 --crf 29` bauen.
5. **Zusätzlich** das Video wie bisher per `SendUserFile` an Marc schicken. **Nie Videos auf main committen** (die Git-Historie würde dauerhaft wachsen).
Im Prüfstatus ehrlich sagen, was geprüft wurde (nicht abgespielt, Ton nicht gehört, falls so).

**Laufband flüssig (Marc, 30.11.2026):** Das Laufband legt ffmpeg mit 30 Bildern pro Sekunde und genau 3 Pixeln Schritt über das Studiobild (das Studio selbst läuft mit 15 Bildern, jedes Bild wird doppelt geschrieben). Deshalb `--fps` nur 10, 15 oder 30. Bei einem Overlay in yuv420 würden ungerade Schritte abwechselnd 2 und 4 Pixel springen, darum steht im Filter `format=rgb`. Nicht ändern, ohne die Bildabstände (Schritte pro Bild) zu messen.

## Was das Video zeigt
- **Sprecher:** gezeichnete Figur, **als KI gekennzeichnet**. Der Mund folgt der Lautstärke der echten Stimme, dazu Blinzeln und leichte Kopfbewegung.
- **Bauchbinde** je Meldung: Titel, Inhalt (zwei Zeilen) und **Quellen** (die Medien, die darüber berichten). Sie wechselt mit der Meldung im Ton.
- **Laufband „Eilmeldungen“:** kurze Meldungen mit Inhalt und Quelle (Liste `eilmeldungen`).
- **Bildfläche** je Meldung genau **eine** Sache, passend zum gesprochenen Text: Zitat mit **Namen und Rolle**, Zahl, mehrere Zahlen, Balkendiagramm, Sitzverteilung, Liste, oder ein **Symbolbild**. **Gibt es nichts Passendes, bleibt die Fläche leer** (nie das Bild eines anderen Themas).
- **Abspann** mit Bildquellen, Autor und Lizenz.

## Format `inhalt.json`
```
{
 "folge": "2026-11-30-0530",
 "eilmeldungen": ["SPANIEN: PP 132, PSOE 116, Vox 52 Sitze (Tagesschau)", "…"],
 "kapitel": {
  "2": [                                   // Nummer des Kapitels in chapters.json, Meldungen in gesprochener Reihenfolge
   {"titel": "…", "inhalt": "…", "quellen": ["ORF", "RTÉ"],
    "anker": "Wörter, bei denen die Meldung im Ton beginnt",   // bei der ersten Meldung eines Kapitels weglassen
    "visual": { … }}                       // optional
  ]
 }
}
```
Arten für `visual` (Beispiele in `beispiel/inhalt-2026-11-30-0530.json`):
- `{"art": "zitat", "text": "…", "name": "…", "rolle": "…", "quelle": "…"}` (Zitat mit Namen; bei ungenanntem Urheber „Aus der Union“ und in `rolle` „ohne Namensnennung“)
- Bei **jeder** Grafik (zahl, zitat, balken, sitze) gibt es das Feld `"legende"`: **kleine Legende unten**, die Abkürzungen ausschreibt und Begriffe erklärt (Marc, 30.11.2026), zum Beispiel `"PP = Partido Popular (Volkspartei) · PSOE = … · Vox = rechtsextreme Partei"`. Immer setzen, wenn eine Abkürzung oder ein Fachbegriff vorkommt. Bei `balken` kann jede Zeile ein 5. Element haben (Zusatz unter dem Namen, zum Beispiel `"132 Sitze"`). Ausgeschriebene Namen aus dem Archiv übernehmen, sonst nur Allgemeinwissen und nicht raten.
- `{"art": "zahl", "zahl": "über 79 %", "text": "…", "quelle": "…"}`
- `{"art": "zahlen", "titel": "…", "zahlen": [["1.960", "Drohnen"], ["8", "Raketen"]], "quelle": "…"}`
- `{"art": "balken", "titel": "…", "daten": [["PP", 32.5, "32,5 %", "pp"], …], "quelle": "…"}` (Farben: `pp`, `psoe`, `vox`, sonst neutral)
- `{"art": "sitze", "titel": "…", "gesamt": 350, "mehrheit": 176, "partei": [["PSOE", 116, "psoe"], …], "koalition": ["PP", "Vox"], "quelle": "…"}`
- `{"art": "zeitleiste", "titel": "…", "ereignisse": [["2018", "…"], ["29.11.2026", "…"]], "legende": "…", "quelle": "…"}` (bis zu 6 Ereignisse, besonders für **Brennpunkt-Folgen**)
- `{"art": "liste", "titel": "…", "punkte": ["…", "…"], "quelle": "…"}`
- `{"art": "bild", "suche": ["Madrid skyline"]}` (englische Suchbegriffe; Karten als „X location map“)

Optional `"rubriken"` (Ausgaben außer 5:30): Beschriftung über der Bauchbinde je Vorsilbe des Kapiteltitels, zum Beispiel `{"Neu": "NEU SEIT 10:48 UHR", "Rückblick": "RÜCKBLICK 24 STUNDEN"}`. Ohne Angabe gilt wie bisher „Neu“ = NEU SEIT MITTERNACHT, „Mitternacht“ = AUSGABE VON MITTERNACHT, sonst HEUTE.

Der **Anker** sind 2 bis 4 Wörter aus dem gesprochenen Text (so wie sie in der Spracherkennung stehen, Eigennamen sind dort oft verstümmelt: lieber gewöhnliche Wörter nehmen). Das Werkzeug sucht sie unscharf im Kapitel. Das Terminal listet danach alle Meldungen mit Startzeit: **prüfen**, ob jede zur richtigen Stelle passt.

## Regeln für Bilder und Inhalt (nicht lockern)
- Bilder nur **frei lizenziert** von Wikimedia Commons (CC0, gemeinfrei, CC BY, CC BY-SA). Keine Agenturfotos (dpa, Reuters, AP, AFP).
- **Keine Kriegs-, Gewalt-, Zerstörungs- oder Opferfotos**, keine historischen oder satirischen Karten, keine Karten mit nichtlateinischer Beschriftung, keine KI-Bilder von echten Ereignissen. Dafür sorgt der Filter `SPERRE` in `bilder.py`. Wer ihn ändert, muss Marc fragen. Bei Konflikten nur Karten.
- Jedes Bild ist als „Symbolbild, nicht vom Ereignis“ gekennzeichnet. Der Sprecher ist als KI gekennzeichnet.
- **Zitate (Marc, 30.11.2026): genau so, wie es gesagt oder geschrieben wurde.** Wörtlich aus dem Archiv übernehmen (das Archiv wiederum wörtlich aus dem Artikel). **Auslassungen immer als `[...]`**, nie als „…“ oder „...“ (video.py warnt davor). Anführungszeichen in Titeln und Bauchbinden nur bei exaktem Wortlaut; sonst ohne Anführungszeichen umschreiben. Übersetzte Zitate als „(übersetzt)“ kennzeichnen. Immer Name, Rolle und Quelle. Siehe Abschnitt 6 in `docs/nachrichten-auftrag.md`.
- Zahlen und Quellen **nur aus dem Archiv**. Zitate wörtlich und mit Namen. Bei Meldungen mit ⚠️ im Archiv (nur Kurztext, nur Angaben einer Kriegspartei) das im Text sagen („nur Angaben der Kriegsparteien“).
- Anfragen an Wikimedia mit allgemeinem User-Agent, ohne persönliche Daten.

**Lange Listen (02.12.2026):** `liste` mit vielen Punkten (z. B. Überblick ohne Obergrenze) wird automatisch auf Seiten „(1/2)“ verteilt und über die Dauer des Abschnitts durchgeblättert, statt unten abgeschnitten zu werden. Alle Überblick-Punkte in `punkte` angeben, nicht auf 4 kürzen.

**Sammelblatt für Meldungen ohne Grafik (Marc, 02.12.2026):** Hat eine Meldung kein `visual` (oder es gab kein Bild), zeigt die Bildfläche jetzt automatisch **Titel und Aussage (`inhalt`)**. Aufeinanderfolgende Meldungen ohne `visual` im selben Kapitel stehen **gebündelt auf einem Blatt** (bis zu 4, ohne Wechsel alle 2 Sekunden); die gerade gesprochene ist hervorgehoben, nur bei mehr als 4 wird umgeblättert („Seite 1/2“). Deshalb in `inhalt` die eigentliche **Aussage in 1 bis 2 Sätzen** schreiben (nicht nur das Land), alles, was im Ton gesagt wird. Gilt automatisch, nichts extra eintragen.

**Listen blättern parallel zum Sprecher (Marc, 02.12.2026):** Der Seitenwechsel einer `liste` richtet sich nach dem gesprochenen Text, nicht gleichmäßig über die Dauer. `punkte` darf Text oder `{"text": "…", "anker": "Wörter im Ton"}` sein; ohne `anker` werden die ersten 4 Wörter des Punkts im Ton gesucht (`liste_zeiten`). **Schreibe die Punkte deshalb so, wie sie gesprochen werden**, oder setze `anker`. Findet sich nichts, wird nach Textlänge zwischen den Nachbarn verteilt. Im Terminal die Startzeiten der Punkte gegen den Ton prüfen. Die neue Seite erscheint, wenn der erste Punkt der Seite gesprochen wird; Punkte blenden ein, wenn sie dran sind.

## Marcs Geopolitik der Woche als Video (27.12.2026)
Eigener Video-Feed, getrennt von den Nachrichten: Videos auf dem Zweig `video-geopolitik` (ein Commit, 56 Tage), Feed `feed-video-geopolitik.xml`, Liste `videos-geopolitik.json` auf main.
1. Podcast-Folge zuerst mit `geopolitik_podcast.py` anlegen (Audio liegt in `folgen-geopolitik/`).
2. Video bauen: `python3 werkzeuge/video/video.py ID --repo . --folgen-ordner folgen-geopolitik --sendung "MARCS GEOPOLITIK" --inhalt inhalt.json --out video.mp4 …` (alles andere wie bei den Nachrichten, siehe oben).
3. Ins Feed legen: `python3 -I werkzeuge/video/video_feed_geopolitik.py . VIDEO.mp4 ID`, danach `feed-video-geopolitik.xml` und `videos-geopolitik.json` auf main committen und pushen (mp4 nie auf main).
Abo-Adresse: `https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/feed-video-geopolitik.xml`
