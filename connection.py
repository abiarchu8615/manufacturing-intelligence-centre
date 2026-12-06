from client import APIError
from cognitive import TOOLS
class DisabledClient:
    def info(self):
        return {'capabilities':{'modes':['original_c02','enhanced_expert'],'roles':{k:list(v) for k,v in TOOLS.items()}},'integrity':{'status':'NOT_VERIFIED_IN_CLOUD'}}
    def call(self,*args,**kwargs):
        raise APIError('Remote inference disabled pending security acceptance')
