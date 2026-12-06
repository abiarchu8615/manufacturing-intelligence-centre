"""Local editable worksheets, independent of generation success."""
import json
from visuals import CATEGORIES,candidates,why_rows
from operational import sections
from professional import fishbone_svg,heatmap
from cognitive import risk
from workspace import panels
from capa_store import KINDS
from refinement import suggestions, report

def show_svg(st, svg):
    # Explicit dimensions for Streamlit's SVG image handling.
    svg=svg.replace('width="100%"','width="1000" height="500"' if '6M hypothesis' in svg else 'width="570" height="490"',1)
    st.image(svg, width='stretch')

def latest_success(history):
    return next((x for x in reversed(history) if x['result'].get('status')=='SUCCESS'),None)

def render(st, scope, role, tool, history, register):
    flags=panels(tool)
    if not any(flags.values()): return
    key='worksheet_'+scope
    saved=st.session_state.setdefault('worksheet_values',{}).setdefault(scope,{})
    def widget(method,label,name,**kwargs):
        k=key+'_'+name
        if k not in st.session_state and name in saved: st.session_state[k]=saved[name]
        def remember(): saved[name]=st.session_state[k]
        value=method(label,key=k,on_change=remember,**kwargs)
        saved[name]=value
        return value
    item=latest_success(history)
    st.subheader('Cognitive investigation workspace')
    problem=widget(st.text_input,'Problem under investigation','problem')
    if not problem and item: problem=item['question']
    if item and problem.strip()!=item['question'].strip():
        st.warning('Different investigation problem: previous fixture suggestions withheld. Ask using this exact problem to link evidence.')
        item=None
    r=item['result'] if item else {}; src=r.get('sources',[])
    proposed=suggestions(r.get('answer',''),src)
    approved=[]
    if item:
        st.caption('Candidate extraction from synthetic fixture; category review required. No retrieved evidence.')
        for i,c in enumerate(proposed):
            with st.container(border=True):
                st.text(c['text']); st.caption(c['kind']+' | '+(', '.join(x['chunk_id'] for x in c['references']) or 'No explicit evidence link'))
                if widget(st.checkbox,'Select for investigation',item['visual_id']+'_accept'+str(i)):
                    approved.append(c)
    else: st.info('Manual worksheet available; no matching fixture response.')
    if flags['fishbone']:
        groups={c:[] for c in CATEGORIES}
        for i,c in enumerate(approved):
            if c['kind']!='cause': continue
            options=['Unassigned',*CATEGORIES]
            cat=widget(st.selectbox,'Review category: '+c['text'],f"{item['visual_id']}_category{i}_{c['text']}",options=options,index=options.index(c['category']))
            if cat in groups: groups[cat].append(c['text'])
        for cat in CATEGORIES:
            extra=widget(st.text_area,cat+' — reviewed hypotheses',cat)
            groups[cat].extend(x.strip() for x in extra.splitlines() if x.strip())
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
        for i,c in enumerate(approved):
            if c['kind']=='check': widget(st.checkbox,c['text'],item['visual_id']+'_check_'+str(i))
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
