import unittest,secrets
from unittest.mock import patch
from actual_client import ActualClient
class Tests(unittest.TestCase):
 def test_poll(self):
  c=ActualClient(secrets.token_urlsafe(32),'maude-unbreathed-invigoratedly.ngrok-free.dev'); c._token=secrets.token_urlsafe(32); c._identity=('Researcher','researcher'); c._deadline=10**12
  q=dict(question='Welding checks?',mode='original_c02',role=None,analysis='Knowledge Q&A'); calls=[]; jid=secrets.token_urlsafe(32)
  def request(path,body=None):
   calls.append(path)
   if path=='/status':return dict(username='Researcher',role='researcher',remote_inference_allowed=True,public_deployment_allowed=False)
   if path=='/submit':return dict(job_id=jid,state='processing')
   self.assertEqual(body,{'job_id':jid})
   if calls.count('/job')==1:return dict(state='processing',result=None)
   return dict(state='complete',result=dict(status='SUCCESS',answer='Check material.',mode=q['mode'],role=None,sources=[dict(number=i,document_id='DOC-0001',chunk_id=f'DOC-0001_F{i}') for i in range(1,6)],truncated=True))
  c._request=request
  with patch('actual_client.time.sleep'):self.assertTrue(c.call('ask',q)['truncated'])
  self.assertEqual(calls.count('/submit'),1);self.assertEqual(calls.count('/job'),2)
