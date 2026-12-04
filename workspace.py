"""Pure workspace routing, independent of Streamlit and inference."""
def matching(history, mode, role, analysis):
    return [x for x in history if (x['mode'],x['role'],x['analysis']) == (mode,role,analysis)]

def panels(tool):
    return {'fishbone':tool in ('Root cause analysis','Failure diagnosis'), 'why':tool=='5 Whys analysis','capa':tool=='Corrective actions','risk':tool=='Risk analysis','checklist':tool in ('Maintenance checklist','Process checklist')}
