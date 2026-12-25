"""Privacy gate. Usage: guard.py            -> checks work/episode.json, if there is one, and everything about to be pushed.
Needs work/private.json, a list of words that must never leave (kept outside this repo). Without it nothing is pushed."""
import json,os,re,subprocess,sys
GENERIC={'e-mail address':r'[\w.+-]+@[\w-]+\.[a-z]{2,}','local path':r'/(?:home|root|mnt|Users)/\w','session link':r'claude\.ai','account link':r'\w\.github\.io|github\.com/(?!thewh1teagle/)\w',
 'phone number':r'(?<!\w)(?:\+|00)49[\s\d/()-]{7,}','bank account':r'\b[A-Z]{2}\d{2}(?: ?\d{4}){4}','key':r'-{5}BEGIN|\bgh[pousr]_\w{10}|github_pat_\w|\bAKIA[A-Z0-9]{12}|\bsk-[\w-]{16}|\btrig_\w{8}'}
PATHS=r'README\.md|\.gitignore|requirements\.txt|page/index\.html|(tools|tests|functions)/[\w./\[\]-]+|docs/(feed\.xml|episodes\.json|cover\.jpg|\.nojekyll|_headers|audio/\d{4}-\d\d-\d\d\.mp3)'
MAIL='noreply@anthropic.com'
sh=lambda *a,**k:subprocess.run(a,capture_output=True,check=True,**k).stdout
def private(terms):
    out=[]
    for t in terms:
        w=re.escape(t)
        # short names: whole word with this spelling, research institutes named after Planck are fine
        out.append(re.compile(w,re.I) if len(t)>=6 else re.compile(rf'(?<!\w){w}(?!\w)(?![ -]Planck)'))
    return out
def text_problems(name,text,terms):
    p=[f'{name}: private word found' for r in private(terms) if r.search(text)]
    return p+[f'{name}: {k} found' for k,r in GENERIC.items() if re.search(r,text.replace(MAIL,''))]
def commit_problems(line,terms):
    h,am,cm,ad,cd,msg=line.split('\x1f'); p=[]
    if {am,cm}!={MAIL}: p.append(f'commit {h}: not the neutral author')
    if not ad.endswith('+0000') or not cd.endswith('+0000'): p.append(f'commit {h}: time zone must be UTC')
    return p+text_problems(f'commit {h} message',msg,terms)
def tag_problems(name,info,terms):
    f=info['format'].get('tags',{}); p=[]
    if set(f)-{'title','artist','encoder'} or f.get('artist')!='Morning Orbit': p.append(f'{name}: unexpected tags')
    if len(info.get('streams',[]))!=1: p.append(f'{name}: more than sound inside')
    return p+text_problems(name+' tags',json.dumps(info.get('chapters',[]),ensure_ascii=False)+f.get('title',''),terms)
def main():
    try: terms=[t for t in json.load(open('work/private.json')) if len(t)>2]
    except (OSError,ValueError): terms=[]
    if not terms: return ['work/private.json is missing or empty, nothing may be pushed']
    p=[]
    if os.path.exists('work/episode.json'): p+=text_problems('work/episode.json',json.dumps(json.load(open('work/episode.json')),ensure_ascii=False),terms)
    for l in sh('git','log','HEAD','--format=%h%x1f%ae%x1f%ce%x1f%ad%x1f%cd%x1f%B%x1e','--date=raw',text=True).split('\x1e'):
        if l.strip(): p+=commit_problems(l.strip(),terms)
    known=subprocess.run(['git','rev-parse','-q','--verify','origin/main'],capture_output=True).returncode==0
    new=set(sh('git','rev-list','HEAD',*(['^origin/main'] if known else []),text=True).split())|{sh('git','rev-parse','HEAD',text=True).strip()}
    seen=set()
    for c in new:
        for row in sh('git','ls-tree','-rz',c,text=True).split('\0')[:-1]:
            blob,f=row.split()[2],row.split('\t',1)[1]
            if (blob,f) in seen: continue
            seen.add((blob,f))
            if not re.fullmatch(PATHS,f): p.append(f'{f}: does not belong in the repo'); continue
            data=sh('git','cat-file','blob',blob)
            if f.endswith('.mp3'):
                os.makedirs('work',exist_ok=True); open('work/guard.mp3','wb').write(data)
                p+=tag_problems(f,json.loads(sh('ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json','work/guard.mp3')),terms)
            elif f.endswith('.jpg'):
                if b'Exif' in data or b'http://ns.adobe.com' in data: p.append(f'{f}: photo details inside')
            else: p+=text_problems(f,data.decode('utf-8'),terms)
    return p
if __name__=='__main__':
    r=main(); print('\n'.join('PRIVACY '+x for x in r) or 'privacy ok'); sys.exit(bool(r))
