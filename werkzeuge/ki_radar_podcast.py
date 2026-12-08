# ki_radar_podcast.py – eigener Podcast-Feed für den KI-Radar (getrennt von den Nachrichten).
#
# Marc, 08.12.2026: „Bitte vom Nachrichten-Podcast trennen, das KI-Update soll was Eigenes sein.“
# Darum hat der Radar eigene Dateien und berührt feed.xml / folgen.json der Nachrichten NICHT:
#   feed-ki-radar.xml     der Feed für die Podcast-App
#   ki-radar.json         Liste der Folgen
#   folgen-ki-radar/      Audio (.m4a) und Kapitel (.chapters.json)
#   cover-ki-radar.png    Titelbild
#
# Aufruf:
#   python3 -I werkzeuge/ki_radar_podcast.py REPO [AUDIO.m4a KAPITEL.json TITEL BESCHREIBUNG ID]
# Ohne Folge (nur REPO) wird der Feed nur neu geschrieben, z. B. um alte Folgen zu entfernen.

import sys, os, json, shutil, subprocess, datetime, html, re
from email.utils import format_datetime
from zoneinfo import ZoneInfo

BASE = 'https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/'
ORDNER = 'folgen-ki-radar'     # eigener Ordner, damit nichts mit den Nachrichten-Folgen vermischt wird
LISTE = 'ki-radar.json'
FEED = 'feed-ki-radar.xml'
AUFBEWAHREN_TAGE = 60          # zweimal pro Woche -> etwa 17 Folgen im Feed
TZ = ZoneInfo('Europe/Berlin')

R = sys.argv[1]
os.makedirs(f'{R}/{ORDNER}', exist_ok=True)
pfad_liste = f'{R}/{LISTE}'
L = json.load(open(pfad_liste, encoding='utf-8')) if os.path.exists(pfad_liste) else []

# 1. Neue Folge hinzufügen (falls angegeben)
if len(sys.argv) > 2:
    audio, kap, titel, beschr, fid = sys.argv[2:7]
    shutil.copy(audio, f'{R}/{ORDNER}/{fid}.m4a')
    shutil.copy(kap, f'{R}/{ORDNER}/{fid}.chapters.json')
    # Dauer in Sekunden mit ffprobe auslesen (braucht die Podcast-App)
    dauer = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                           '-of', 'csv=p=0', audio]))
    L = [x for x in L if x['id'] != fid] + [dict(
        id=fid, titel=titel, beschreibung=beschr, dauer=int(dauer),
        groesse=os.path.getsize(audio), datum=datetime.datetime.now(TZ).isoformat(timespec='seconds'))]

# 2. Alte Folgen löschen (Speicherplatz im Repo sparen)
grenze = datetime.datetime.now(TZ) - datetime.timedelta(days=AUFBEWAHREN_TAGE)
for x in [x for x in L if datetime.datetime.fromisoformat(x['datum']) < grenze]:
    for f in (f"{R}/{ORDNER}/{x['id']}.m4a", f"{R}/{ORDNER}/{x['id']}.chapters.json"):
        if os.path.exists(f):
            os.remove(f)
L = [x for x in L if datetime.datetime.fromisoformat(x['datum']) >= grenze]
L.sort(key=lambda x: x['datum'], reverse=True)          # neueste zuerst
json.dump(L, open(pfad_liste, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

e = html.escape


def zeitmarke(sek):
    """Sekunden -> 'MM:SS' oder 'HH:MM:SS' für die Kapitelliste in der Beschreibung."""
    sek = int(sek)
    return f"{sek//3600:02d}:{sek%3600//60:02d}:{sek%60:02d}" if sek >= 3600 else f"{sek//60:02d}:{sek%60:02d}"


def kapitel(x):
    """Liest die Kapitel einer Folge. Apple Podcasts erkennt Zeitmarken in der Beschreibung als Kapitel."""
    f = f"{R}/{ORDNER}/{x['id']}.chapters.json"
    if not os.path.exists(f):
        return []
    return [(zeitmarke(c['startTime']), re.sub(r'^\d+\.\s*', '', c['title']))
            for c in json.load(open(f, encoding='utf-8')).get('chapters', [])]


def text(x):
    k = kapitel(x)
    return x['beschreibung'] + ('\n\nKapitel:\n' + '\n'.join(f"{t} {n}" for t, n in k) if k else '')


# 3. Feed schreiben (gleicher Aufbau wie der Nachrichten-Feed, aber eigener Titel und eigenes Bild)
items = ''.join(f"""
  <item>
   <title>{e(x['titel'])}</title>
   <description>{e(text(x))}</description>
   <guid isPermaLink="false">ki-radar-{x['id']}</guid>
   <pubDate>{format_datetime(datetime.datetime.fromisoformat(x['datum']))}</pubDate>
   <enclosure url="{BASE}{ORDNER}/{x['id']}.m4a" length="{x['groesse']}" type="audio/x-m4a"/>
   <itunes:duration>{x['dauer']}</itunes:duration>
   <podcast:chapters url="{BASE}{ORDNER}/{x['id']}.chapters.json" type="application/json+chapters"/>
  </item>""" for x in L)

feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>Marcs KI-Radar</title>
  <link>{BASE}</link>
  <atom:link href="{BASE}{FEED}" rel="self" type="application/rss+xml"/>
  <language>de</language>
  <description>Zweimal pro Woche: Neues zu Claude und KI, Ideen aus der Community und was sich in Marcs Setup verbessern lässt. Zusammengestellt von Claude (entwickelt von Anthropic). Computerstimme.</description>
  <itunes:author>Claude für Marc</itunes:author>
  <itunes:image href="{BASE}cover-ki-radar.png"/>
  <itunes:explicit>false</itunes:explicit>
  <itunes:block>Yes</itunes:block>
  <itunes:category text="Technology"/>{items}
 </channel>
</rss>
"""
open(f'{R}/{FEED}', 'w', encoding='utf-8').write(feed)
print(len(L), 'Folgen im KI-Radar-Feed')
