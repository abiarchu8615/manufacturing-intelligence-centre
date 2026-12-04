from pathlib import Path
from datetime import date
import streamlit as st
from records import Records
from cloud_client import APIError

def render_register(manager, demo, tab):
    from dashboard import database_path
    from professional import heatmap
    from visual_ui import show_svg
    from cognitive import risk
    r=Records(database_path(demo),manager)
    st.header('Session-local synthetic registers')
    st.caption('Synthetic data only; discarded on sign-out or restart. Assigned responsibility is not security ownership.')
    try:
        if tab=='Risk':
            l=st.selectbox('Likelihood',range(1,6),key='ws_reg_l');s=st.selectbox('Severity',range(1,6),key='ws_reg_s')
            score,label=risk(l,s);st.metric('Risk score',score,label);show_svg(st,heatmap(l,s))
            with st.form('ws_risk_create'):
                issue=st.text_input('Synthetic issue');mit=st.text_input('Proposed mitigation')
                if st.form_submit_button('Save risk'): r.create('risk',dict(issue=issue,likelihood=l,severity=s,mitigation=mit));st.success('Saved')
        elif tab=='CAPA':
            with st.form('ws_capa_create'):
                action=st.text_input('Synthetic action');responsible=st.text_input('Assigned person');priority=st.selectbox('Priority',['Low','Medium','High','Critical']);due=st.date_input('Target date',date.today());ref=st.text_input('Synthetic reference','SYNTHETIC-001')
                if st.form_submit_button('Create CAPA'):r.create('capa',dict(action=action,responsible=responsible,priority=priority,due=due.isoformat(),reference=ref));st.success('Saved')
            from dashboard import summary
            metrics=summary(r);cols=st.columns(3)
            for col,label in zip(cols,['Open CAPA','In progress','Closed CAPA']):col.metric(label,metrics[label])
            active=[x for x in r.list() if x['kind']=='capa' and x['status']!='Closed']
            if active:
                ids={x['id']:x for x in active};i=st.selectbox('Action ID',list(ids),key='ws_record_id');target='In progress' if ids[i]['status']=='Open' else 'Closed';note=st.text_input('Progress note / closure evidence',key='ws_note')
                if st.button('Move to '+target):r.transition(i,target,note);st.rerun()
        else:
            st.dataframe(r.history());
            if st.button('Prepare authorised JSON export'):st.download_button('Download JSON',r.export(),'synthetic-register.json','application/json')
        if tab!='Audit and export':st.dataframe([x for x in r.list() if x['kind']==tab.lower()])
    except (ValueError,APIError):st.error('Invalid input or access denied')
