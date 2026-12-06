import re,json
NOTICE='Research prototype only. Verify against approved documents. Do not use for operational or safety decisions.'
def citations(answer,sources):
    nums=[int(x) for x in re.findall(r'\bEvidence\s+(\d+)\b',answer,re.I)]
    valid={s['number'] for s in sources}
    return sorted(set(nums)&valid),sorted(set(nums)-valid)
def ask(backend,question):
    if not isinstance(question,str) or not question.strip(): return {'status':'INVALID_INPUT','warnings':['Enter a question.']}
    try:
        r=dict(backend.ask(question)); r['warnings']=list(r.get('warnings',[]))
        if r.get('status')=='SUCCESS':
            r['ui_citations'],r['ui_invalid_citations']=citations(r['answer'],r['sources'])
            if r['ui_invalid_citations']: r['warnings'].append('Invalid evidence reference detected.')
            if r['ui_citations']: r['warnings']=[w for w in r['warnings'] if not w.startswith('No explicit model citations')]
            r['warnings'].append('Evidence references do not establish semantic support.')
            if r.get('truncated') or r['metadata']['eval_count']>=256: r['warnings'].append('Answer may be incomplete.')
        return r
    except Exception: return {'status':'CONTROLLED_FAILURE','warnings':['Backend request failed. No automatic retry.']}
def export(history): return json.dumps(history,ensure_ascii=False,indent=2)
