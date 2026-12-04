"""Human-reviewed visual worksheets; no additional model calls."""
import re
from operational import sections
CATEGORIES=('Manpower','Machine','Material','Method','Measurement','Environment')
def candidates(answer):
    body=sections(answer).get('Potential causes','')
    return [re.sub(r'^\s*(?:[-*]|\d+[.)])\s*','',x).strip() for x in body.splitlines() if x.strip()]
def references(text,sources):
    return [s for s in sources if s['number'] in {int(n) for n in re.findall(r'\bEvidence\s+(\d+)\b',text,re.I)}]
def fishbone_dot(problem,groups):
    # JSON quoting prevents DOT injection from worksheet text.
    import json
    q=lambda x:json.dumps(str(x),ensure_ascii=False)
    lines=['digraph G {','rankdir=LR; node [shape=box, style=rounded];','p [label='+q(problem)+'];']
    for i,cat in enumerate(CATEGORIES):
        lines.append(f'c{i} [label='+q(cat)+'];')
        lines.append(f'c{i} -> p;')
        for j,cause in enumerate(groups.get(cat,[])):
            lines.append(f'n{i}_{j} [label='+q(cause)+'];')
            lines.append(f'n{i}_{j} -> c{i};')
    return '\n'.join(lines+['}'])
def why_rows(values):
    if len(values)!=5: raise ValueError('Five worksheet slots required')
    return [{'Step':i+1,'Hypothesis':v.strip() or 'Unknown / not established'} for i,v in enumerate(values)]
