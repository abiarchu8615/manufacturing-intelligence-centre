import unittest,secrets
from unittest.mock import patch
from actual_client import ActualClient
from benchmark_view import load,DATA
from client import APIError
class Tests(unittest.TestCase):
 def test_benchmark(self):
  rows=load('configuration_weighted_ranking.csv'); self.assertEqual(len(rows),16); self.assertEqual(next(r for r in rows if r['rank']=='1')['configuration_id'],'C02'); self.assertEqual(len(list(DATA.iterdir())),18)
 def test_host(self):
  with self.assertRaises(APIError):ActualClient(secrets.token_urlsafe(32),'evil.example')
 def test_client(self):
  c=ActualClient(secrets.token_urlsafe(32),'maude-unbreathed-invigoratedly.ngrok-free.dev'); token=secrets.token_urlsafe(32); calls=[]
  q=dict(question='Welding checks?',mode='original_c02',role=None,analysis='Knowledge Q&A')
  def request(path,body=None):
   calls.append(path)
   if path=='/login':return dict(token=token,role='researcher',expires_in=1800)
   if path=='/status':return dict(username='Researcher',role='researcher',remote_inference_allowed=True,public_deployment_allowed=False)
   if path=='/logout':return dict(status='logged_out')
   if path=='/submit':return dict(job_id=token,state='processing')
   return dict(state='complete',result=dict(status='SUCCESS',answer='Check material.',mode=q['mode'],role=None,sources=[dict(number=i,document_id='DOC-0001',chunk_id=f'DOC-0001_F{i}') for i in range(1,6)],truncated=True))
  c._request=request; c.login('Researcher','unused')
  with patch('actual_client.time.sleep'):self.assertTrue(c.call('ask',q)['truncated'])
  c.logout(); self.assertEqual(calls.count('/submit'),1); self.assertIsNone(c._token)
if __name__=='__main__':unittest.main()
