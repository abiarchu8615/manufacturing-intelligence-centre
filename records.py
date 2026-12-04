"""Synthetic persistent register. Identity comes exclusively from validated session."""
import sqlite3, json, uuid
from datetime import datetime, timezone, date
from contextlib import closing, contextmanager
from cognitive import risk
from cloud_client import APIError

class Records:
    def __init__(self,path,manager):
        self.path=path; self.manager=manager
        with self.db() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, owner TEXT NOT NULL, record_id TEXT, event TEXT NOT NULL, at TEXT NOT NULL);''')
    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path,timeout=5)) as c:
            with c: yield c
    def actor(self): return self.manager.require_researcher()['username']
    @staticmethod
    def text(v):
        if not isinstance(v,str) or not v.strip() or len(v)>1000 or any(ord(x)<32 for x in v): raise ValueError('Invalid text')
        return v.strip()
    def event(self,c,u,i,e): c.execute('INSERT INTO events(owner,record_id,event,at) VALUES(?,?,?,?)',(u,i,e,datetime.now(timezone.utc).isoformat()))
    def create(self,kind,payload):
        u=self.actor()
        if kind=='risk':
            if set(payload)!={'issue','likelihood','severity','mitigation'}: raise ValueError('Invalid fields')
            l,s=payload['likelihood'],payload['severity']
            if any(type(x) is not int or not 1<=x<=5 for x in (l,s)): raise ValueError('Invalid rating')
            score,label=risk(l,s); d={'issue':self.text(payload['issue']),'likelihood':l,'severity':s,'score':score,'classification':label,'mitigation':self.text(payload['mitigation'])}
        elif kind=='capa':
            if set(payload)!={'action','responsible','priority','due','reference'}: raise ValueError('Invalid fields')
            d={k:self.text(v) for k,v in payload.items()}; date.fromisoformat(d['due'])
            if d['priority'] not in ('Low','Medium','High','Critical') or not d['reference'].startswith('SYNTHETIC-'): raise ValueError('Invalid priority or reference')
            d.update(status='Open',closure='')
        else: raise ValueError('Invalid kind')
        i=uuid.uuid4().hex
        with self.db() as c:
            c.execute('INSERT INTO records VALUES(?,?,?,?)',(i,u,kind,json.dumps(d)));self.event(c,u,i,'created')
        return i
    def list(self):
        u=self.actor()
        with self.db() as c: return self.rows(c,u)
    def rows(self,c,u): return [dict(id=i,kind=k,**json.loads(p)) for i,k,p in c.execute('SELECT id,kind,payload FROM records WHERE owner=? ORDER BY id',(u,))]
    def transition(self,i,status,note):
        u=self.actor(); note=self.text(note)
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); row=c.execute('SELECT payload FROM records WHERE id=? AND owner=? AND kind=?',(i,u,'capa')).fetchone()
            if not row: raise APIError('Record not found')
            d=json.loads(row[0]); allowed={'Open':'In progress','In progress':'Closed'}
            if allowed.get(d['status'])!=status: raise ValueError('Invalid transition')
            d['status']=status;d['closure']=note if status=='Closed' else '';d['progress_note']=note
            c.execute('UPDATE records SET payload=? WHERE id=? AND owner=?',(json.dumps(d),i,u));self.event(c,u,i,'transition:'+status)
    def history(self):
        u=self.actor()
        with self.db() as c: return self.events(c,u)
    def events(self,c,u): return [dict(seq=s,record_id=i,event=e,at=t) for s,i,e,t in c.execute('SELECT seq,record_id,event,at FROM events WHERE owner=? ORDER BY seq',(u,))]
    def export(self):
        u=self.actor()
        with self.db() as c:
            self.event(c,u,None,'export');return json.dumps({'notice':'Synthetic records only','owner':u,'records':self.rows(c,u),'audit':self.events(c,u)},indent=2)
