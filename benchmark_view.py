"""Read-only original research summaries; no score recalculation or inference."""
import csv,json
from pathlib import Path
DATA=Path(__file__).resolve().parent/'benchmark_data'
def load(name):
    with (DATA/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def overview(st):
    st.subheader('Actual RAG benchmark results')
    st.warning('Research evaluation only; not production certification. Enhanced expert responses are not benchmark validated.')
    rows=load('configuration_weighted_ranking.csv')
    c=next(r for r in rows if r['configuration_id']=='C02')
    for col,label,value in zip(st.columns(4),['Configurations','Selected configuration','Composite score','Mean valid response time'],[len(rows),'C02',f"{float(c['composite_score']):.4f}",f"{float(c['response_time_valid_seconds']):.2f} s"]): col.metric(label,value)
    st.bar_chart({'Configuration':[r['configuration_id'] for r in rows],'Composite score':[float(r['composite_score']) for r in rows]},x='Configuration',y='Composite score')
    st.dataframe(rows,hide_index=True)
    st.caption('Source: original weighted ranking. Missingness and strict hallucination rates remain part of the research limitations.')
def evidence(st):
    st.subheader('Accepted research evidence')
    files=sorted(DATA.glob('*.csv'))
    name=st.selectbox('Research result table',[p.name for p in files],key='benchmark_table')
    st.dataframe(load(name),hide_index=True)
    with st.expander('Original selection summary'):
        st.json(json.loads((DATA/'stage7_final_configuration_selection_summary.json').read_text(encoding='utf-8-sig')))
