from operational import Register
from contextlib import closing
import sqlite3,datetime,csv,io
from roles import ROLES
KINDS=('Investigation','Correction','Corrective action','Preventive action','Effectiveness verification')
STATES=('Open','In progress','Closed')
class ProfessionalRegister(Register):
 def __init__(self,path):
  super().__init__(path)
  with closing(sqlite3.connect(path)) as c,c:
   c.execute('CREATE TABLE IF NOT EXISTS details(id INTEGER PRIMARY KEY, kind TEXT, due TEXT, priority TEXT, status TEXT, verification TEXT)')
   c.execute('CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, action_id INTEGER, event TEXT, at TEXT)')
 def add(self,role,action,owner,reference,kind='Investigation',due='',priority='Medium'):
  if role not in ROLES or not all(isinstance(x,str) and x.strip() for x in (action,owner,reference)): raise ValueError('Role, action, owner and reference required')
  if kind not in KINDS or priority not in ('Low','Medium','High','Critical'): raise ValueError('Invalid classification')
  if due: datetime.date.fromisoformat(due)
  with closing(sqlite3.connect(self.path)) as c,c:
   now=datetime.datetime.now(datetime.timezone.utc).isoformat(); i=c.execute('INSERT INTO actions(role,action,owner,reference,created) VALUES(?,?,?,?,?)',(role,action.strip(),owner.strip(),reference.strip(),now)).lastrowid
   c.execute('INSERT INTO details VALUES(?,?,?,?,?,?)',(i,kind,due,priority,'Open','')); c.execute('INSERT INTO audit(action_id,event,at) VALUES(?,?,?)',(i,'Created',now))
 def rows(self,role):
  if role not in ROLES: raise ValueError('Invalid role')
  with closing(sqlite3.connect(self.path)) as c:
   c.row_factory=sqlite3.Row
   return [dict(r) for r in c.execute('SELECT a.*,d.kind,d.due,d.priority,d.status,d.verification FROM actions a JOIN details d ON a.id=d.id WHERE role=? ORDER BY a.id DESC',(role,))]
 def set_status(self,role,i,status,verification=''):
  if role not in ROLES or status not in STATES or (status=='Closed' and not verification.strip()): raise ValueError('Closing requires a human verification note')
  with closing(sqlite3.connect(self.path)) as c,c:
   if not c.execute('SELECT 1 FROM actions WHERE id=? AND role=?',(i,role)).fetchone(): raise ValueError('Action not found')
   c.execute('UPDATE details SET status=?,verification=? WHERE id=?',(status,verification,i)); c.execute('UPDATE actions SET done=? WHERE id=?',(int(status=='Closed'),i)); c.execute('INSERT INTO audit(action_id,event,at) VALUES(?,?,?)',(i,status,datetime.datetime.now(datetime.timezone.utc).isoformat()))
 def audit_rows(self,role):
  if role not in ROLES: raise ValueError("Invalid role")
  with closing(sqlite3.connect(self.path)) as c:
   c.row_factory=sqlite3.Row
   return [dict(r) for r in c.execute("SELECT t.action_id,t.event,t.at FROM audit t JOIN actions a ON a.id=t.action_id WHERE a.role=? ORDER BY t.id DESC",(role,))]
 def update(self,role,id,done):
  raise ValueError('Use reviewed status workflow')
def export_csv(rows):
 fields=['id','role','action','owner','reference','kind','due','priority','status','verification','done','created']; out=io.StringIO(); w=csv.DictWriter(out,fieldnames=fields);w.writeheader()
 for r in rows: w.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in r.items()})
 return out.getvalue()
