"""Turns interests and feedback into a choice of stories. Interests, not quotas: no topic has to appear.
1. Written rules always win.  2. Votes shift interest and airtime per topic, fade with a 30-day half-life, are capped at +-50 %.
3. One place goes to a science not heard lately, if it has a good story."""
from datetime import date
BASE={'markets':60,'economy':45,'space':55,'physics':45,'neuroscience':30,'medicine':30,'earth':30,'biology':30,'chemistry':30,'archaeology':30,'maths':30,'technology':30}
# seconds for one story above, how much a topic interests the listener below
INTEREST={'space':1.5,'markets':1.2,'economy':1,'technology':.7}
SCIENCE=['physics','neuroscience','medicine','earth','biology','chemistry','archaeology','maths']
INTEREST={t:INTEREST.get(t,1.2) for t in BASE}
def weights(votes,today,half_life=30,cap=.5,prior=3):
    out={}
    for t in BASE:
        up=down=0
        for v in votes:
            if v['topic']!=t or not v['vote']: continue
            w=.5**((today-date.fromisoformat(v['date'])).days/half_life)
            if v['vote']>0: up+=w
            else: down+=w
        out[t]=1+cap*(up-down)/(up+down+prior)   # prior: a single vote moves little
    return out
def plan(votes,rules,heard,today):
    """What the listener cares about, as a guide and not as a quota.
    heard: {topic: last date on air}. rules: [{'topic':..,'action':'drop'|'always'|'seconds','value':..}]
    Returns interest per topic, seconds for one story, topics a rule always wants, and the surprise topic."""
    if isinstance(today,str): today=date.fromisoformat(today)
    w=weights(votes,today); drop={r['topic'] for r in rules if r['action']=='drop'}
    topics=[t for t in BASE if t not in drop]
    secs={t:round(BASE[t]*w[t]) for t in topics}
    for r in rules:
        if r['action']=='seconds' and r['topic'] in secs: secs[r['topic']]=r['value']
    sci=[t for t in SCIENCE if t in secs]
    rest=lambda t:(today-date.fromisoformat(heard[t])).days if t in heard else 99
    return {'interest':{t:round(INTEREST[t]*w[t],2) for t in topics},'seconds':secs,
        'always':[r['topic'] for r in rules if r['action']=='always' and r['topic'] in secs],
        'surprise':max(sci,key=lambda t:(rest(t),-SCIENCE.index(t))) if sci else None}
def pick(candidates,plan,most=8,good=3,same=.75,per_topic=3):
    """candidates: [{'key':..,'topic':..,'score':1 to 5}], score = how new, important and well told by its source.
    Returns the best stories of the day, best first. Stories below `good` never go on air, so a quiet topic simply drops out."""
    pool=[c for c in candidates if c['topic'] in plan['interest'] and c['score']>=good]
    out=[]; n=lambda t:sum(c['topic']==t for c in out)
    value=lambda c:c['score']*plan['interest'][c['topic']]*same**n(c['topic'])   # each further story on a topic counts less
    for t in dict.fromkeys([*plan['always'],plan['surprise']]):   # one place for a rule's topic and one for the surprise
        best=max((c for c in pool if c['topic']==t),key=lambda c:c['score'],default=None)
        if best and len(out)<most: out.append(best); pool.remove(best)
    while len(out)<most:
        pool=[c for c in pool if n(c['topic'])<per_topic]
        if not pool: break
        best=max(pool,key=value); out.append(best); pool.remove(best)
    return sorted(out,key=lambda c:-c['score']*plan['interest'][c['topic']])
