class APIError(Exception): pass
def payload(q,mode,role,analysis,caps):
    if not isinstance(q,str) or not q.strip() or len(q)>2000 or mode not in caps['modes']: raise APIError('Invalid question or mode')
    if mode=='original_c02': role=None; analysis='Knowledge Q&A'
    elif mode!='enhanced_expert' or analysis not in caps['roles'].get(role,[]): raise APIError('Unsupported analysis')
    return dict(question=q,mode=mode,role=role,analysis=analysis)
