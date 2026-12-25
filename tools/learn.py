"""Turns listener feedback into tomorrow's running order.
1. Written rules always win.  2. Votes shift airtime per topic, fade with a 30-day half-life, are capped at +-50 %.
3. One slot stays reserved for a topic the listener has not heard lately."""
from datetime import date
BASE={'markets':60,'economy':45,'space':110,'physics':45,'neuroscience':30,'medicine':30,'earth':30,'biology':30,'chemistry':30,'archaeology':30,'maths':30,'technology':30}
SCIENCE=['physics','neuroscience','medicine','earth','biology','chemistry','archaeology','maths']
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
def plan(votes,rules,heard,today,science_slots=4):
    """heard: {topic: last date on air}. rules: [{'topic':..,'action':'drop'|'always'|'seconds','value':..}]"""
    if isinstance(today,str): today=date.fromisoformat(today)
    w=weights(votes,today); drop={r['topic'] for r in rules if r['action']=='drop'}
    secs={t:round(BASE[t]*w[t]) for t in BASE if t not in drop}
    for r in rules:
        if r['action']=='seconds' and r['topic'] in secs: secs[r['topic']]=r['value']
    sci=[t for t in SCIENCE if t in secs]
    rest=lambda t:(today-date.fromisoformat(heard[t])).days if t in heard else 99
    explore=max(sci,key=lambda t:(rest(t),-SCIENCE.index(t))) if sci else None
    must=[r['topic'] for r in rules if r['action']=='always' and r['topic'] in sci]
    pick=list(dict.fromkeys(must+([explore] if explore else [])))
    for t in sorted(sci,key=lambda t:-(w[t]*min(rest(t),7))):
        if len(pick)>=science_slots: break
        if t not in pick: pick.append(t)
    return {t:s for t,s in secs.items() if t not in SCIENCE or t in pick},explore
