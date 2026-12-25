"""Editorial gate. Usage: check.py episode.json ledger.json  -> exit 1 and a list of problems."""
import json,re,sys
from datetime import date
sys.path.insert(0,__file__.rsplit('/',1)[0])
from learn import BASE,SCIENCE
BANNED=r"\b(DAX|Dow Jones|S&P|S and P|Nasdaq|STOXX|FTSE 100|CAC|Nikkei|Bitcoin)\b"
nums=lambda t:{n.replace(',','').rstrip('.') for n in re.findall(r"\d[\d,]*(?:\.\d+)?",t)}
def problems(ep,ledger=None):
    p=[];S=ep['segments'];body=[s for s in S if s['topic'] not in('intro','outro')]
    if not S or S[0]['topic']!='intro' or S[-1]['topic']!='outro': p.append('first segment must be intro, last must be outro')
    ids=[s['id'] for s in S]
    if len(set(ids))!=len(ids): p.append('segment ids are not unique')
    if any(not re.fullmatch(r'[a-z0-9-]+',i) for i in ids): p.append('segment ids: only a-z, 0-9 and -')
    words=sum(len(s['text'].split()) for s in S)
    if not 780<=words<=1200: p.append(f'{words} words in total, wanted 780 to 1200 (about 5 to 8 minutes)')
    if len({s['topic'] for s in body}&set(SCIENCE))<4: p.append('fewer than four different sciences')
    if not any(s['topic']=='space' for s in body): p.append('no space story')
    if not any(s['topic']=='economy' for s in body): p.append('no economy story, it belongs in every episode')
    for s in body:
        n=s['id']
        if s['topic'] not in BASE: p.append(f"{n}: unknown topic {s['topic']}")
        w=len(s['text'].split())
        if s['topic']=='economy' and w>115: p.append(f'{n}: {w} words, economy is limited to 115')
        if s['topic']=='markets' and w>150: p.append(f'{n}: {w} words, markets is limited to 150')
        if not s.get('sources'): p.append(f'{n}: no source')
        for q in s.get('sources',[]):
            if not str(q.get('url','')).startswith('https://') or not q.get('name') or not q.get('date'): p.append(f'{n}: source needs name, date and https url')
        miss=nums(s['text'])-nums(' '.join(s.get('facts',[])))
        if miss: p.append(f"{n}: numbers without a matching fact: {', '.join(sorted(miss))}")
        if s['topic'] in SCIENCE and s.get('published'):
            age=(date.fromisoformat(ep['date'])-date.fromisoformat(s['published'])).days
            if age>14 and not s.get('age_said'): p.append(f'{n}: published {age} days ago, say so in the text and set age_said')
        elif s['topic'] in SCIENCE: p.append(f'{n}: original publication date missing')
        old=[x for x in (ledger or {}).get('stories',[]) if x['key']==s.get('key') and x['date']!=ep['date']]
        if not s.get('key'): p.append(f'{n}: story key missing')
        if old and not s.get('followup'): p.append(f"{n}: already covered on {old[-1]['date']}, needs real news and followup: true")
    for s in S:
        b=re.search(BANNED,s['text']+' '+s['title'])
        if b: p.append(f"{s['id']}: '{b.group()}' must not appear")
    return p
if __name__=='__main__':
    r=problems(json.load(open(sys.argv[1])),json.load(open(sys.argv[2])) if len(sys.argv)>2 else None)
    print('\n'.join('PROBLEM '+x for x in r) or 'check ok'); sys.exit(bool(r))
