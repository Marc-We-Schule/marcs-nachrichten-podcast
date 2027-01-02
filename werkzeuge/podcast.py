# Nutzung: python3 -I podcast.py REPO [AUDIODATEI KAPITEL.json TITEL BESCHREIBUNG ID [QUELLEN]]
# QUELLEN (optional): Zeilen getrennt durch '|', zum Beispiel 'Deutschland: Tagesschau, Spiegel|Großbritannien: BBC'.
# Ohne QUELLEN kann quellen_aus_archiv.py die Quellen später aus dem Archiv eintragen.
# Fügt optional eine Folge hinzu (folgen/ID.m4a, Kapitel als JSON), löscht Folgen älter als 30 Tage
# aus dem Feed und Ordner, schreibt feed.xml neu (index.html ist eine feste Seite, siehe oben).
import sys, os, json, shutil, subprocess, datetime, html
from email.utils import format_datetime
from zoneinfo import ZoneInfo
BASE='https://raw.githubusercontent.com/Marc-We-Schule/marcs-nachrichten-podcast/main/'
R=sys.argv[1]; os.makedirs(R+'/folgen',exist_ok=True)
lp=R+'/folgen.json'; L=json.load(open(lp,encoding='utf-8')) if os.path.exists(lp) else []
TZ=ZoneInfo('Europe/Berlin')
if len(sys.argv)>2:
    audio,kap,titel,beschr,fid=sys.argv[2:7]
    quellen=[q.strip() for q in sys.argv[7].split('|') if q.strip()] if len(sys.argv)>7 else []  # optionale Quellenzeilen
    shutil.copy(audio,f'{R}/folgen/{fid}.m4a')
    shutil.copy(kap,f'{R}/folgen/{fid}.chapters.json')
    dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',audio]))
    L=[x for x in L if x['id']!=fid]+[dict(id=fid,titel=titel,beschreibung=beschr,dauer=int(dur),groesse=os.path.getsize(audio),datum=datetime.datetime.now(TZ).isoformat(timespec='seconds'),**({'quellen':quellen} if quellen else {}))]
grenze=datetime.datetime.now(TZ)-datetime.timedelta(days=30)
for x in [x for x in L if datetime.datetime.fromisoformat(x['datum'])<grenze]:
    for f in (f"{R}/folgen/{x['id']}.m4a",f"{R}/folgen/{x['id']}.chapters.json"):
        if os.path.exists(f): os.remove(f)
L=[x for x in L if datetime.datetime.fromisoformat(x['datum'])>=grenze]
L.sort(key=lambda x:x['datum'],reverse=True)
json.dump(L,open(lp,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
e=html.escape
import re
def zm(sek):
    sek=int(sek); return f"{sek//3600:02d}:{sek%3600//60:02d}:{sek%60:02d}" if sek>=3600 else f"{sek//60:02d}:{sek%60:02d}"
def kapitel(x):
    # Zeitmarken in der Beschreibung: Apple Podcasts erkennt sie als Kapitel ("Episode Notes"-Kapitel)
    f=f"{R}/folgen/{x['id']}.chapters.json"
    if not os.path.exists(f): return []
    return [(zm(c['startTime']),re.sub(r'^\d+\.\s*','',c['title'])) for c in json.load(open(f,encoding='utf-8')).get('chapters',[])]
def quellenblock(x):
    # Quellen der Ausgabe (Medien, aus denen berichtet wurde); fehlt das Feld, bleibt die Beschreibung wie bisher
    return x.get('quellen') or []
# Feedback-Seite (privates Artefakt von Marc, Wunsch 02.01.2027: Link in jeder Beschreibung). Fremde können sie nicht öffnen.
FEEDBACK_URL='https://claude.ai/artifact/KqWjzxD1whRv1jTb5rPmcF'
def linkblock(x):
    # Zeilen am Ende der Beschreibung: Archiv-Eintrag der Ausgabe (nur für Marc lesbar, Feld "archiv", falls vorhanden) und Feedback-Seite
    z=[]
    if x.get('archiv'): z.append('Archiv-Eintrag dieser Ausgabe (nur für Marc): '+x['archiv'])
    z.append('Feedback und Fragen: '+FEEDBACK_URL)
    return z
def text(x):
    k=kapitel(x); q=quellenblock(x)
    return x['beschreibung']+('\n\nKapitel:\n'+'\n'.join(f"{t} {n}" for t,n in k) if k else '')+('\n\nQuellen dieser Ausgabe:\n'+'\n'.join(q) if q else '')+'\n\n'+'\n'.join(linkblock(x))
def html_text(x):
    k=kapitel(x); q=quellenblock(x)
    return '<p>'+e(x['beschreibung'])+'</p>'+('<p>Kapitel:<br>'+'<br>'.join(f"{t} {e(n)}" for t,n in k)+'</p>' if k else '')+('<p>Quellen dieser Ausgabe:<br>'+'<br>'.join(e(z) for z in q)+'</p>' if q else '')+'<p>'+'<br>'.join(e(z.split(': ',1)[0])+': <a href="'+e(z.split(': ',1)[1])+'">'+e(z.split(': ',1)[1])+'</a>' for z in linkblock(x))+'</p>'
items=''.join(f"""
  <item>
   <title>{e(x['titel'])}</title>
   <description>{e(text(x))}</description>
   <content:encoded><![CDATA[{html_text(x)}]]></content:encoded>
   <guid isPermaLink="false">marcs-nachrichten-{x['id']}</guid>
   <pubDate>{format_datetime(datetime.datetime.fromisoformat(x['datum']))}</pubDate>
   <enclosure url="{BASE}folgen/{x['id']}.m4a" length="{x['groesse']}" type="audio/x-m4a"/>
   <itunes:duration>{x['dauer']}</itunes:duration>
   <podcast:chapters url="{BASE}folgen/{x['id']}.chapters.json" type="application/json+chapters"/>
  </item>""" for x in L)
feed=f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
 <channel>
  <title>Marcs Nachrichten</title>
  <link>{BASE}</link>
  <atom:link href="{BASE}feed.xml" rel="self" type="application/rss+xml"/>
  <language>de</language>
  <description>Tägliche Nachrichten aus Deutschland, Europa und der Welt, zusammengestellt von Claude (entwickelt von Anthropic) aus vielen Quellen. Computerstimme.</description>
  <itunes:author>Claude für Marc</itunes:author>
  <itunes:image href="{BASE}cover.png"/>
  <itunes:explicit>false</itunes:explicit>
  <itunes:block>Yes</itunes:block>
  <itunes:category text="News"/>{items}
 </channel>
</rss>
"""
open(R+'/feed.xml','w',encoding='utf-8').write(feed)
# index.html (Webseite mit Audio/Video-Auswahl) liegt im Repo-Hauptordner und lädt folgen.json und videos.json selbst; nicht mehr überschreiben.
open(R+'/robots.txt','w').write('User-agent: *\nDisallow: /\n')
open(R+'/.nojekyll','w').write('')
print(len(L),'Folgen im Feed')
