"""Local security prototype. No remote deployment or retrieval enabled."""
import hashlib, hmac, secrets, sqlite3, time, json, os, threading
from contextlib import contextmanager
from pathlib import Path
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.concurrency import run_in_threadpool

@contextmanager
def db(path):
    c=sqlite3.connect(path,timeout=5)
    try:
        with c: yield c
    finally: c.close()

def password_hash(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)

def initialize(path):
    with db(path) as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,salt BLOB,hash BLOB,role TEXT);
        CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY,owner TEXT,action TEXT,reference TEXT,status TEXT);
        CREATE TABLE IF NOT EXISTS risks(id INTEGER PRIMARY KEY,owner TEXT,issue TEXT,likelihood INTEGER,severity INTEGER);
        CREATE TABLE IF NOT EXISTS capa(id INTEGER PRIMARY KEY,owner TEXT,action TEXT,reference TEXT,responsible TEXT,status TEXT,note TEXT);
        CREATE TABLE IF NOT EXISTS audit(at INTEGER,user TEXT,event TEXT);''')

def add_user(path,name,password,role):
    if not name.isascii() or not name.isalnum() or len(name)>40 or len(password)<16 or len(password)>128 or role not in ('reviewer','researcher'): raise ValueError('Invalid account')
    salt=secrets.token_bytes(32)
    with db(path) as c: c.execute('INSERT INTO users VALUES(?,?,?,?)',(name,salt,password_hash(password,salt),role))

def create_app(path, clock=time.monotonic):
    initialize(path); sessions={}; limits={}; lock=threading.Lock(); dummy=secrets.token_bytes(32)
    def reply(data,code=200): return JSONResponse(data,status_code=code,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'})
    def audit(user,event):
        with db(path) as c: c.execute('INSERT INTO audit VALUES(?,?,?)',(int(time.time()),user,event))
    def rate(key,maximum,period):
        with lock:
            now=clock(); old=[t for t in limits.get(key,[]) if now-t<period]
            if len(old)>=maximum: return False
            limits[key]=old+[now]; return True
    async def body(req):
        if req.headers.get('content-type','').split(';')[0]!='application/json': raise ValueError()
        b=bytearray()
        async for chunk in req.stream():
            if len(b)+len(chunk)>16384: raise ValueError()
            b.extend(chunk)
        d=json.loads(b)
        if not isinstance(d,dict): raise ValueError()
        return d
    def identity(req):
        token=req.headers.get('authorization','')
        if not token.startswith('Bearer ') or len(token)>100: return None
        key=hashlib.sha256(token[7:].encode()).digest()
        with lock:
            s=sessions.get(key)
            if s and s[2]>clock(): return key,s[0],s[1]
            sessions.pop(key,None)
        return None
    async def login(req):
        if not rate('login',10,60): return reply({'error':'rate_limited'},429)
        try:
            d=await body(req); n=d['username']; p=d['password']
            if set(d)!={'username','password'} or not isinstance(n,str) or not isinstance(p,str) or len(n)>40 or len(p)>128: raise ValueError()
        except (ValueError,KeyError,TypeError): return reply({'error':'invalid'},400)
        def verify():
            with db(path) as c: row=c.execute('SELECT salt,hash,role FROM users WHERE name=?',(n,)).fetchone()
            calculated=password_hash(p,row[0] if row else dummy)
            return row if hmac.compare_digest(calculated,row[1] if row else dummy) and row else None
        row=await run_in_threadpool(verify)
        if not row: audit('anonymous','login_denied'); return reply({'error':'unauthorized'},401)
        token=secrets.token_urlsafe(32)
        with lock:
            now=clock()
            for k in list(sessions):
                if sessions[k][2]<=now or sessions[k][0]==n: del sessions[k]
            sessions[hashlib.sha256(token.encode()).digest()]=(n,row[2],now+1800)
        audit(n,'login'); return reply({'token':token,'expires_in':1800,'role':row[2]})
    async def protected(req):
        ident=identity(req)
        if not ident: return reply({'error':'unauthorized'},401)
        key,user,role=ident
        if not rate('user:'+user,60,60): return reply({'error':'rate_limited'},429)
        p=req.url.path
        if p=='/logout':
            with lock: sessions.pop(key,None)
            audit(user,'logout'); return reply({'status':'logged_out'})
        if p=='/status': return reply({'username':user,'role':role,'retrieval_allowed':False,'public_deployment_allowed':False,'status':'BLOCKED_PENDING_SECURITY_ACCEPTANCE'})
        if p=='/ask': audit(user,'retrieval_denied'); return reply({'error':'document_authorization_not_approved'},403)
        if role!='researcher': audit(user,'permission_denied'); return reply({'error':'forbidden'},403)
        if p in ('/risks','/capa','/capa/update','/report'):
            if req.method=='POST':
                try:
                    d=await body(req)
                    def textfield(k):
                        v=d[k]
                        if not isinstance(v,str) or not v.strip() or len(v)>1000 or any(ord(x)<32 for x in v): raise ValueError()
                        return v.strip()
                    if p=='/risks':
                        if set(d)!={'issue','likelihood','severity'} or any(type(d[k]) is not int or not 1<=d[k]<=5 for k in ('likelihood','severity')): raise ValueError()
                        with db(path) as c: c.execute('INSERT INTO risks(owner,issue,likelihood,severity) VALUES(?,?,?,?)',(user,textfield('issue'),d['likelihood'],d['severity']))
                    elif p=='/capa':
                        if set(d)!={'action','reference','responsible','reviewed'} or d['reviewed'] is not True: raise ValueError()
                        with db(path) as c: c.execute('INSERT INTO capa(owner,action,reference,responsible,status,note) VALUES(?,?,?,?,?,?)',(user,textfield('action'),textfield('reference'),textfield('responsible'),'Open',''))
                    elif p=='/capa/update':
                        if set(d)!={'id','status','note'} or type(d['id']) is not int or d['status'] not in ('Open','In progress','Closed'): raise ValueError()
                        note=textfield('note')
                        with db(path) as c:
                            if c.execute('UPDATE capa SET status=?,note=? WHERE id=? AND owner=?',(d['status'],note,d['id'],user)).rowcount!=1: return reply({'error':'not_found'},404)
                    else: return reply({'error':'invalid'},400)
                except (ValueError,KeyError,TypeError): return reply({'error':'invalid'},400)
                audit(user,'record_updated');return reply({'status':'saved'},201)
            with db(path) as c:
                risks=[dict(zip(('id','issue','likelihood','severity'),r)) for r in c.execute('SELECT id,issue,likelihood,severity FROM risks WHERE owner=? ORDER BY id',(user,))]
                capa=[dict(zip(('id','action','reference','responsible','status','note'),r)) for r in c.execute('SELECT id,action,reference,responsible,status,note FROM capa WHERE owner=? ORDER BY id',(user,))]
            if p=='/report': audit(user,'export_report');return reply({'risks':risks,'capa':capa,'notice':'User-entered records only; no retrieved evidence'})
            return reply({'risks':risks} if p=='/risks' else {'capa':capa})
        if p=='/actions' and req.method=='POST':
            try:
                d=await body(req)
                if set(d)!={'action','reference'} or any(not isinstance(v,str) or not v.strip() or len(v)>1000 for v in d.values()): raise ValueError()
            except (ValueError,TypeError): return reply({'error':'invalid'},400)
            with db(path) as c: i=c.execute('INSERT INTO actions(owner,action,reference,status) VALUES(?,?,?,?)',(user,d['action'],d['reference'],'Open')).lastrowid
            audit(user,'action_created'); return reply({'id':i},201)
        with db(path) as c: rows=c.execute('SELECT id,action,reference,status FROM actions WHERE owner=? ORDER BY id',(user,)).fetchall()
        if p=='/export': audit(user,'export_json')
        return reply({'actions':[dict(zip(('id','action','reference','status'),r)) for r in rows]})
    return Starlette(routes=[Route('/login',login,methods=['POST']),Route('/logout',protected,methods=['POST']),Route('/status',protected),Route('/ask',protected,methods=['POST']),Route('/actions',protected,methods=['GET','POST']),Route('/export',protected),Route('/risks',protected,methods=['GET','POST']),Route('/capa',protected,methods=['GET','POST']),Route('/capa/update',protected,methods=['POST']),Route('/report',protected)])

def live_app():
    return create_app(Path(__file__).resolve().parent/'private'/'gateway.sqlite3')
