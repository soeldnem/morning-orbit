"""Usage: render.py work/episode.json -> work/episode.mp3 (with chapters) and work/episode_timed.json.
Run from the repository root. Exit 1 if the spoken text does not match the script."""
import os,hashlib,json,sys,re,subprocess,difflib,numpy as np,soundfile as sf
def norm(t):
    t=t.lower().replace('’',"'").replace('-',' ')
    return re.findall(r"[a-z0-9.']+",re.sub(r"[.](\s|$)"," ",t))
def stutter(script,heard):
    """word pairs spoken twice in a row that are not doubled in the script"""
    f=lambda w:{tuple(w[i:i+n]) for n in(1,2,3) for i in range(len(w)-2*n+1) if w[i:i+n]==w[i+n:i+2*n]}
    return f(norm(heard))-f(norm(script))
def match(script,heard):
    return difflib.SequenceMatcher(None,norm(script),norm(heard),autojunk=False).ratio()
def main(src,out='work/episode.mp3'):
    from kokoro_onnx import Kokoro
    os.makedirs('work/cache',exist_ok=True)
    ep=json.load(open(src)); k=Kokoro('models/kokoro-v1.0.onnx','models/voices-v1.0.bin'); lang='en-gb' if ep['voice'][0]=='b' else 'en-us'
    try:
        from faster_whisper import WhisperModel
        w=WhisperModel('base.en',compute_type='int8',cpu_threads=2)
    except Exception as e: w=None; print('WARNING speech check skipped, model not available:',str(e)[:200])
    sr=24000; n=int(sr*.9); x=np.arange(n)/sr
    chime=.05*(np.sin(2*np.pi*523*x)*np.exp(-5*x)+np.where(x>.14,np.sin(2*np.pi*784*(x-.14))*np.exp(-5*np.maximum(x-.14,0)),0))
    parts=[];t=0;bad=[];prev=None
    for s in ep['segments']:
        if prev and s['topic']!=prev: parts.append(chime); t+=len(chime)
        prev=s['topic']; a=[]
        c='work/cache/'+hashlib.sha1((ep['voice']+'|'+s['text']).encode()).hexdigest()[:16]+'.wav'
        if os.path.exists(c): a=sf.read(c)[0]
        else:
            for p in s['text'].split('\n'):
                y,_=k.create(p,voice=ep['voice'],speed=1.0,lang=lang); a+=[y,np.zeros(int(sr*.45))]
            a=np.concatenate(a); sf.write(c,a,sr)
        s['start']=round(t/sr,2); t+=len(a); s['end']=round(t/sr,2); parts.append(a)
        if w:
            r=np.interp(np.arange(0,len(a),1.5),np.arange(len(a)),a).astype(np.float32)
            h=' '.join(z.text for z in w.transcribe(r,language='en')[0]); m=match(s['text'],h); d=stutter(s['text'],h)
            print(f"{s['id']:15}{s['start']:7.1f}s match {m:.2f} {d or ''}",flush=True)
            if m<.85 or d: bad.append((s['id'],m,d,h))
    sf.write('work/ep.wav',np.concatenate(parts),sr); ep['duration']=round(t/sr,1)
    esc=lambda v:re.sub(r'([=;#\\])',r'\\\1',v)
    open('work/meta.txt','w').write(f";FFMETADATA1\ntitle={esc(ep['title'])}\nartist=Morning Orbit\n"+''.join(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(s['start']*1000)}\nEND={int(s['end']*1000)}\ntitle={esc(s['title'])}\n" for s in ep['segments']))
    subprocess.run(['ffmpeg','-v','error','-y','-i','work/ep.wav','-i','work/meta.txt','-map_metadata','1','-af','loudnorm=I=-16:TP=-1.5','-ar','44100','-ac','1','-b:a','64k',out],check=True)
    json.dump(ep,open('work/episode_timed.json','w'),indent=1)
    print('duration',ep['duration'])
    for b in bad: print('PROBLEM',b)
    return bad
if __name__=='__main__': sys.exit(bool(main(sys.argv[1])))
