import streamlit as st
from demo import Demo
from workspaces import Workspaces
from cognitive import TOOLS,risk
from workspace import panels
from visual_ui import render
from visuals import CATEGORIES
from cloud_client import APIError
st.set_page_config(page_title='Manufacturing Intelligence Centre',layout='wide')
st.title('Manufacturing Intelligence Centre')
st.caption('V2.6 | Stage 10G.3G | Synthetic demonstration only | Remote retrieval disabled')
st.warning('Use invented training data only. No real credentials, manufacturing records or production decisions.')
if 'demo' not in st.session_state: st.session_state.demo=Demo()
demo=st.session_state.demo;m=demo.manager
try: identity=m.validate()
except APIError: identity=None
if identity is None:
    for k in list(st.session_state):
        if k.startswith('ws_'): del st.session_state[k]
    account=st.selectbox('Synthetic account',['DemoResearcher','DemoResearcherB','DemoReviewer'])
    if st.button('Sign in to synthetic demo'):
        try: m.login(account,'synthetic-demo-only-123');st.rerun()
        except APIError: st.error('Synthetic login denied')
    st.stop()
st.sidebar.text(identity['username']+' | '+identity['role'])
if st.sidebar.button('Sign out'):
    demo.close();del st.session_state['demo']
    for k in list(st.session_state):
        if k.startswith('ws_'): del st.session_state[k]
    st.rerun()
if identity['role']!='researcher':
    st.info('Reviewer: read-only demonstration overview. No researcher worksheets or records are accessible.');st.stop()
from register_ui import render_register
from dashboard import summary, database_path
from records import Records
page=st.sidebar.radio('Navigation',['Overview','Cognitive assistant','Risk register','CAPA action centre','Evidence & reports','My workspace'],key='ws_area')
try:
    if page=='My workspace':
        st.header('My workspace');st.text(identity['username']);st.caption('Synthetic identity; session expiry and revocation enforced.');st.stop()
    if page=='Overview':
        st.header('Operational overview')
        metrics=summary(Records(database_path(demo),m))
        cols=st.columns(4)
        for col,(label,value) in zip(cols,metrics.items()): col.metric(label,value)
        st.caption('Counts are scoped to this synthetic browser session. Research assets are not hosted here.')
        st.stop()
    if page!='Cognitive assistant':
        render_register(m,demo,{'Risk register':'Risk','CAPA action centre':'CAPA','Evidence & reports':'Audit and export'}[page]);st.stop()
except (APIError,ValueError):
    st.error('Access denied or synthetic database unavailable.');st.stop()
role=st.sidebar.selectbox('Expert workspace',list(TOOLS),format_func=lambda x:{'qa':'Quality assurance','maintenance':'Maintenance','sop':'SOP & process','general':'General knowledge'}[x],key='ws_role')
tool=st.sidebar.selectbox('Analysis',list(TOOLS[role]),key='ws_tool_'+role)
w=Workspaces(m);prefix='ws_'+role+'_'+tool+'_';st.header(tool)
try:
    data=w.read(role,tool)
    q=st.text_area('Synthetic problem or question',value=data.get('question',''),max_chars=2000,key=prefix+'q')
    if st.button('Show synthetic example',key=prefix+'answer'):
        data.update(w.synthetic_answer(role,tool,q));w.save(role,tool,data)
    if 'answer' in data: st.text(data['answer']);st.caption(data['reference'])
    flags=panels(tool);data['question']=q
    render(st,tool,q,data,prefix)
    w.save(role,tool,data)
except (APIError,ValueError):
    st.error('Request denied or invalid synthetic input. No remote retrieval performed.')
