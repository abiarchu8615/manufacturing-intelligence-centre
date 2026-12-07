"""Local editable worksheets, independent of generation success."""
import json
from visuals import CATEGORIES,candidates,why_rows
from operational import sections
from professional import fishbone_svg,heatmap
from cognitive import risk
from workspace import panels
from capa_store import KINDS
from refinement import suggestions, report
from investigation import investigation_scope, approved_groups, latest_success

def show_svg(st, svg):
    # Explicit dimensions for Streamlit's SVG image handling.
    svg=svg.replace('width="100%"','width="1000" height="500"' if '6M hypothesis' in svg else 'width="570" height="490"',1)
    st.image(svg, width='stretch')

def render(st, scope, role, tool, history, register):
    flags=panels(tool)
    if not any(flags.values()): return
    item=latest_success(history)
    scope=investigation_scope(scope, history)
    key='worksheet_'+scope
    saved=st.session_state.setdefault('worksheet_values',{}).setdefault(scope,{})
    def widget(method,label,name,**kwargs):
        k=key+'_'+name
        if k not in st.session_state and name in saved: st.session_state[k]=saved[name]
        def remember(): saved[name]=st.session_state[k]
        value=method(label,key=k,on_change=remember,**kwargs)
        saved[name]=value
        return value
    st.subheader('Cognitive investigation workspace')
    problem=widget(st.text_input,'Problem under investigation','problem',value=item['question'] if item else '')
    if not problem and item: problem=item['question']
    if item and problem.strip()!=item['question'].strip():
        st.warning('Different investigation problem: previous response suggestions withheld. Ask using this exact problem to link evidence.')
        item=None
    r=item['result'] if item else {}; src=r.get('sources',[])
    proposed=suggestions(r.get('answer',''),src)
    approved=[]
    if item:
        st.caption('Candidate extraction from actual response; category and evidence review required.')
        for i,c in enumerate(proposed):
            with st.container(border=True):
                st.text(c['text']); st.caption(c['kind']+' | '+(', '.join(x['chunk_id'] for x in c['references']) or 'No explicit evidence link'))
                if widget(st.checkbox,'Select for investigation',item['visual_id']+'_accept'+str(i)):
                    approved.append(c)
    else: st.info('Manual worksheet available; no matching response.')
    if flags['fishbone']:
        reviewed=[]
        for c in approved:
            if c['kind']!='cause': continue
            options=['Unassigned',*CATEGORIES]
            idx=proposed.index(c)
            cat=widget(st.selectbox,'Review category: '+c['text'],f"category_{idx}",options=options,index=options.index(c['category']))
            reviewed.append(dict(c,category=cat))
        manual={cat:widget(st.text_area,cat+' — reviewed hypotheses',cat) for cat in CATEGORIES}
        from investigation import review_signature
        signature=review_signature(problem,reviewed,manual)
        if saved.get('fishbone_approval')!=signature: saved.pop('fishbone_approval',None)
        if st.button('Approve reviewed hypotheses for Fishbone',key=key+'_approve'):
            saved['fishbone_approval']=signature
        valid=saved.get('fishbone_approval')==signature
        groups=approved_groups(reviewed,manual,valid)
        saved['fishbone_groups']=groups
        saved['fishbone_reviewed_candidates']=reviewed if valid else []
        st.caption('Human-reviewed hypotheses, not confirmed causes.' if valid else 'Review and approve to populate the diagram. Changes require renewed approval.')
        show_svg(st,fishbone_svg(problem or (item['question'] if item else 'Problem not specified'),groups))
        for cat,values in groups.items():
            st.write(cat);st.text('\n'.join(values) or 'Unknown')
    if flags['why']:
        st.caption('Selected cause/why candidates are investigation prompts, not an established causal chain.')
        for c in approved:
            if c['kind'] in ('cause','why'): st.text(c['text'])
        vals=[widget(st.text_input,f'Why {i+1} — hypothesis / verification needed',f'why{i}',value=([c['text'] for c in approved if c['kind']=='why']+['']*5)[i]) for i in range(5)]
        for row in why_rows(vals):
            with st.container(border=True): st.write(f"Why {row['Step']}");st.text(row['Hypothesis'])
            if row['Step']<5: st.caption('↓ Investigate further')
        st.download_button('Export investigation worksheet',json.dumps({'role':role,'why':why_rows(vals),'status':'UNVERIFIED','retrieved_sources':src},ensure_ascii=False,indent=2),'investigation.json','application/json',key=key+'_export')
    if flags['risk']:
        l=widget(st.selectbox,'Likelihood','l',options=[1,2,3,4,5],index=2)
        v=widget(st.selectbox,'Severity','s',options=[1,2,3,4,5],index=2)
        n,label=risk(l,v);st.metric('Human-rated risk',f'{n}/25');st.write(label);show_svg(st,heatmap(l,v))
    if flags['checklist']:
        for c in approved:
            if c['kind']=='check': widget(st.checkbox,c['text'],item['visual_id']+'_check_'+str(proposed.index(c)))
        count=total=0
        for i in range(5):
            check=widget(st.text_input,f'Check {i+1}',f'check{i}')
            done=widget(st.checkbox,'Completed',f'done{i}',disabled=not check.strip())
            total+=bool(check.strip());count+=bool(check.strip() and done)
        st.progress(count/total if total else 0.0,text=f'{count}/{total} entered checks completed — not approval')
    if flags['capa']:
        st.write('Identify → Investigate → Correct → Prevent → Verify')
        for c in approved:
            if c['kind']=='action': st.text('Draft candidate: '+c['text'])
        action=widget(st.text_area,'Reviewed action','action',value='\n'.join(c['text'] for c in approved if c['kind']=='action'));owner=widget(st.text_input,'Responsible person','owner')
        kind=widget(st.selectbox,'Action type','kind',options=KINDS)
        ref=widget(st.text_input,'Approved document or evidence reference','ref')
        confirm=st.checkbox('I reviewed this action and reference',key=key+'_confirm')
        if st.button('Save to action centre',key=key+'_save'):
            try:
                if not confirm: raise ValueError('Human review required')
                register.add(role,action,owner,ref,kind=kind);st.success('Action saved; approval remains required.')
            except ValueError as e: st.error(str(e))

    st.download_button('Download investigation report (HTML)',report(problem,item,saved,approved),'investigation.html','text/html',key=key+'_html')
