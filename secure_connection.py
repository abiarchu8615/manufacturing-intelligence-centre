"""Connectivity only. No inference, exports, or arbitrary URL interface."""
import json, re, ssl, time, urllib.request, urllib.error
HOST='maude-unbreathed-invigoratedly.ngrok-free.dev'
POLICY='BLOCKED_PENDING_SECURITY_ACCEPTANCE'
class ConnectionError(Exception): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
class SecureConnection:
    def __init__(self,host,secret):
        if host!=HOST or not isinstance(secret,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',secret): raise ConnectionError('Invalid restricted connection configuration')
        self._secret=secret; self._token=None; self._identity=None; self._deadline=0
        self._opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    def _clear(self):
        self._token=None; self._identity=None; self._deadline=0
    def _request(self,method,path,body=None):
        if (method,path) not in {('POST','/login'),('GET','/status'),('POST','/logout')}: raise ConnectionError('Endpoint prohibited')
        headers={'X-MIC-Service':self._secret,'Accept':'application/json','Cache-Control':'no-store','ngrok-skip-browser-warning':'1'}
        if self._token: headers['Authorization']='Bearer '+self._token
        if body is not None: headers['Content-Type']='application/json'
        req=urllib.request.Request('https://'+HOST+path,headers=headers,method=method,data=None if body is None else json.dumps(body).encode())
        try:
            with self._opener.open(req,timeout=15) as r:
                if r.status!=200 or r.headers.get_content_type()!='application/json': raise ValueError()
                raw=r.read(16385)
                if len(raw)>16384: raise ValueError()
                d=json.loads(raw)
                if not isinstance(d,dict): raise ValueError()
                return d
        except (OSError,ValueError,UnicodeError) as e:
            if isinstance(e,urllib.error.HTTPError): e.close()
            raise ConnectionError('Restricted HTTPS request failed') from None
    def login(self,username,password):
        if self._token: raise ConnectionError('Logout before signing in again')
        if not isinstance(username,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',username) or not isinstance(password,str) or not 16<=len(password)<=128: raise ConnectionError('Invalid synthetic credentials')
        try:
            d=self._request('POST','/login',{'username':username,'password':password})
            if set(d)!={'token','role','expires_in'} or not isinstance(d['token'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',d['token']) or d['role'] not in ('researcher','reviewer') or type(d['expires_in']) is not int or not 0<d['expires_in']<=1800: raise ConnectionError('Invalid login contract')
            self._token=d['token']; self._identity=(username,d['role']); self._deadline=time.monotonic()+d['expires_in']
            return self.status()
        except Exception:
            self._clear(); raise
    def status(self):
        if not self._token or time.monotonic()>=self._deadline:
            self._clear(); raise ConnectionError('Session unavailable or expired')
        try:
            d=self._request('GET','/status')
            expected=dict(username=self._identity[0],role=self._identity[1],retrieval_allowed=False,public_deployment_allowed=False,status=POLICY)
            if d!=expected or d['retrieval_allowed'] is not False or d['public_deployment_allowed'] is not False: raise ConnectionError('Restricted policy mismatch')
            return d
        except Exception:
            self._clear(); raise
    def logout(self):
        try:
            if not self._token: raise ConnectionError('No active session')
            if self._request('POST','/logout')!={'status':'logged_out'}: raise ConnectionError('Logout not confirmed')
        finally: self._clear()
    def call(self,*args,**kwargs): raise ConnectionError('Remote inference and data access disabled')
