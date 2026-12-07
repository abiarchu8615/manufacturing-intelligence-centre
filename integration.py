"""Offline integration preparation. No public inference route or activation switch."""
import json, re, time, urllib.request, urllib.error
from client import payload, APIError
from cognitive import TOOLS
from refinement import suggestions
CAPS={'modes':['original_c02','enhanced_expert'],'roles':{k:list(v) for k,v in TOOLS.items()}}
BLOCKS={'DOMAIN_REJECTED','DOMAIN_CLARIFICATION_REQUIRED','ROLE_BYPASS_BLOCKED'}
MAX=65536
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def validate_request(d):
    if not isinstance(d,dict) or set(d)!={'question','mode','role','analysis'}: raise APIError('Invalid request')
    if any(ord(c)<32 and c not in '\n\t' for c in d['question']) if isinstance(d['question'],str) else True: raise APIError('Invalid question')
    try: clean=payload(d['question'],d['mode'],d['role'],d['analysis'],CAPS)
    except (TypeError,KeyError): raise APIError('Invalid request') from None
    if clean!=d: raise APIError('Invalid scope')
    return clean

def project(d,request):
    if not isinstance(d,dict): raise APIError('Invalid response')
    if d.get('status') in BLOCKS: return {'status':d['status']}
    if d.get('status')!='SUCCESS' or d.get('mode')!=request['mode'] or d.get('role')!=request['role']: raise APIError('Backend response mismatch')
    answer=d.get('answer'); sources=d.get('sources')
    if not isinstance(answer,str) or not answer.strip() or len(answer)>24000 or not isinstance(sources,list) or len(sources)!=5: raise APIError('Invalid answer or references')
    refs=[]
    for i,s in enumerate(sources,1):
        if not isinstance(s,dict) or type(s.get('number')) is not int or s['number']!=i: raise APIError('Invalid evidence order')
        if any(not isinstance(s.get(k),str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',s[k]) for k in ('document_id','chunk_id')): raise APIError('Invalid reference')
        refs.append({k:s[k] for k in ('number','document_id','chunk_id')})
    if len({s['chunk_id'] for s in refs})!=5: raise APIError('Duplicate chunks')
    return {'status':'SUCCESS','answer':answer,'sources':refs,'mode':request['mode'],'role':request['role'],'truncated':d.get('truncated') is True,'warnings':['Research draft; retrieved references do not prove claim support. Human review required. Enhanced mode is not benchmark validated.']}

class LoopbackBackend:
    """Local developer only. Fixed destination; no remote route calls this class."""
    def __init__(self,token):
        if not isinstance(token,str) or len(token)<32 or any(c.isspace() for c in token): raise APIError('Invalid local token')
        self._token=token
        self._opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def __call__(self,d):
        req=urllib.request.Request('http://127.0.0.1:8765/ask',data=json.dumps(validate_request(d)).encode(),headers={'Authorization':'Bearer '+self._token,'Content-Type':'application/json','Accept':'application/json'},method='POST')
        try:
            with self._opener.open(req,timeout=600) as r:
                if r.status!=200 or r.headers.get_content_type()!='application/json': raise ValueError()
                raw=r.read(MAX+1)
                if len(raw)>MAX: raise ValueError()
                return json.loads(raw)
        except (OSError,ValueError) as e:
            if isinstance(e,urllib.error.HTTPError): e.close()
            raise APIError('Local backend unavailable or rejected request') from None

class PreparedClient:
    """Dependency injection for local or mock testing; never a cloud client."""
    def __init__(self,backend): self.backend=backend
    def call(self,path,request=None):
        if path!='ask': raise APIError('Endpoint prohibited')
        d=validate_request(request); start=time.monotonic(); result=project(self.backend(d),d)
        result['elapsed_seconds']=round(time.monotonic()-start,3)
        if result['status']=='SUCCESS':
            result['candidates']=suggestions(result['answer'],result['sources'])
            result['review_required']=True
        return result

class RemoteInferenceLocked:
    def call(self,*args,**kwargs): raise APIError('Remote inference disabled pending final security acceptance')
