"""Owner-scoped dashboard summaries and isolated database location."""
from pathlib import Path

def database_path(demo):
    return Path(demo.tmp.name)/'register.sqlite3'

def summary(records):
    rows=records.list()
    return {'Risk records':sum(r['kind']=='risk' for r in rows),
            'Open CAPA':sum(r['kind']=='capa' and r['status']=='Open' for r in rows),
            'In progress':sum(r['kind']=='capa' and r['status']=='In progress' for r in rows),
            'Closed CAPA':sum(r['kind']=='capa' and r['status']=='Closed' for r in rows)}
