"""Deterministic fixtures only: no network, models or research assets."""
from connection import DisabledClient
from client import APIError, payload

class SyntheticClient(DisabledClient):
    def call(self,path,request=None):
        if path != 'ask' or not isinstance(request,dict):
            raise APIError('Synthetic ask only')
        if set(request) != {'question','mode','role','analysis'}:
            raise APIError('Invalid fixture request')
        clean=payload(request['question'],request['mode'],request['role'],request['analysis'],self.info()['capabilities'])
        if clean != request: raise APIError('Invalid fixture scope')
        a=clean['analysis']
        if a in ('Root cause analysis','Failure diagnosis'):
            body='Causes:\n- Operator training gap\n- Equipment malfunction\n- Contaminated material\n- Incorrect process parameters\n- Inspection gap\n- Ambient humidity\nChecks:\n- Review fictional inspection record'
        elif a=='5 Whys analysis':
            body='\n'.join(f'Why {i}: Fictional hypothesis {i}; verification required' for i in range(1,6))
        elif a=='Corrective actions':
            body='Actions:\n- Review fictional training record\n- Verify fictional inspection record'
        elif a in ('Maintenance checklist','Process checklist'):
            body='Checks:\n- Review fictional checklist\n- Record fictional verification'
        elif a=='Risk analysis':
            body='Summary:\nFictional hazard scenario; human ratings required.\nChecks:\n- Review fictional controls'
        else:
            body='Summary:\nFixed demonstration response for '+a+'. No question-specific inference performed.'
        return {'status':'SUCCESS','answer':'SYNTHETIC FIXTURE — NOT AI OR RAG OUTPUT\n'+body,'sources':[], 'warnings':['Synthetic demonstration only; no retrieved evidence or operational advice.'], 'metadata':{'synthetic':True,'remote_inference':False,'retrieval':False},'generation_strategy':'deterministic_fixture'}
