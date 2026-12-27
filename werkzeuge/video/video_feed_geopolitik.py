#!/usr/bin/env python3
"""Video-Feed für „Marcs Geopolitik der Woche“ (getrennt vom Nachrichten-Video-Feed; gleiche Technik wie video_feed.py).
Videos liegen auf dem eigenen Zweig 'video-geopolitik', Feed 'feed-video-geopolitik.xml' und Liste 'videos-geopolitik.json' auf main; Aufbewahrung 56 Tage.
Aufruf:  python3 -I video_feed_geopolitik.py REPO VIDEO.mp4 FOLGEN_ID  (Folge muss vorher in geopolitik.json stehen)

Ursprünglicher Text (Nachrichten): Video-Feed für die Podcast-App. Die Videos liegen auf dem Zweig 'video' (immer nur ein einziger Commit, damit das Repo nicht wächst),
der Feed 'feed-video-geopolitik.xml' und die Liste 'videos-geopolitik.json' liegen auf main.

Aufruf:  python3 -I video_feed.py REPO VIDEO.mp4 FOLGEN_ID     (Video hinzufügen, Videos älter als 14 Tage entfernen)
         python3 -I video_feed.py REPO - -                      (nur aufräumen und Feed neu schreiben)
REPO ist der Ordner mit dem Podcast-Repository (main). Danach feed-video-geopolitik.xml und videos-geopolitik.json auf main committen und pushen.
Der Zweig 'video' wird von diesem Skript selbst gepusht (Force-Push eines Einzelcommits)."""
import datetime, html, json, os, shutil, subprocess, sys, tempfile
from email.utils import format_datetime
from zoneinfo import ZoneInfo

URL = "https://github.com/Marc-We-Schule/marcs-nachrichten-podcast"
RAW = "https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/"
TZ = ZoneInfo("Europe/Berlin")
R, VIDEO, FID = sys.argv[1], sys.argv[2], sys.argv[3]

def git(wd, *a, check=True):
    return subprocess.run(["git", "-C", wd, "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", *a], check=check, capture_output=True, text=True)

folgen = {x["id"]: x for x in json.load(open(R + "/geopolitik.json", encoding="utf-8"))}
vp = R + "/videos-geopolitik.json"
V = json.load(open(vp, encoding="utf-8")) if os.path.exists(vp) else []
if VIDEO != "-":
    if FID not in folgen: sys.exit(f"Folge {FID} steht nicht in geopolitik.json (erst die Podcast-Folge anlegen)")
    f = folgen[FID]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VIDEO]))
    V = [x for x in V if x["id"] != FID] + [dict(id=FID, titel=f["titel"], beschreibung=f["beschreibung"], dauer=int(dur), groesse=os.path.getsize(VIDEO), datum=f["datum"])]
grenze = datetime.datetime.now(TZ) - datetime.timedelta(days=56)
V = [x for x in V if datetime.datetime.fromisoformat(x["datum"]) >= grenze]
V.sort(key=lambda x: x["datum"], reverse=True)
behalten = {x["id"] for x in V}

# --- Zweig 'video': nur die aktuellen Videos, immer ein einziger Commit ---
wd = tempfile.mkdtemp(prefix="video-zweig-")
if git(wd, "--version").returncode == 0 and subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "video-geopolitik", "--single-branch", URL, wd + "/k"], capture_output=True).returncode == 0:
    shutil.rmtree(wd + "/k/.git"); os.makedirs(wd + "/neu/videos", exist_ok=True)
    for fn in os.listdir(wd + "/k/videos") if os.path.isdir(wd + "/k/videos") else []: shutil.move(f"{wd}/k/videos/{fn}", f"{wd}/neu/videos/{fn}")
else:
    # Schutz: Nur neu anlegen, wenn es den Zweig wirklich noch nicht gibt. Bei einem Netzfehler abbrechen,
    # sonst würde der Force-Push die vorhandenen Videos löschen.
    r = subprocess.run(["git", "ls-remote", "--heads", URL, "video-geopolitik"], capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.strip(): sys.exit("Zweig 'video-geopolitik' ließ sich nicht laden, Abbruch (nichts verändert): " + r.stderr[-200:])
    os.makedirs(wd + "/neu/videos", exist_ok=True)                 # Zweig gibt es noch nicht
subprocess.run(["git", "init", "-q", wd + "/neu"], check=True)
for fn in os.listdir(wd + "/neu/videos"):
    if fn.endswith(".mp4") and fn[:-4] not in behalten: os.remove(f"{wd}/neu/videos/{fn}")
if VIDEO != "-": shutil.copy(VIDEO, f"{wd}/neu/videos/{FID}.mp4")
open(wd + "/neu/README.md", "w").write("Videos zu Marcs Geopolitik der Woche. Dieser Zweig hat immer nur einen Commit (alte Videos werden entfernt). Feed: feed-video-geopolitik.xml auf main.\n")
n = wd + "/neu"; git(n, "checkout", "-q", "-b", "video-geopolitik"); git(n, "add", "-A"); git(n, "commit", "-q", "-m", "Videos " + datetime.datetime.now(TZ).strftime("%Y-%m-%d %H:%M"))
git(n, "remote", "add", "origin", URL)
for versuch in range(4):
    r = git(n, "-c", "push.negotiate=true", "push", "-q", "--force", "origin", "video-geopolitik:video-geopolitik", check=False)
    if r.returncode == 0: break
    import time; time.sleep(2 ** (versuch + 1))
else: sys.exit("Push des Zweigs 'video-geopolitik' fehlgeschlagen: " + r.stderr[-300:])
shutil.rmtree(wd, ignore_errors=True)

# --- Feed und Liste auf main ---
json.dump(V, open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
e = html.escape
items = "".join(f"""
  <item>
   <title>{e(x['titel'])} (Video)</title>
   <description>{e(x['beschreibung'])}</description>
   <guid isPermaLink="false">marcs-geopolitik-video-{x['id']}</guid>
   <pubDate>{format_datetime(datetime.datetime.fromisoformat(x['datum']))}</pubDate>
   <enclosure url="{RAW}video-geopolitik/videos/{x['id']}.mp4" length="{x['groesse']}" type="video/mp4"/>
   <itunes:duration>{x['dauer']}</itunes:duration>
   <podcast:chapters url="{RAW}main/folgen-geopolitik/{x['id']}.chapters.json" type="application/json+chapters"/>
  </item>""" for x in V)
open(R + "/feed-video-geopolitik.xml", "w", encoding="utf-8").write(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>Marcs Geopolitik der Woche (Video)</title>
  <link>{RAW}main/</link>
  <atom:link href="{RAW}main/feed-video-geopolitik.xml" rel="self" type="application/rss+xml"/>
  <language>de</language>
  <description>Marcs Geopolitik der Woche als Video: Studio mit gezeichnetem KI-Sprecher, Quellen, Zitate und Grafiken. Zusammengestellt von Claude (entwickelt von Anthropic). Computerstimme.</description>
  <itunes:author>Claude für Marc</itunes:author>
  <itunes:image href="{RAW}main/cover-geopolitik.png"/>
  <itunes:explicit>false</itunes:explicit>
  <itunes:block>Yes</itunes:block>
  <itunes:category text="News"/>{items}
 </channel>
</rss>
""")
print(len(V), "Videos im Feed")
