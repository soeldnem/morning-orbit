"""Usage: publish.py -> takes work/episode_timed.json and work/episode.mp3, updates docs/ (public feed) and page/ (private page).
       publish.py feed -> only rewrites the feed, after a new address in tools/site.txt."""
import json,os,shutil,glob,sys
from datetime import datetime,timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape as E,quoteattr as Q
URL=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'site.txt')).read().strip(); KEEP=14
stamp=lambda s:f'{int(s//60)}:{int(s%60):02d}'
def notes(ep):
    out=[]
    for s in ep['segments']:
        if s['topic'] in('intro','outro'): continue
        out.append(f"{stamp(s['start'])} {s['title']}. Source: "+'; '.join(f"{q['name']}, {q['date']}" for q in s['sources']))
    return '\n'.join(out)
def entry(ep,size): return {'id':ep['date'],'title':ep['title'],'seconds':round(ep['duration']),'bytes':size,'notes':notes(ep)}
def feed(items):
    x=[]
    for i in sorted(items,key=lambda i:i['id'],reverse=True):
        when=format_datetime(datetime.fromisoformat(i['id']+'T04:30').replace(tzinfo=timezone.utc)); u=f"{URL}audio/{i['id']}.mp3"
        x.append(f"<item><title>{E(i['title'])}</title><guid isPermaLink=\"false\">morning-orbit-{i['id']}</guid><pubDate>{when}</pubDate><enclosure url={Q(u)} length=\"{i['bytes']}\" type=\"audio/mpeg\"/><itunes:duration>{i['seconds']}</itunes:duration><itunes:explicit>false</itunes:explicit><description>{E(i['notes'])}</description></item>")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>Morning Orbit</title><link>{URL}</link><atom:link href="{URL}feed.xml" rel="self" type="application/rss+xml"/><language>en</language><description>The day's best stories from space, science, the markets and the economy. Written and voiced by AI.</description><itunes:author>Morning Orbit</itunes:author><itunes:image href="{URL}cover.jpg"/><itunes:category text="News"/><itunes:explicit>false</itunes:explicit><itunes:block>Yes</itunes:block><itunes:type>episodic</itunes:type>
{chr(10).join(x)}
</channel></rss>
"""
def main(root='.'):
    p=lambda *a:os.path.join(root,*a); ep=json.load(open(p('work','episode_timed.json'))); d=ep['date']; mp3=p('work','episode.mp3')
    os.makedirs(p('docs','audio'),exist_ok=True); shutil.copy(mp3,p('docs','audio',d+'.mp3'))
    f=p('docs','episodes.json'); items=json.load(open(f)) if os.path.exists(f) else []
    items=sorted([i for i in items if i['id']!=d]+[entry(ep,os.path.getsize(mp3))],key=lambda i:i['id'])[-KEEP:]
    json.dump(items,open(f,'w'),indent=1,ensure_ascii=False); open(p('docs','feed.xml'),'w').write(feed(items))
    for a in glob.glob(p('docs','audio','*.mp3')):
        if os.path.basename(a)[:-4] not in {i['id'] for i in items}: os.remove(a)
    shutil.rmtree(p('page','audio'),ignore_errors=True); os.makedirs(p('page','audio')); shutil.copy(mp3,p('page','audio',d+'.mp3'))
    small={k:ep[k] for k in('date','title','duration')}|{'changes':ep.get('changes',[]),'audio':f'audio/{d}.mp3','segments':[{k:s[k] for k in('id','topic','title','start','end','sources')} for s in ep['segments']]}
    json.dump(small,open(p('page','episode.json'),'w'),ensure_ascii=False)
    print('published',d,len(items),'episodes in the feed')
if __name__=='__main__':
    if sys.argv[1:]==['feed']: open('docs/feed.xml','w').write(feed(json.load(open('docs/episodes.json'))))
    else: main()
