// Podcast apps ask for parts of an episode. The static host only sends whole files, so the part is cut out here.
export async function onRequest({request,env}){
  const plain=new Request(request.url,{method:'GET'}),r=await env.ASSETS.fetch(plain),h=new Headers();
  for(const k of['content-type','etag','cache-control'])if(r.headers.get(k))h.set(k,r.headers.get(k));
  h.set('x-robots-tag','noindex');
  if(r.status!==200)return new Response(null,{status:r.status===404?404:502,headers:h});
  h.set('accept-ranges','bytes');h.set('content-type','audio/mpeg');
  const body=await r.arrayBuffer(),n=body.byteLength,head=request.method==='HEAD',m=/^bytes=(\d*)-(\d*)$/.exec(request.headers.get('range')||''),ifr=request.headers.get('if-range');
  if(!m||(!m[1]&&!m[2])||(ifr&&ifr!==h.get('etag'))){h.set('content-length',n);return new Response(head?null:body,{headers:h})}
  const a=m[1]?+m[1]:Math.max(0,n-m[2]),b=m[1]&&m[2]?Math.min(+m[2],n-1):n-1;
  if(a>=n||a>b){h.set('content-range',`bytes */${n}`);return new Response(null,{status:416,headers:h})}
  h.set('content-range',`bytes ${a}-${b}/${n}`);h.set('content-length',b-a+1);
  return new Response(head?null:body.slice(a,b+1),{status:206,headers:h});
}
