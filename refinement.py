"""Conservative extraction of existing model text; no inference or evidence fabrication."""
import re, html
from operational import sections
from visuals import CATEGORIES

def suggestions(answer,sources):
    out=[]; current=''; refs=[]
    for line in answer.splitlines():
        t=re.sub(r'^\s*(?:[-*]|\d+[.)])\s*','',line).strip().strip('*')
        if not t: continue
        heading=re.match(r'^(summary|causes|(?:potential|possible) causes(?: of .*?)?|checks|verification checks|actions|suggested actions|corrective actions|preventive actions|hypotheses|why\s*\d+)\s*:\s*(.*)$',t,re.I)
        if heading:
            h=heading[1].lower(); current='cause' if 'causes' in h else 'check' if 'checks' in h else 'action' if 'actions' in h else 'cause' if h=='hypotheses' else 'why' if h.startswith('why') else ''; refs=[]; t=heading[2].strip()
            if not t: continue
        if re.fullmatch(r'Evidence\s+\d+:?',t,re.I):
            refs=[int(re.search(r'\d+',t)[0])]; continue
        if re.fullmatch(r'Evidence\s+N\d+:?',t,re.I):
            refs=[]; continue
        if not heading and t.endswith(':'):
            current=''; refs=[]; continue
        if not current: continue
        nums=set(refs)|{int(n) for n in re.findall(r'\bEvidence\s+(\d+)\b',t,re.I)}
        linked=[{k:s[k] for k in ('number','document_id','chunk_id')} for s in sources if s.get('number') in nums]
        out.append(dict(kind=current,text=t,category=category(t),references=linked))
    return out

def category(t):
    t=t.lower()
    for c,pattern in [('Environment',r'humidity|oxygen contamination|welding environment'),('Machine',r'shielding gas'),('Method',r'cleaning|heat input|cooling rate'),('Measurement',r'inspect|verif|calibrat|measurement'),('Method',r'parameter|procedure|process|handling|setting'),('Manpower',r'operator|training|manpower|skill'),('Material',r'material|contamin|moisture|electrode'),('Machine',r'machine|equipment|malfunction'),('Environment',r'wind|humidity|ambient|environment')]:
        if re.search(pattern,t): return c
    return 'Unassigned'

def diagnostics(r):
    return {'truncated':r.get('truncated'),'warnings':r.get('warnings',[]),'metadata':r.get('metadata',{}),'context_diagnostics':r.get('context_diagnostics',[]),'generation_steps':r.get('generation_steps',[]),'prompt_sha256':r.get('prompt_sha256'),'generation_strategy':r.get('generation_strategy')}

def report(problem,item,worksheet,approved):
    import json
    e=html.escape
    def pre(v): return '<pre>'+e(json.dumps(v,ensure_ascii=False,indent=2))+'</pre>'
    r=item.get('result',{}) if item else {}
    return '<!doctype html><html><meta charset="utf-8"><title>Investigation report</title><style>body{font:16px Arial;max-width:950px;margin:40px auto;color:#173b63}pre{white-space:pre-wrap;background:#f4f7fb;padding:16px}h2{border-bottom:1px solid #ccc}</style><h1>Manufacturing cognitive investigation</h1><p>Research draft — not approved findings or actions. Local confidential export.</p><h2>Problem</h2><p>'+e(problem)+'</p><h2>Response</h2><pre>'+e(r.get('answer','No matching response'))+'</pre><h2>Reviewed worksheet</h2>'+pre(worksheet)+'<h2>Selected candidates (unverified)</h2>'+pre(approved)+'<h2>Retrieved references (not proof of support)</h2>'+pre([{k:s.get(k) for k in ('number','document_id','chunk_id')} for s in r.get('sources',[])])+'<h2>Diagnostics</h2>'+pre(diagnostics(r))+'</html>'
