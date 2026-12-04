"""Separate cognitive prompt modes; no benchmark modification."""
TOOLS={
 'qa': {'Knowledge Q&A':'','Root cause analysis':'List possible causes, verification steps and evidence. Do not assert a confirmed cause.','Compliance gap analysis':'Compare reported facts with documented requirements; distinguish unknowns.','5 Whys analysis':'Draft a tentative why-chain; mark unknown causes and verification needs.', 'Decision comparison':'Compare documented alternatives and limitations; do not select an approved action.', 'Corrective actions':'Suggest investigation and corrective actions, with human approval.'},
 'maintenance': {'Knowledge Q&A':'','5 Whys analysis':'Draft a tentative why-chain; mark unknown causes and verification needs.', 'Failure diagnosis':'List possible failure causes and documented checks; distinguish unknowns.','Maintenance checklist':'List documented maintenance checks and required approvals.','Risk analysis':'Identify possible consequences and controls; do not assign risk scores.'},
 'sop': {'Knowledge Q&A':'','Process gap analysis':'Compare reported practice with documented steps; distinguish unknowns.','Process checklist':'List documented steps and verification points.','Process improvement':'Suggest documented improvements and information needed.'},
 'general': {'Knowledge Q&A':'','Concept comparison':'Compare documented concepts and limitations.','Knowledge summary':'Summarize relevant documented concepts and evidence.'}}
def instruction(role,tool):
 if role not in TOOLS or tool not in TOOLS[role]: raise ValueError('Analysis outside selected role')
 text=TOOLS[role][tool]
 return ('Analysis task: '+text+' Use short headings Summary:, Causes:, Checks:, Actions:, Gaps: as applicable, with Evidence N references. Separate facts from hypotheses. Human review required.\n') if text else ''
def risk(likelihood,severity):
 if type(likelihood) is not int or type(severity) is not int or not 1<=likelihood<=5 or not 1<=severity<=5: raise ValueError('Use integer ratings 1–5')
 n=likelihood*severity
 return n, 'Critical' if n>=17 else 'High' if n>=10 else 'Moderate' if n>=5 else 'Low'
def metrics(history):
 from collections import Counter
 c=Counter(x['result']['status'] for x in history)
 return {'Requests':len(history),'Successful responses':c['SUCCESS'],'Domain blocks':sum(c[k] for k in ('DOMAIN_REJECTED','DOMAIN_CLARIFICATION_REQUIRED','ROLE_BYPASS_BLOCKED')),'Other outcomes':len(history)-c['SUCCESS']-sum(c[k] for k in ('DOMAIN_REJECTED','DOMAIN_CLARIFICATION_REQUIRED','ROLE_BYPASS_BLOCKED'))}
