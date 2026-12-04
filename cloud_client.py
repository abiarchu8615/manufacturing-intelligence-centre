"""Stage 10G.3B: restricted gateway client; no retrieval or record transfer."""
import json, re, ssl, urllib.request, urllib.error
from urllib.parse import urlsplit

class APIError(Exception): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class CloudClient:
    def __init__(self, base, approved_host, *, network_enabled=False):
        # Exact administrator-approved DNS origin, no paths, credentials or ports.
        if not isinstance(base,str) or not isinstance(approved_host,str): raise APIError('Invalid origin')
        if not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?',approved_host) or '.' not in approved_host or not any(c.isalpha() for c in approved_host.split('.')[-1]) or any(not x or len(x)>63 or x.startswith('-') or x.endswith('-') for x in approved_host.split('.')) or approved_host.endswith(('.local','.localhost','.internal','.test','.invalid')): raise APIError('Invalid approved host')
        if base not in ('https://'+approved_host,'https://'+approved_host+'/'): raise APIError('HTTPS origin mismatch')
        self._base=base.rstrip('/')
        self._enabled=network_enabled is True
        self._opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    @staticmethod
    def _token(token):
        if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token): raise APIError('Invalid session token')
        return token
    def _call(self,path,method,token=None,data=None):
        if (path,method) not in {('login','POST'),('status','GET'),('logout','POST')}: raise APIError('Endpoint disabled')
        if not self._enabled: raise APIError('Network disabled pending acceptance')
        headers={'Accept':'application/json','Cache-Control':'no-store'}
        if token is not None: headers['Authorization']='Bearer '+self._token(token)
        if data is not None: headers['Content-Type']='application/json'
        req=urllib.request.Request(self._base+'/'+path,data=None if data is None else json.dumps(data).encode(),headers=headers,method=method)
        try:
            with self._opener.open(req,timeout=10) as response:
                if response.status!=200 or response.headers.get_content_type()!='application/json': raise APIError('Invalid gateway response')
                raw=response.read(16385)
                if len(raw)>16384: raise APIError('Response too large')
                result=json.loads(raw)
        except urllib.error.HTTPError as e:
            code=e.code; e.close(); raise APIError({401:'Authentication denied',403:'Permission denied',429:'Rate limited'}.get(code,'Gateway request failed')) from None
        except (OSError,ValueError,UnicodeError): raise APIError('Gateway unavailable or invalid response; no automatic retry') from None
        if not isinstance(result,dict): raise APIError('Invalid gateway response')
        return result
    def login(self,username,password):
        if not isinstance(username,str) or not re.fullmatch(r'[A-Za-z0-9]{1,40}',username) or not isinstance(password,str) or not 16<=len(password)<=128: raise APIError('Invalid credentials format')
        d=self._call('login','POST',data={'username':username,'password':password})
        if set(d)!={'token','expires_in','role'} or d['role'] not in ('researcher','reviewer') or type(d['expires_in']) is not int or not 0<d['expires_in']<=1800: raise APIError('Invalid login response')
        return {'token':self._token(d['token']),'expires_in':d['expires_in'],'role':d['role']}
    def status(self,token):
        d=self._call('status','GET',token=self._token(token))
        if set(d)!={'username','role','retrieval_allowed','public_deployment_allowed','status'} or not isinstance(d['username'],str) or not re.fullmatch(r'[A-Za-z0-9]{1,40}',d['username']) or d['role'] not in ('researcher','reviewer') or d['retrieval_allowed'] is not False or d['public_deployment_allowed'] is not False or d['status']!='BLOCKED_PENDING_SECURITY_ACCEPTANCE': raise APIError('Gateway policy mismatch')
        return d
    def logout(self,token):
        if self._call('logout','POST',token=self._token(token))!={'status':'logged_out'}: raise APIError('Logout not confirmed')
    def ask(self,*args,**kwargs): raise APIError('Remote retrieval disabled')
