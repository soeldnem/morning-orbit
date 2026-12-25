"""Free news and data sources, straight from the publisher, no key needed.
  news.py fetch            read all feeds in tools/feeds.txt -> work/news.json and a digest on screen
  news.py read 12 [40 ..]  full text of digest items, as far as the feed carries it
  news.py page https://..  text of one article page, fresh from the site
  news.py price            FTSE All-World fund VWCE: value and change per day
  news.py ecb              ECB deposit rate
  news.py paper "doi or title"   original publication date of a study (Crossref)
Sites whose robots.txt turns AI tools away are skipped. Texts stay in work/ and are never committed."""
import sys,os,re,json,html,time,urllib.request,urllib.error,urllib.parse,urllib.robotparser,xml.etree.ElementTree as ET,concurrent.futures as cf
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
UA='morning-orbit/1.0 (news podcast)'
AGENTS=['ClaudeBot','Claude-User','Claude-Web','anthropic-ai','morning-orbit']
BLOCKED=('theguardian.com','tagesschau.de','newscientist.com','nytimes.com','bbc.co.uk','bbc.com')   # terms or access rules against AI use
HERE=os.path.dirname(os.path.abspath(__file__))
def get(u,timeout=25,tries=2):
    for n in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'*/*'}),timeout=timeout).read()
        except Exception:
            if n==tries-1: raise
            time.sleep(3)
def refused(robots,url):
    """True if robots.txt bars AI assistants from this url, by agent name or by a content signal"""
    r=urllib.robotparser.RobotFileParser(); r.parse(robots.splitlines())
    named={a.lower() for a in re.findall(r'(?im)^\s*user-agent:\s*(\S+)',robots)}
    if any(not r.can_fetch(a,url) for a in AGENTS if a.lower() in named) or not r.can_fetch('morning-orbit',url): return True
    return bool(re.search(r'(?im)^\s*content-signal:.*ai-input\s*=\s*no',robots))
def allowed(url):
    p=urllib.parse.urlsplit(url)
    if any(p.netloc.endswith(b) for b in BLOCKED): return False
    try: t=get(f'{p.scheme}://{p.netloc}/robots.txt',10,1).decode('utf8','replace')
    except urllib.error.HTTPError as e: return e.code in(404,410)   # no rules published; anything else counts as a no
    return not refused(t,url)
def text(h):
    h=re.sub(r'(?is)<(script|style|figure|noscript).*?</\1>',' ',h or ''); h=re.sub(r'(?i)<(/p|br|/li|/h\d)[^>]*>','\n',h)
    h=html.unescape(html.unescape(re.sub(r'<[^>]+>','',h))); return re.sub(r'\n\s*\n+','\n',re.sub(r'[ \t\xa0]+',' ',h)).strip()
def when(s):
    if not s: return None
    s=s.strip()
    try: d=parsedate_to_datetime(s)
    except Exception:
        try: d=datetime.fromisoformat(s.replace('Z','+00:00'))
        except Exception: return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
def parse(raw):
    """RSS, RDF, Atom or the Spaceflight News API -> [{title,url,date,text}]"""
    if raw.lstrip()[:1]==b'{':
        return [{'title':a['title'],'url':a['url'],'date':when(a['published_at']),'text':text(a['summary']),'via':a['news_site']} for a in json.loads(raw)['results']]
    out=[]
    for e in ET.fromstring(raw.lstrip()).iter():
        if e.tag.split('}')[-1] not in('item','entry'): continue
        f={}; link=''
        for c in e:
            k=c.tag.split('}')[-1]; v=''.join(c.itertext()).strip()
            if k=='link': link=link or v or (c.get('href') if c.get('rel','alternate')=='alternate' else '') or ''
            elif v and len(v)>len(f.get(k,'')): f[k]=v
        body=max((f.get(k,'') for k in('encoded','content','description','summary')),key=len)
        out.append({'title':text(f.get('title','')),'url':link,'date':when(f.get('pubDate') or f.get('published') or f.get('date') or f.get('updated')),'text':text(body)})
    return out
def feeds(path=None):
    for l in open(path or os.path.join(HERE,'feeds.txt')):
        if l.strip() and l[0]!='#': g,n,h,u=l.split(None,3); yield g,n,int(h),u.strip()
def select(items,hours,now):
    return [i for i in items if i['date'] and timedelta(0)<=now-i['date']+timedelta(hours=1)<=timedelta(hours=hours+1) and i['title']]
def one(f):
    g,n,h,u=f
    try:
        if not allowed(u): return f,[],'skipped, access rules say no or could not be read'
        a=parse(get(u)); s=select(a,h,datetime.now(timezone.utc))
        return f,s,f'{len(s)} of {len(a)}'
    except Exception as x: return f,[],'FAILED '+str(x)[:70]
def fetch():
    with cf.ThreadPoolExecutor(8) as p: res=list(p.map(one,feeds()))
    seen=set();out=[]
    for (g,n,h,u),s,st in res:
        print(f'# {n}: {st}')
        for i in sorted(s,key=lambda i:i['date'],reverse=True):
            k=re.sub(r'\W+','',i['title'].lower())[:60]
            if k in seen: continue
            seen.add(k); out.append({'n':len(out)+1,'group':g,'source':n,'title':i['title'],'url':i['url'],'date':i['date'].astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M'),'words':len(i['text'].split()),'text':i['text'],'via':i.get('via','')})
    os.makedirs('work',exist_ok=True); json.dump(out,open('work/news.json','w'),ensure_ascii=False)
    for g in('space','science','economy'):
        print(f'\n## {g}')
        for i in out:
            if i['group']==g: print(f"{i['n']}. [{i['source']}{' / '+i['via'] if i['via'] else ''}, {i['date']}, {i['words']} words] {i['title']}: {' '.join(i['text'].split()[:22])}")
    bad=[n for (g,n,h,u),s,st in res if st.startswith('FAILED')]
    print(f"\n{len(out)} items, {sum(i['words']>=200 for i in out)} with full text. Failed: {', '.join(bad) or 'none'}")
def article(h):
    m=re.search(r'(?is)<article.*?</article>',h) or re.search(r'(?is)<main.*?</main>',h); h=m.group() if m else h
    return '\n'.join(t for t in(text(p) for p in re.findall(r'(?is)<(?:p|h2|h3|li)[ >].*?</(?:p|h2|h3|li)>',re.sub(r'(?is)<(script|style|nav|footer|aside|form).*?</\1>',' ',h))) if len(t.split())>5)
def page(u):
    if not u.startswith('https://') or not allowed(u): sys.exit('SKIPPED: this site does not want AI tools, use another source')
    h=get(u).decode('utf8','replace'); d=re.search(r'"datePublished"\s*:\s*"([^"]+)"|article:published_time"\s+content="([^"]+)"',h)
    print('published',(d and (d.group(1) or d.group(2))) or 'unknown','| DOIs on the page:',', '.join(sorted({x.rstrip('.') for x in re.findall(r'10\.\d{4,9}/[\w.()/:;-]+',h)})[:5]) or 'none'); print(article(h)[:12000])
def table(page):
    """history table of the fund page -> [(date, NAV usd, price eur)], newest first"""
    M={m:i+1 for i,m in enumerate(['Jan','Feb','März','Apr','Mai','Juni','Juli','Aug','Sept','Okt','Nov','Dez'])}
    t=re.sub(r'\s+',' ',re.sub(r'(?s)<script.*?</script>','',page)); t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t))); t=t[t.find('Marktpreis (EUR)'):]
    f=lambda x:float(x.replace('.','').replace(',','.'))
    return [(f'{y}-{M[m]:02d}-{int(d):02d}',f(a),f(b)) for d,m,y,a,b in re.findall(r'(\d+)\. (\w+)\.? (\d{4}) ([\d.,]+) \$ ([\d.,]+) €',t) if m in M]
def changes(r): return [(a[0],a[1],round((a[1]/b[1]-1)*100,2),a[2],round((a[2]/b[2]-1)*100,2)) for a,b in zip(r,r[1:])]
VWCE='https://global.vanguard.com/de-de/investment-products/etf/equities/9679/ftse-all-world-ucits-etf-usd-accumulating'
def price():
    r=changes(table(get(VWCE).decode('utf8','replace')))
    if not r: sys.exit('FAILED: no price table found on '+VWCE)
    print('Source:',VWCE,'\ndate        value USD  change   price EUR (Xetra)  change')
    for x in r[:6]: print(f'{x[0]}  {x[1]:9.2f}  {x[2]:+.2f}%  {x[3]:9.2f}          {x[4]:+.2f}%')
    print('The USD value covers the full US session and exists on days when Xetra is closed. The EUR price is the Xetra close and includes the exchange rate.')
def ecb():
    l=get('https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV?lastNObservations=1&format=csvdata').decode().splitlines(); r=dict(zip(l[0].split(','),l[1].split(',')))
    print(f"ECB deposit rate {r['OBS_VALUE']}% on {r['TIME_PERIOD']}")
def day(p): p=(p or {}).get('date-parts',[[None]])[0]; return '-'.join(f'{x:02d}' for x in p) if p and p[0] else ''
def paper(q):
    doi=re.search(r'10\.\d{4,9}/\S+',q); b='https://api.crossref.org/works'
    W=[json.loads(get(f"{b}/{urllib.parse.quote(doi.group().rstrip('.,)'))}"))['message']] if doi else json.loads(get(f"{b}?rows=4&query.bibliographic={urllib.parse.quote(q)}"))['message']['items']
    for w in W: print(f"{day(w.get('published-online')) or day(w.get('published')) or '?'} | {(w.get('container-title') or [w.get('type','')])[0]} | {(w.get('title') or ['?'])[0][:140]} | https://doi.org/{w['DOI']}")
    if not doi: print('Matched by words: make sure the title is really the study you mean.')
if __name__=='__main__':
    a=sys.argv[1:] or ['']
    if a[0]=='fetch': fetch()
    elif a[0]=='read':
        D={i['n']:i for i in json.load(open('work/news.json'))}
        for n in a[1:]: i=D[int(n)]; print(f"=== {n}. {i['title']}\n{i['source']} {i['via']} {i['date']} {i['url']}\n{i['text']}\n")
    elif a[0]=='page': page(a[1])
    elif a[0]=='price': price()
    elif a[0]=='ecb': ecb()
    elif a[0]=='paper': paper(' '.join(a[1:]))
    else: print(__doc__)
