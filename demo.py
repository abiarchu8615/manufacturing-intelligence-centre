"""In-process synthetic gateway; never connects to a real service."""
import tempfile
from pathlib import Path
from starlette.testclient import TestClient
from gateway_fixture import create_app, add_user
from cloud_client import CloudClient, APIError
from session_manager import SessionManager
class DemoTransport(CloudClient):
    def __init__(self, http): self.http=http
    def _call(self,path,method,token=None,data=None):
        if (path,method) not in {('login','POST'),('status','GET'),('logout','POST')}: raise APIError('Endpoint disabled')
        r=self.http.request(method,'/'+path,headers={'Authorization':'Bearer '+token} if token else {},json=data)
        if r.status_code!=200: raise APIError('Synthetic gateway denied')
        return r.json()
class Demo:
    def __init__(self):
        self.tmp=tempfile.TemporaryDirectory(); p=Path(self.tmp.name)/'demo.sqlite'
        self.http=TestClient(create_app(p))
        for name,role in [('DemoResearcher','researcher'),('DemoReviewer','reviewer'),('DemoResearcherB','researcher')]: add_user(p,name,'synthetic-demo-only-123',role)
        self.manager=SessionManager(DemoTransport(self.http))
    def close(self):
        self.manager.logout();self.http.close();self.tmp.cleanup()
