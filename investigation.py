"""Pure investigation state helpers. No model or network calls."""
import hashlib,json
from visuals import CATEGORIES

def latest_success(history):
    # A failed new request must not revive the previous investigation.
    return history[-1] if history and history[-1]['result'].get('status')=='SUCCESS' else None

def investigation_scope(scope,history):
    return scope+'_'+(history[-1]['visual_id'] if history else 'manual')

def review_signature(problem,reviewed,manual):
    return hashlib.sha256(json.dumps([problem,reviewed,manual],sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def approved_groups(reviewed,manual,approved):
    groups={c:[] for c in CATEGORIES}
    if approved:
        for row in reviewed:
            if row['kind']=='cause' and row['category'] in groups:
                groups[row['category']].append(row['text'])
        for cat in groups:
            groups[cat].extend(x.strip() for x in manual.get(cat,'').splitlines() if x.strip())
            groups[cat]=list(dict.fromkeys(groups[cat]))
    return groups
