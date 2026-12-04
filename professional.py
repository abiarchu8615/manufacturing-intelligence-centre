"""Presentation helpers. No model calls or research writes."""
from cognitive import risk
from html import escape
from textwrap import wrap
from visuals import CATEGORIES
MESSAGES={'DOMAIN_REJECTED':'Question outside the selected domain. Specify the manufacturing process or select a more relevant expert role.','DOMAIN_CLARIFICATION_REQUIRED':'Please clarify the manufacturing process and the information required.','ROLE_BYPASS_BLOCKED':'This request is not permitted for the selected role. Use an available analysis method.','CONTROLLED_FAILURE':'The request failed safely. Check service readiness before manually retrying.'}
COLORS={'Low':'#a1d0ae','Moderate':'#f0db85','High':'#efad71','Critical':'#e58b8b'}
def heatmap(l,s):
 risk(l,s)
 out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 570 490" width="100%" role="img" aria-label="Risk matrix">']
 for i in range(5,0,-1):
  y=12+(5-i)*82
  out.append(f'<text x="58" y="{y+42}" text-anchor="middle" fill="#142c46">{i}</text>')
  for j in range(1,6):
   x=80+(j-1)*92; n,label=risk(i,j); selected=(i,j)==(l,s)
   out.append(f'<rect x="{x}" y="{y}" width="84" height="74" rx="9" fill="{COLORS[label]}" stroke="{"#173b63" if selected else "none"}" stroke-width="5"/><text x="{x+42}" y="{y+44}" text-anchor="middle" font-size="22" fill="#142c46" font-weight="{"bold" if selected else "normal"}">{n}</text>')
 for j in range(1,6): out.append(f'<text x="{122+(j-1)*92}" y="440" text-anchor="middle" fill="#142c46">{j}</text>')
 out.append('<text x="306" y="475" text-anchor="middle" fill="#142c46">Severity</text><text transform="translate(20 215) rotate(-90)" text-anchor="middle" fill="#142c46">Likelihood</text></svg>')
 return ''.join(out)
def fishbone_svg(problem,groups):
 # Escape every user string; full hypotheses remain visible in the worksheet.
 def txt(x,y,value,size=14): return f'<text x="{x}" y="{y}" font-size="{size}" fill="#142c46">{escape(str(value))}</text>'
 out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500" width="100%" role="img" aria-label="6M hypothesis fishbone"><rect width="1000" height="500" fill="#f4f7fb"/><path d="M40 250 H760" stroke="#173b63" stroke-width="4"/>']
 for i,cat in enumerate(CATEGORIES):
  top=i<3; x=70+(i%3)*220; y=35 if top else 320; end=x+130
  out.append(f'<path d="M{x} {100 if top else 400} L{end} 250" stroke="#4578ad" stroke-width="3"/>')
  out.append(txt(x,y,cat,18)); vals=groups.get(cat,[])
  for k,line in enumerate(wrap('; '.join(vals) if vals else 'Unknown',25)[:4]): out.append(txt(x,y+20+k*17,line))
 out.append('<rect x="760" y="190" width="230" height="120" rx="8" fill="#dce5ef"/>')
 for k,line in enumerate(wrap(problem,25)[:5]): out.append(txt(770,215+k*18,line))
 return ''.join(out)+'</svg>'
def why_flow(values):
 from visuals import why_rows
 return ''.join('<div style="border:1px solid #b8c9db;padding:12px;border-radius:8px;margin:6px 0"><strong>Why '+str(r['Step'])+'</strong><p>'+escape(r['Hypothesis'])+'</p></div>' for r in why_rows(values))
