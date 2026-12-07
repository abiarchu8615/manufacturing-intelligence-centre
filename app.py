import os,sys,json,time
from pathlib import Path
import streamlit as st
from client import APIError,payload
from actual_client import TemporaryConnectionError,InferenceError
from controls import export,NOTICE
HERE=Path(__file__).resolve().parent
from roles import Mode,Selection,ROLES
from cognitive import TOOLS, risk, metrics
from operational import sections
from capa_store import ProfessionalRegister as Register, export_csv as csv_report, KINDS, STATES
from professional import heatmap, MESSAGES
from visual_ui import render, show_svg
from uuid import uuid4
from workspace import matching
from auth_ui import KEY
from auth_ui import gate
from benchmark_view import overview as benchmark_overview, evidence as benchmark_evidence
from refinement import diagnostics
from tempfile import TemporaryDirectory
from collections import Counter
st.set_page_config(page_title='Manufacturing Intelligence V2.9.6 Restricted Cloud Research',layout='wide',initial_sidebar_state='expanded')
st.markdown("""<style>
.stApp {background:#f4f7fb;color:#142c46} [data-testid="stMetric"] {background:white;border:1px solid #dce5ef;border-radius:12px;padding:14px} [data-testid="stSidebar"] {background:#eaf0f7} .mic-banner {background:#142c46;color:white;padding:24px;border-radius:14px;margin-bottom:16px} .mic-banner h1 {color:white;margin:0;font-size:30px} .mic-banner p {color:#dce5ef;margin:4px 0} </style><div class="mic-banner"><h1>Manufacturing Intelligence Centre</h1><p>V2.9.6 Restricted Cloud Research | Cognitive analytics &amp; operational knowledge</p></div>""",unsafe_allow_html=True)
st.caption(NOTICE)
gate(st)
try:
    client=st.session_state[KEY]
    info=client.info()
    if info['capabilities']['roles']!={k:list(v) for k,v in TOOLS.items()}: raise APIError('Capability mismatch')
except APIError as e: st.error(str(e));st.stop()
except Exception: st.error("Cloud configuration or API contract invalid.");st.stop()
st.warning('Restricted cloud research preview. Human review required. Do not submit confidential information.')
st.session_state.setdefault('history',[])
st.session_state.setdefault('actions',[])
st.session_state.setdefault('risk_records',[])
with st.sidebar:
    mode=st.radio('Operating mode',[Mode.EXPERT,Mode.ORIGINAL],format_func=lambda m:'Original C02 Benchmark Mode' if m is Mode.ORIGINAL else 'Enhanced Expert Role Mode')
    with st.expander('Technical settings & integrity'):
        st.caption('Original C02 mode uses the accepted backend.')
        if st.button('Verify protected assets'): st.write(client.info()['integrity']);st.caption('Use the separate protection audit to verify research assets.')
        if st.button('Clear conversation'):
            st.session_state.history=[]
            st.session_state.pop('worksheet_values',None)
            for k in list(st.session_state.keys()):
                if k.startswith(('worksheet_','question_')): del st.session_state[k]
            st.rerun()
role=None;analysis='Knowledge Q&A';page='Cognitive assistant'
if mode is Mode.EXPERT:
    st.session_state.setdefault('active_role','qa')
    st.caption('Select operational domain')
    for col,key in zip(st.columns(4),ROLES):
        if col.button(('General Manufacturing' if key=='general' else ROLES[key].label),key='role_'+key,width='stretch',type='primary' if st.session_state.active_role==key else 'secondary'):
            st.session_state.active_role=key;st.rerun()
    role=st.session_state.active_role
    if 'preview_tmp' not in st.session_state: st.session_state.preview_tmp=TemporaryDirectory()
    store_dir=Path(st.session_state.preview_tmp.name)
    store_dir.mkdir(exist_ok=True)
    register=Register(store_dir/'actions.sqlite3')
    actions=register.rows(role)
    history=[x for x in st.session_state.history if x['role']==role]
    for col,(name,value) in zip(st.columns(4), [('Session requests',len(history)),('Open actions',sum(not a['done'] for a in actions)),('Session risks',sum(a['role']==role for a in st.session_state.risk_records)),('Protected assets','Not verified by UI')]): col.metric(name,value)
    page=st.segmented_control('Workspace',['Overview','Cognitive assistant','Risk assessment','Action centre','Evidence & reports','Monitoring & Maintenance'],default='Overview',label_visibility='collapsed') or 'Overview'
    st.caption(ROLES[role].label+' | '+ROLES[role].instruction+' | Domain restrictions apply.')
    if page=='Cognitive assistant':
        analysis=st.radio('Analysis function',list(TOOLS[role]),horizontal=True,key='analysis_'+role)
if page=='Monitoring & Maintenance':
    from monitoring_view import render_monitoring
    render_monitoring(st, history, info)
    st.stop()
if page=='Overview':
    benchmark_overview(st)
    st.subheader('Session overview')
    for col,(name,value) in zip(st.columns(4),metrics(history).items()): col.metric(name,value)
    st.caption('Local session activity only; not benchmark or plant KPIs.')
    if history:
        from collections import Counter
        st.bar_chart(dict(Counter(x['analysis'] for x in history)))
    else: st.info('No analysis records yet. Open Cognitive assistant to begin.')
    st.bar_chart({'Status':list(STATES),'Actions':[sum(a['status']==x for a in actions) for x in STATES]},x='Status',y='Actions')
    st.bar_chart({'Risk':['Low','Moderate','High','Critical'],'Count':[sum(a['role']==role and a['classification']==x for a in st.session_state.risk_records) for x in ['Low','Moderate','High','Critical']]},x='Risk',y='Count')
    st.metric('Open actions',sum(not a['done'] for a in actions))
    st.metric('Recorded risk assessments',sum(a['role']==role for a in st.session_state.risk_records))
    st.stop()
if page=='Risk assessment':
    st.subheader('Human-rated risk assessment')
    st.warning('Illustrative matrix; use approved company criteria for actual decisions.')
    issue=st.text_input('Issue or hazard',key='risk_issue_'+role)
    left,right=st.columns(2)
    l=left.selectbox('Likelihood',[1,2,3,4,5],index=2,key='risk_l_'+role)
    v=right.selectbox('Severity',[1,2,3,4,5],index=2,key='risk_s_'+role)
    save=st.button('Record assessment',key='risk_save_'+role)
    n,label=risk(l,v); st.metric('Illustrative risk score',f'{n}/25'); st.write(label)
    show_svg(st, heatmap(l,v))
    if save and issue.strip(): st.session_state.risk_records.append(dict(role=role,issue=issue,likelihood=l,severity=v,score=n,classification=label))
    st.dataframe([a for a in st.session_state.risk_records if a['role']==role]);st.stop()
if page=='Action centre':
    st.subheader('Human-reviewed action register')
    st.caption('Identify → investigate → correct → prevent → verify. Progress is based on saved action status, not AI approval.')
    for col,status in zip(st.columns(3),STATES):
        col.metric(status,sum(a['status']==status for a in actions))
    st.progress(sum(a['status']=='Closed' for a in actions)/len(actions) if actions else 0.0,text='Recorded closure progress (not effectiveness approval)')
    for col,status in zip(st.columns(3),STATES):
        with col:
            st.subheader(status)
            for a in actions:
                if a['status']==status:
                    with st.container(border=True): st.text(a['action']);st.caption(a['owner'])
    if actions:
        st.dataframe(actions,column_order=['id','action','kind','owner','priority','status','due'],hide_index=True)
    with st.form('action'):
        action=st.text_input('Action'); owner=st.text_input('Responsible person'); ref=st.text_input('Evidence or approved document reference'); kind=st.selectbox('Action type',KINDS); due=st.date_input('Target date',value=None); priority=st.selectbox('Priority',['Low','Medium','High','Critical'],index=1); reviewed=st.checkbox('I reviewed this action and reference'); save=st.form_submit_button('Add action')
    if save:
        try:
            if not reviewed: raise ValueError('Human review required')
            register.add(role,action,owner,ref,kind,str(due or ''),priority);st.rerun()
        except ValueError as e: st.error(str(e))
    for a in actions:
        with st.container(border=True):
            st.write(a['action']);st.caption(f"Owner: {a['owner']} | Reference: {a['reference']}")
            st.caption(f"CAPA-{a['id']:06d} | {a['kind']} | {a['priority']} | Due: {a['due'] or 'Not set'}")
            with st.form(f"status_{a['id']}"):
                status=st.selectbox('Status',STATES,index=STATES.index(a['status']))
                note=st.text_input('Effectiveness / verification note',value=a['verification'])
                update=st.form_submit_button('Update status')
            if update:
                try: register.set_status(role,a['id'],status,note);st.rerun()
                except ValueError as e: st.error(str(e))
    st.warning('Research export may contain sensitive data. Do not distribute.')
    st.download_button('Export action register CSV',csv_report(actions),'actions.csv','text/csv')
    with st.expander('Local action history'):
        st.dataframe(register.audit_rows(role))
    st.caption('Temporary authenticated research workspace; no persistence.');st.stop()
if page=='Evidence & reports':
    benchmark_evidence(st)
    st.subheader('Session evidence and reports')
    records=[x for x in st.session_state.history if x['role']==role]
    for x in records:
        with st.expander(x['question']):
            for e in x['result'].get('sources',[]): st.text(f"{e['document_id']} / {e['chunk_id']}\n{e.get('excerpt','Excerpt withheld by research policy')}")
    st.warning('Research export may contain sensitive data. Do not distribute.')
    st.download_button('Export selected role session JSON',json.dumps(dict(history=records,worksheets={k:v for k,v in st.session_state.get('worksheet_values',{}).items() if k.startswith(f'enhanced_expert_{role}_')},actions=actions,risks=[a for a in st.session_state.risk_records if a['role']==role]),ensure_ascii=False,indent=2),'operational_session.json','application/json');st.stop()
st.subheader(analysis)
scope=f'{mode.value}_{role}_{analysis}'
with st.form('question_'+scope,clear_on_submit=True):
    q=st.text_area('Manufacturing question',value=st.session_state.get('worksheet_values',{}).get(scope,{}).get('problem',''),key='question_'+scope); submitted=st.form_submit_button('Ask actual RAG')
if submitted and not q.strip(): st.warning('Enter a manufacturing question.')
if submitted and q.strip():
    start=time.monotonic();sel=Selection(mode,role)
    try:
        with st.spinner('Waiting for actual RAG…'):
            progress = st.empty()
            r=client.call('ask',payload(q,mode.value,role,analysis,info['capabilities']),progress=lambda elapsed: progress.info(f'Processing actual RAG: {elapsed:.0f} seconds'))
            progress.empty()
    except (TemporaryConnectionError,InferenceError) as e:
        st.error(str(e))
        st.info('No automatic resubmission. Workspace retained; secure connection must be revalidated.')
        st.button('Revalidate secure connection')
        st.stop()
    except APIError as e:
        elapsed = time.monotonic() - start
        from auth_ui import clear_workspace
        clear_workspace(st.session_state)
        st.error(f'Request failed after {elapsed:.1f} seconds.')
        st.text(str(e))
        st.info('Sign in again. No automatic retry.')
        st.stop()
    st.session_state.history.append({'visual_id':uuid4().hex,'question':q,'mode':mode.value,'role':role,'analysis':analysis,'result':r,'wall_seconds':time.monotonic()-start})
visible=matching(st.session_state.history,mode.value,role,analysis)
if mode is Mode.EXPERT: render(st, scope, role, analysis, visible, register)
if not visible: st.info('No responses for this analysis yet.')
for item in visible:
    with st.chat_message('user'): st.text(item['question'])
    with st.chat_message('assistant'):
        r=item['result'];st.caption(f"{item['mode']} · {item['role'] or 'Knowledge Q&A'} · {item['wall_seconds']:.1f}s")
        if r['status']=='SUCCESS':
            st.text(r['answer'])
            if r.get('truncated') is not False: st.warning('Answer may be incomplete; verify against approved documents.')
            from controls import citations
            valid, invalid = citations(r['answer'],r['sources'])
            if not valid: st.warning('No explicit valid model citations; retrieved references are not proof of support.')
            if invalid: st.warning('Invalid evidence citation detected.')
            st.caption('Actual RAG research draft; retrieved references require human verification.');
            with st.expander('Technical metadata'): st.json(diagnostics(r))
        elif r['status'] in ('DOMAIN_REJECTED','DOMAIN_CLARIFICATION_REQUIRED','ROLE_BYPASS_BLOCKED'): st.warning(MESSAGES.get(r['status'],r['status']))
        else: st.error(MESSAGES.get(r['status'],r['status']))
        if r.get("context_diagnostics"):
            with st.expander("Context diagnostics and generation steps"): st.json({"strategy":r.get("generation_strategy"),"checks":r["context_diagnostics"],"steps":r.get("generation_steps",[])})
        for w in r.get('warnings',[]): st.warning(w)
        for s in r.get('sources',[]):
            with st.expander(f"Evidence {s['number']} · {s['document_id']} · {s['chunk_id']}"): st.text(s.get('excerpt','Excerpt withheld by research policy'))
        if r.get('prompt_sha256'): st.caption('Prompt SHA-256: '+r['prompt_sha256'])
st.sidebar.download_button('Export research conversation (may contain sensitive data)',export(visible),'conversation_v13.json','application/json')
