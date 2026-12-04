"""Cloud-safe adaptation of V2.4.1 worksheets; no inference or local CAPA access."""
from professional import fishbone_svg, heatmap
from visuals import CATEGORIES, why_rows
from cognitive import risk
from workspace import panels

def show_svg(st, svg):
    svg=svg.replace('width="100%"','width="1000" height="500"' if '6M hypothesis' in svg else 'width="570" height="490"',1)
    st.image(svg,width='stretch')

def render(st,tool,q,data,prefix):
    flags=panels(tool)
    if flags['fishbone']:
        groups={c:st.text_area(c+' — hypotheses',value=data.get(c,''),key=prefix+c).splitlines() for c in CATEGORIES}
        for c,v in groups.items(): data[c]='\n'.join(v)
        show_svg(st,fishbone_svg(q or 'Problem not specified',groups))
        st.caption('Unverified hypotheses; not confirmed causes.')
    if flags['why']:
        vals=[]
        for i in range(5):
            k='why'+str(i);data[k]=st.text_input('Why '+str(i+1),value=data.get(k,''),key=prefix+k);vals.append(data[k])
        for row in why_rows(vals):
            with st.container(border=True): st.write(f"Why {row['Step']}");st.text(row['Hypothesis'])
            if row['Step']<5: st.caption('↓ Investigate further')
    if flags['risk']:
        l=st.selectbox('Likelihood',range(1,6),index=data.get('l',3)-1,key=prefix+'l');s=st.selectbox('Severity',range(1,6),index=data.get('s',3)-1,key=prefix+'s')
        data.update(l=l,s=s);n,label=risk(l,s);st.metric('Human-rated synthetic risk',f'{n}/25',label);show_svg(st,heatmap(l,s))
    if flags['checklist']:
        total=count=0
        for i in range(5):
            k='check'+str(i);d='done'+str(i);data[k]=st.text_input('Check '+str(i+1),value=data.get(k,''),key=prefix+k);data[d]=st.checkbox('Completed',value=data.get(d,False),key=prefix+d,disabled=not data[k].strip()) and bool(data[k].strip());total+=bool(data[k].strip());count+=data[d]
        st.progress(count/total if total else 0.0,text=f'{count}/{total} entered checks completed — not approval')
    if flags['capa']:
        st.write('Identify → Investigate → Correct → Prevent → Verify')
        for k,label in [('action','Proposed action'),('owner','Synthetic responsible person'),('evidence','Verification plan')]: data[k]=st.text_input(label,value=data.get(k,''),key=prefix+k)
        st.caption('Session-only draft. Use CAPA action centre to create a synthetic record.')
    return data
