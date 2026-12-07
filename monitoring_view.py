import json
from pathlib import Path
from controls import citations

def load_data():
    return json.loads(Path(__file__).with_name('monitoring_data.json').read_text(encoding='utf-8'))

def session_metrics(history):
    rows=[]
    for item in history:
        r=item['result']; success=r.get('status')=='SUCCESS'
        valid,invalid=citations(r.get('answer',''),r.get('sources',[])) if success else ([],[])
        rows.append(dict(analysis=item['analysis'],seconds=round(item['wall_seconds'],2),status=r.get('status'),incomplete_warning=(r.get('truncated') is not False) if success else None,explicit_valid_citation=bool(valid) if success else None,invalid_citation=bool(invalid) if success else None))
    return rows

def render_monitoring(st, history, info):
    st.header('Monitoring & Maintenance')
    st.caption('Historical evidence: 7 December 2026. Not continuous telemetry or production SLA.')
    try: d=load_data()
    except (OSError,ValueError): st.error('Monitoring evidence unavailable.'); return
    b=d['baseline'];q=d['quality_summary'];i=d['integrity']
    for col,(label,value) in zip(st.columns(4), [('Observed readiness',f"{b['observed_readiness_percent']}%"),('Health latency',f"{b['health_latency_average_ms']} ms"),('Available RAM',f"{b['ram_average_available_gb']} GB"),('Security checks',f"{sum(x['result']=='PASS' for x in d['security'])}/{len(d['security'])}")]): col.metric(label,value)
    st.caption(f"Idle local observations: {b['monitoring_start']} to {b['monitoring_end']}")
    st.line_chart(d['health'],x='sample',y='cpu_percent');st.line_chart(d['health'],x='sample',y='available_ram_gb');st.line_chart(d['health'],x='sample',y='health_latency_ms')
    st.warning(f"Available RAM below 2 GB in {b['low_ram_samples']} of {b['total_samples']} samples.")
    st.subheader('Historical RAG quality');st.bar_chart(d['quality'],x='analysis',y='response_seconds');st.dataframe(d['quality']);st.json(q)
    st.caption('Citation presence is not semantic grounding. Enhanced mode is not benchmark validated.')
    st.subheader('Current selected-role session'); rows=session_metrics(history)
    if rows: st.dataframe(rows);st.bar_chart(rows,y='seconds')
    else: st.info('No recorded responses in this role session.')
    st.caption('Session records exclude failed transport attempts; no persistent event collection.')
    st.subheader('Security and integrity');st.dataframe(d['security']);st.json(i)
    st.caption('Historical startup verification, not a fresh checksum audit. Selected endpoint tests are not penetration testing.')
    st.subheader('Current connection metadata');st.write({k:info[k] for k in ('integrity','version') if k in info})
    st.subheader('Maintenance');st.markdown('Review memory pressure, incomplete answers and citation warnings. Check gateway authentication and backend readiness before inference. Preserve C02 assets; back up and test before updates. Roll back the frontend if a release fails. Do not automatically resubmit inference.')
    st.download_button('Export aggregate monitoring evidence',json.dumps({'historical':d,'selected_role_session':rows},indent=2),'monitoring_report.json','application/json')
