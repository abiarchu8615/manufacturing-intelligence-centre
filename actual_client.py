"""Local integration only. No remote transport or activation option."""
import json,re,time,ssl,urllib.request,urllib.error
from client import APIError
from integration import validate_request,project,NoRedirect,CAPS
class TemporaryConnectionError(APIError): pass
class InferenceError(APIError): pass
class ActualClient:
 def __init__(self,secret,host):
  if host != "maude-unbreathed-invigoratedly.ngrok-free.dev": raise APIError("Unapproved host")
  self._base="https://"+host
  if not isinstance(secret,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',secret): raise APIError('Invalid cloud configuration')
  self._secret=secret; self._token=None; self._identity=None; self._deadline=0
  self._opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 def _clear(self): self._token=None; self._identity=None; self._deadline=0
 def _request(self,path,body=None):
  if path not in ('/login','/status','/logout','/ask','/submit','/job'): raise APIError('Endpoint prohibited')
  h={'X-MIC-Service':self._secret,'Accept':'application/json','Content-Type':'application/json','ngrok-skip-browser-warning':'1','Cache-Control':'no-store'}
  if self._token: h['Authorization']='Bearer '+self._token
  req=urllib.request.Request(self._base+path,headers=h,data=None if body is None else json.dumps(body).encode(),method='GET' if path=='/status' else 'POST')
  try:
   with self._opener.open(req,timeout=620 if path=='/ask' else 15) as r:
    if r.status!=200 or r.headers.get_content_type()!='application/json': raise ValueError()
    b=r.read(65537)
    if len(b)>65536: raise ValueError()
    d=json.loads(b)
    if not isinstance(d,dict): raise ValueError()
    return d
  except urllib.error.HTTPError as e:
   code = e.code
   e.close()
   raise (TemporaryConnectionError if code in (429,502,503,504) else APIError)(f'{path}: HTTP {code}; no automatic retry') from None
  except TimeoutError:
   raise TemporaryConnectionError(f'{path}: connection or response timeout; no automatic retry') from None
  except urllib.error.URLError as e:
   if isinstance(e.reason, TimeoutError):
    category = 'connection or response timeout'
   elif isinstance(e.reason, ssl.SSLError):
    category = 'TLS validation failure'
   else:
    category = 'network connection failure'
   raise (APIError if category == 'TLS validation failure' else TemporaryConnectionError)(f'{path}: {category}; no automatic retry') from None
  except OSError:
   raise TemporaryConnectionError(f'{path}: transport failure; no automatic retry') from None
  except ValueError:
   raise APIError(f'{path}: invalid response format; no automatic retry') from None
 def login(self,user,password):
  if self._token: raise APIError('Already authenticated')
  try:
   d=self._request('/login',dict(username=user,password=password))
   if set(d)!={'token','role','expires_in'} or not isinstance(d['token'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',d['token']) or d['role'] not in ('researcher','reviewer') or type(d['expires_in']) is not int or not 0<d['expires_in']<=1800: raise APIError('Invalid login response')
   self._token=d['token']; self._identity=(user,d['role']); self._deadline=time.monotonic()+d['expires_in']; return self.status()
  except Exception: self._clear(); raise
 def status(self):
  try:
   if not self._token or time.monotonic()>=self._deadline: raise APIError('Session expired')
   user,role=self._identity; d=self._request('/status')
   if d!=dict(username=user,role=role,remote_inference_allowed=role=='researcher',public_deployment_allowed=False) or d.get('public_deployment_allowed') is not False or d.get('remote_inference_allowed') is not (role=='researcher'): raise APIError('Policy mismatch')
   return d
  except TemporaryConnectionError: raise
  except Exception: self._clear(); raise
 def logout(self):
  try:
   if not self._token or self._request('/logout',{})!={'status':'logged_out'}: raise APIError('Logout not confirmed')
  finally: self._clear()
 def info(self): return {'capabilities':CAPS,'integrity':{'status':'NOT_INDEPENDENTLY_VERIFIED_BY_UI'}}
 def call(self,path,request=None,progress=None):
  if path!='ask': raise APIError('Endpoint prohibited')
  d=validate_request(request)
  if self.status()['role']!='researcher': raise APIError('Inference forbidden')
  try:
   job=self._request('/submit',d); jid=job.get('job_id')
   if set(job)!={'job_id','state'} or job['state']!='processing' or not isinstance(jid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',jid):raise APIError('Invalid job response')
   start=time.monotonic(); failures=0
   while True:
    elapsed=time.monotonic()-start
    if time.monotonic()>=self._deadline:raise APIError('Session expired')
    if elapsed>=720:raise InferenceError('Job wait expired; no automatic resubmission')
    if progress:progress(elapsed)
    time.sleep(5)
    try:
     job=self._request('/job',{'job_id':jid}); failures=0
    except TemporaryConnectionError:
     failures+=1
     if failures>=4: raise
     continue
    if set(job)!={'state','result'}:raise APIError('Invalid job response')
    if job['state']=='processing' and job['result'] is None:continue
    if job['state']!='complete':raise InferenceError('Job failed or disclosure blocked; no automatic retry')
    raw=job['result'];break
   result=project(raw,d); self.status()
   if result['status']=='SUCCESS': result['truncated']=raw.get('truncated') if type(raw.get('truncated')) is bool else None; result['review_required']=True
   return result
  except (TemporaryConnectionError,InferenceError): raise
  except Exception: self._clear(); raise
