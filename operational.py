import sqlite3, csv, io, re
from contextlib import closing
from datetime import datetime, timezone
from roles import ROLES
class Register:
 def __init__(self,path):
  self.path=path
  with closing(sqlite3.connect(path)) as c, c:
   c.execute('CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, role TEXT NOT NULL, action TEXT NOT NULL, owner TEXT NOT NULL, reference TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL)')
 def add(self,role,action,owner,reference):
  if role not in ROLES or not all(isinstance(x,str) and x.strip() for x in (action,owner,reference)): raise ValueError('Role, action, owner and reference required')
  with closing(sqlite3.connect(self.path)) as c,c:
   c.execute('INSERT INTO actions(role,action,owner,reference,created) VALUES(?,?,?,?,?)',(role,action.strip(),owner.strip(),reference.strip(),datetime.now(timezone.utc).isoformat()))
 def rows(self,role):
  if role not in ROLES: raise ValueError('Invalid role')
  with closing(sqlite3.connect(self.path)) as c:
   c.row_factory=sqlite3.Row
   return [dict(r) for r in c.execute('SELECT * FROM actions WHERE role=? ORDER BY id DESC',(role,))]
 def update(self,role,id,done):
  if role not in ROLES or type(done) is not bool: raise ValueError('Invalid update')
  with closing(sqlite3.connect(self.path)) as c,c:
   if c.execute('UPDATE actions SET done=? WHERE id=? AND role=?',(int(done),id,role)).rowcount!=1: raise ValueError('Action not found in role')
def csv_report(rows):
 out=io.StringIO(); fields=['id','role','action','owner','reference','done','created']; w=csv.DictWriter(out,fieldnames=fields);w.writeheader()
 for r in rows:
  w.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in r.items()})
 return out.getvalue()
def sections(answer):
 # Only explicit headings are parsed; never invent missing findings.
 names={'summary':'Summary','causes':'Potential causes','checks':'Verification checks','actions':'Suggested actions','gaps':'Information gaps','requirements':'Documented requirements','alternatives':'Alternatives'}
 result={}; current=None
 for line in answer.splitlines():
  m=re.match(r'^\s*(?:\*\*)?(summary|causes|checks|actions|gaps|requirements|alternatives)\s*:\s*(?:\*\*)?(.*)$',line,re.I)
  if m:
   current=names[m[1].lower()];result.setdefault(current,[]).append(m[2])
  elif current: result[current].append(line)
 return {k:'\n'.join(v).strip() for k,v in result.items() if '\n'.join(v).strip()}
