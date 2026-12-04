"""Session-only synthetic worksheets. No persistent records or retrieval."""
from copy import deepcopy
from cognitive import TOOLS, risk
from workspace import panels
from cloud_client import APIError
class Workspaces:
    def __init__(self,manager): self.manager=manager
    def _key(self,role,tool):
        if role not in TOOLS or tool not in TOOLS[role]: raise ValueError('Invalid workspace')
        return (role,tool)
    def read(self,role,tool):
        self.manager.require_researcher();return deepcopy(self.manager._workspace.get(self._key(role,tool),{}))
    def save(self,role,tool,data):
        self.manager.require_researcher();key=self._key(role,tool)
        if not isinstance(data,dict): raise ValueError('Invalid worksheet')
        self.manager._workspace[key]=deepcopy(data)
    def synthetic_answer(self,role,tool,question):
        self.manager.require_researcher();self._key(role,tool)
        if not isinstance(question,str) or not question.strip() or len(question)>2000: raise ValueError('Enter a synthetic question (1–2000 characters)')
        return {'question':question,'answer':'Synthetic demonstration only: inspect the sample component and record observations. No actual document retrieval or model inference occurred.','reference':'SYNTHETIC-001 (invented training example)','status':'UNVERIFIED_DEMO'}
