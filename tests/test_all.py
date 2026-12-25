import sys,os,json,copy,xml.etree.ElementTree as ET
from datetime import date
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','tools'))
from learn import *; from render import stutter,match; from check import problems; import publish
D=date(2026,12,24); v=lambda t,x,d='2026-12-24':{'topic':t,'vote':x,'date':d}
def test_no_votes_neutral(): assert set(weights([],D).values())=={1}
def test_one_vote_is_gentle(): assert 1<weights([v('space',1)],D)['space']<1.2
def test_cap(): assert 1.4<weights([v('space',1)]*200,D)['space']<=1.5 and .5<=weights([v('earth',-1)]*200,D)['earth']<.6
def test_fades(): assert weights([v('space',1,'2026-08-01')],D)['space']<weights([v('space',1)],D)['space']
c=lambda t,s=4,k=None:{'key':k or t,'topic':t,'score':s}
topics=lambda x:[i['topic'] for i in x]
def test_rule_beats_votes():
    p=plan([v('markets',1)]*50,[{'topic':'markets','action':'drop'}],{},D); assert 'markets' not in p['interest'] and pick([c('markets',5)],p)==[]
def test_seconds_rule(): assert plan([v('markets',1)]*50,[{'topic':'markets','action':'seconds','value':40}],{},D)['seconds']['markets']==40
def test_plan_takes_text_date(): assert plan([v('space',1)],[],{},'2026-12-24')==plan([v('space',1)],[],{},D)
def test_no_topic_is_forced():
    p=plan([],[],{},D); assert topics(pick([c('space'),c('space',4,'b'),c('markets')],p)) and 'economy' not in topics(pick([c('space'),c('economy',2)],p))
def test_weak_stories_stay_out(): assert pick([c(t,2) for t in BASE],plan([],[],{},D))==[]
def test_at_most_eight_and_three_per_topic():
    x=pick([c('space',5,str(i)) for i in range(9)]+[c(t,3) for t in BASE if t!='space'],plan([],[],{},D)); assert len(x)==8 and topics(x).count('space')==3
def test_better_story_wins(): x=pick([c('physics',3,'dull'),c('physics',5,'great')],plan([],[],{'physics':'2026-12-23'},D),most=1); assert x[0]['key']=='great'
def test_votes_shift_the_choice():
    pool=[c('economy'),c('markets')]; h={t:'2026-12-23' for t in SCIENCE}
    assert topics(pick(pool,plan([],[],h,D),most=1))==['markets'] and topics(pick(pool,plan([v('economy',1)]*50+[v('markets',-1)]*50,[],h,D),most=1))==['economy']
def test_surprise_even_if_disliked():
    h={t:'2026-12-23' for t in SCIENCE}|{'earth':'2026-12-01'}; p=plan([v('earth',-1)]*50,[],h,D); assert p['surprise']=='earth'
    pool=[c('space',5,str(i)) for i in range(4)]+[c(t,5) for t in BASE if t not in('earth','space')]; assert 'earth' in topics(pick(pool+[c('earth',3)],p)) and 'earth' not in topics(pick(pool+[c('earth',2)],p))
def test_always_rule(): p=plan([],[{'topic':'economy','action':'always'}],{},D); assert 'economy' in topics(pick([c(t,5) for t in BASE if t!='economy']+[c('economy',3)],p))
def test_stutter_found(): assert stutter('the US and China extend','the US and China and China extend')
def test_no_false_stutter(): assert not stutter('a very very big rocket','a very very big rocket')
def test_missing_text(): assert match('one two three four five six','one two')<.85
def seg(t,i=None,words=95,**k):
    s={'id':i or t,'topic':t,'title':'A title','key':t+'-key','text':'word '*(words-2)+'about 5','facts':['5 things'],'sources':[{'name':'Nature','date':'23 Dec','url':'https://nature.com/x'}]}
    if t in SCIENCE: s['published']='2026-12-22'
    return s|k
def episode(): return {'date':'2026-12-24','title':'T','segments':[seg('intro',words=40)]+[seg(t) for t in('markets','economy','space','physics','medicine','earth','biology')]+[seg('space','space-2')]+[seg('outro',words=30)]}
def has(ep,txt,led=None): return any(txt in x for x in problems(ep,led))
def test_good_episode_passes(): assert problems(episode())==[]
def test_invented_number(): e=episode(); e['segments'][1]['text']+=' and 7.3 percent'; assert has(e,'7.3')
def test_thousands_separator_matches(): e=episode(); s=e['segments'][4]; s['text']+=' 1,200'; s['facts']=['5','1200 units']; assert problems(e)==[]
def test_index_names_blocked(): e=episode(); e['segments'][1]['text']+=' The DAX rose'; assert has(e,"'DAX'")
def test_no_quota():
    for gone in ('economy','space','markets'): e=episode(); e['segments']=[s for s in e['segments'] if s['topic']!=gone]; assert problems(e)==[],gone
def test_story_count():
    e=episode(); e['segments'][1:1]=[seg('chemistry')]; assert has(e,'9 stories')
    e=episode(); e['segments']=e['segments'][:4]+e['segments'][-1:]; assert has(e,'3 stories')
def test_economy_stays_short(): e=episode(); e['segments'][2]=seg('economy',words=130); assert has(e,'limited to 115')
def test_repeat_blocked_followup_allowed():
    led={'stories':[{'date':'2026-12-20','key':'physics-key'}]}; e=episode(); assert has(e,'already covered',led)
    e['segments'][4]['followup']=True; assert problems(e,led)==[]
def test_old_study_must_be_flagged(): e=episode(); e['segments'][4]['published']='2026-08-01'; assert has(e,'days ago')
def test_missing_link(): e=episode(); e['segments'][3]['sources'][0]['url']='http://x'; assert has(e,'https')
def run(tmp,d,title='A & B <1>'):
    e=episode()|{'date':d,'title':title,'duration':371.7}
    for n,s in enumerate(e['segments']): s.update(start=n*40,end=n*40+39)
    os.makedirs(tmp/'work',exist_ok=True); (tmp/'work/episode_timed.json').write_text(json.dumps(e)); (tmp/'work/episode.mp3').write_bytes(b'x'*1000); publish.main(str(tmp))
def test_feed_is_valid(tmp_path):
    run(tmp_path,'2026-12-24'); c=ET.parse(tmp_path/'docs/feed.xml').getroot()[0]; i=c.find('item')
    assert i.find('title').text=='A & B <1>' and i.find('enclosure').get('length')=='1000' and i.find('enclosure').get('url').endswith('/audio/2026-12-24.mp3')
    assert i.find('pubDate').text=='Thu, 24 Dec 2026 04:30:00 +0000' and c.find('{http://www.itunes.com/dtds/podcast-1.0.dtd}block').text=='Yes'
def test_same_day_replaces(tmp_path):
    run(tmp_path,'2026-12-24'); run(tmp_path,'2026-12-24','New'); assert [i.find('title').text for i in ET.parse(tmp_path/'docs/feed.xml').getroot()[0].findall('item')]==['New']
def test_keeps_14_newest(tmp_path):
    for d in range(1,18): run(tmp_path,f'2026-12-{d:02d}')
    f=sorted(os.listdir(tmp_path/'docs/audio')); assert len(f)==14 and f[0]=='2026-12-04.mp3' and os.listdir(tmp_path/'page/audio')==['2026-12-17.mp3']
def test_page_file_has_no_script_text(tmp_path): run(tmp_path,'2026-12-24'); assert 'text' not in json.loads((tmp_path/'page/episode.json').read_text())['segments'][0]
import news
from datetime import datetime,timezone
RSS=b"""<?xml version="1.0"?><rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item><title>A &amp;amp; B</title><link>https://x.org/1</link><pubDate>Thu, 24 Dec 2026 10:00:00 GMT</pubDate><description>short</description><content:encoded>&lt;p&gt;Long text here&lt;/p&gt;&lt;script&gt;bad()&lt;/script&gt;</content:encoded></item></channel></rss>"""
ATOM=b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title><link rel="self" href="https://x.org/s"/><link rel="alternate" href="https://x.org/2"/><updated>2026-12-24T10:00:00Z</updated><summary>Sum</summary></entry></feed>"""
def test_rss_full_text(): i=news.parse(RSS)[0]; assert (i['title'],i['url'],i['text'],i['date'].hour)==('A & B','https://x.org/1','Long text here',10)
def test_atom_link(): i=news.parse(ATOM)[0]; assert i['url']=='https://x.org/2' and i['text']=='Sum'
def test_old_and_undated_items_drop():
    now=datetime(2026,12,25,4,tzinfo=timezone.utc); mk=lambda d:{'title':'x','date':d}
    assert len(news.select([mk(datetime(2026,12,24,10,tzinfo=timezone.utc)),mk(datetime(2026,12,1,tzinfo=timezone.utc)),mk(None)],48,now))==1
def test_robots_respected():
    assert news.refused('User-agent: ClaudeBot\nDisallow: /','https://x.org/feed') and news.refused('User-agent: *\nContent-Signal: search=yes, ai-input=no\nAllow: /','https://x.org/feed')
    assert not news.refused('User-agent: *\nDisallow: /admin/','https://x.org/feed') and not news.refused('User-agent: GPTBot\nDisallow: /','https://x.org/feed')
def test_blocked_sites_never_asked(): assert not news.allowed('https://www.theguardian.com/uk/business/rss')
def test_fund_table():
    h='<tr><td>Daten</td><td>Marktpreis (EUR)</td></tr><tr><td>24. Dez. 2026</td><td>183,6314 $</td><td>170,3600 €</td></tr><tr><td>23. Dez. 2026</td><td>182,3414 $</td><td>170,3600 €</td></tr>'
    assert news.changes(news.table(h))==[('2026-12-24',183.6314,.71,170.36,0.0)]
def test_article_text(): assert news.article('<nav><p>menu menu menu menu menu menu</p></nav><article><p>One two three four five six.</p></article><p>outside words that must not appear here</p>')=='One two three four five six.'
def test_feed_list_is_clean(): f=list(news.feeds()); assert len(f)>=20 and len({x[1] for x in f})==len(f) and all(x[3].startswith('https://') for x in f)

import guard,subprocess,shutil
W=['Quillmark','Pim']
def test_private_words():
    for t in ('by quillmark','Good morning, Pim.','x_QUILLMARKER'): assert guard.text_problems('f',t,W),t
    for t in ('Pimlico','the Pim Planck Institute','pim','world stocks rose'): assert not guard.text_problems('f',t,W),t
def test_generic_leaks():
    for t in ('a.b'+'@example.org','/ho'+'me/x','https://claude'+'.ai/code/s','https://someone.github'+'.io/x','+4'+'9 89 1234567','gh'+'p_abcdefghij123'): assert guard.text_problems('f',t,W),t
def test_commit_details():
    ok='\x1f'.join(['abc',guard.MAIL,guard.MAIL,'1 +0000','1 +0000','Episode']); assert not guard.commit_problems(ok,W)
    assert guard.commit_problems(ok.replace('1 +0000','1 +0530'),W) and guard.commit_problems(ok.replace(guard.MAIL,'a@'+'b.de',1),W) and guard.commit_problems(ok+' by Pim',W)
def test_audio_details():
    i={'format':{'tags':{'title':'T','artist':'Morning Orbit','encoder':'L'}},'streams':[1],'chapters':[]}; assert not guard.tag_problems('a',i,W)
    i['format']['tags']['comment']='x'; assert guard.tag_problems('a',i,W)
def repo(tmp,private='["Quillmark"]',text='hello',zone='+0000',path='docs/feed.xml'):
    root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); up,r=tmp/'up.git',tmp/'r'
    g=lambda *a,**k:subprocess.run(['git','-c','commit.gpgsign=false',*a],cwd=r,check=True,capture_output=True,**k)
    subprocess.run(['git','init','-q','--bare',up],check=True); subprocess.run(['git','init','-q','-b','main',r],check=True)
    shutil.copytree(os.path.join(root,'tools'),r/'tools',ignore=shutil.ignore_patterns('__pycache__')); (r/'work').mkdir(); (r/'.gitignore').write_text('work/\n')
    if private: (r/'work/private.json').write_text(private)
    (r/path).parent.mkdir(exist_ok=True); (r/path).write_text(text)
    g('config','user.name','Claude'); g('config','user.email',guard.MAIL); g('config','core.hooksPath','tools/hooks'); g('remote','add','origin',str(up)); g('add','-A')
    g('commit','-qm','Episode',env=os.environ|{'GIT_AUTHOR_DATE':'1700000000 '+zone,'GIT_COMMITTER_DATE':'1700000000 '+zone})
    done=subprocess.run(['git','push','-q','origin','HEAD:main'],cwd=r,capture_output=True).returncode==0
    return done and subprocess.run(['git','rev-parse','main'],cwd=up,capture_output=True).returncode==0
def test_clean_push_goes_out(tmp_path): assert repo(tmp_path)
def test_push_stops(tmp_path):
    for n,k in enumerate(({'private':None},{'private':'[]'},{'text':'by Quillmark'},{'zone':'+0530'},{'path':'notes/x.txt'})): (tmp_path/str(n)).mkdir(); assert not repo(tmp_path/str(n),**k),k
def test_audio_in_parts():
    js="""import {onRequest as f} from 'data:text/javascript;base64,'+'%s';
const d=new Uint8Array(1000).map((_,i)=>i%%251),env={ASSETS:{fetch:async r=>r.url.endsWith('no.mp3')?new Response('x',{status:404}):new Response(d,{headers:{etag:'"e"'}})}};
const q=async(range,o={},u='a.mp3')=>{const r=await f({request:new Request('https://x.org/audio/'+u,{...o,headers:{...(range?{range}:{}),...o.headers}}),env});return[r.status,r.headers.get('content-range'),[...new Uint8Array(await r.arrayBuffer())].length]};
console.log(JSON.stringify([await q(),await q('bytes=0-1'),await q('bytes=900-'),await q('bytes=-10'),await q('bytes=990-5000'),await q('bytes=1000-'),await q('bytes=0-1',{method:'HEAD'}),await q('bytes=0-1',{headers:{'if-range':'"old"'}}),await q('',{},'no.mp3')]))"""
    import base64; root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
    code=js%base64.b64encode(open(os.path.join(root,'functions/audio/[file].js'),'rb').read()).decode(); code=code.replace("'data:text/javascript;base64,'+'","'data:text/javascript;base64,")
    r=json.loads(subprocess.run(['node','--input-type=module','-e',code],capture_output=True,check=True,text=True).stdout)
    assert r==[[200,None,1000],[206,'bytes 0-1/1000',2],[206,'bytes 900-999/1000',100],[206,'bytes 990-999/1000',10],[206,'bytes 990-999/1000',10],[416,'bytes */1000',0],[206,'bytes 0-1/1000',0],[200,None,1000],[404,None,0]]
