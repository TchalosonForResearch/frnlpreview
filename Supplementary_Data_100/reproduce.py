"""Reproduce descriptive analyses and four figures for the fixed 100-study corpus.

Input data are not re-annotated. This is not a review of eligibility decisions,
source-level evidence, or an independent validation of article-level coding.
Run from anywhere: python reproduce.py
"""
from pathlib import Path
import csv, json, collections
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
P=ROOT/'donnees'
FIG=ROOT/'figs'
FIG.mkdir(parents=True, exist_ok=True)

def read_csv(name, delimiter=';'):
    with (P/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=delimiter))

with (P/'corpus_100.jsonl').open(encoding='utf-8') as f:
    corpus=[json.loads(line) for line in f if line.strip()]
assert len(corpus)==100
ids=[x['study_id'] for x in corpus]
assert len(set(ids))==100, 'Duplicate study IDs in JSONL'
sources=read_csv('selection_sources.csv', ',')
selected={row['database']:int(row['selected_studies']) for row in sources}
assert sum(selected.values())==len(ids)
assert selected=={'Scopus':68,'ACL Anthology':23,'HAL':9}
assert dict(collections.Counter(r['bibliography']['source'] for r in corpus)) == selected, 'Source counts differ from individual records'
byid={r['study_id']:r for r in corpus}
# Reject non-standard availability labels rather than silently miscounting them.
availability_statuses={'Oui','Partiellement','Non','Non rapporté','Non applicable'}
for r in corpus:
    for field in ('dataset_public','code_public','model_public'):
        if r.get(field) not in availability_statuses:
            raise ValueError(f"Invalid availability status: {r['study_id']} / {field}: {r.get(field)!r}")

coding=read_csv('codage_resultats.csv', ',')
assert len(coding)==100 and set(r['study_id'] for r in coding)==set(ids)
assert len(set(r['study_id'] for r in coding))==100
coded_by_id={r['study_id']:r for r in coding}
evaluation=read_csv('evaluation_par_etude.csv')
gaps=read_csv('gaps_par_etude.csv')
limitations=read_csv('limitations_par_etude.csv')
assert len(evaluation)==8*len(ids) and len({(r['study_id'],r['pratique']) for r in evaluation})==8*len(ids)
assert all(sum(r['study_id']==sid for r in evaluation)==8 for sid in ids)
for data,field in [(evaluation,'pratique'),(gaps,'theme_id'),(limitations,'theme_id')]:
    assert {r['study_id'] for r in data}<=set(ids)
    assert len({(r['study_id'],r[field]) for r in data})==len(data)

# Four of the eight practice fields use the final audited codes.
for row in evaluation:
    assert row['valeur']==byid[row['study_id']]['evaluation_practice_coding'][row['pratique']]['valeur'], (row['study_id'],row['pratique'])
audit_mapping={'baseline_or_comparator':('comparator','comparator_evidence'),
               'temporal_split':('temporal_split','temporal_split_evidence'),
               'external_evaluation':('external_validation','external_validation_evidence'),
               'human_evaluation':('human_assessment_of_outputs','human_assessment_evidence')}
for row in evaluation:
    record=byid[row['study_id']]['evaluation_practice_coding'][row['pratique']]
    assert all(row[field]==record[field] for field in ('valeur','justification_courte','champ_source')), (row['study_id'],row['pratique'])
    if row['pratique'] in audit_mapping:
        col,evidence=audit_mapping[row['pratique']]
        audited=coded_by_id[row['study_id']]
        assert row['valeur']==audited[col], (row['study_id'],col)
        assert row['justification_courte']==audited[evidence], (row['study_id'],evidence)
        assert row['champ_source']==f"codage_resultats.csv — {evidence}; {audited['source_reference']}", (row['study_id'],col)
for row in coding:
    if row['french_result_category'] in ('F1','F2','F3','F4'):
        assert byid[row['study_id']]['evaluation_practice_coding']['quantitative_evaluation']['valeur']=='Oui', row['study_id']

category_counts=collections.Counter(r['french_result_category'] for r in coding)
category_labels=[f'F{i}' for i in range(1,7)]
assert all(c in category_labels for c in category_counts)
strict=category_counts['F1']+category_counts['F2']
broad=strict+category_counts['F3']
practices={
    'Comparator':'comparator',
    'Temporal split':'temporal_split',
    'External validation':'external_validation',
    'Human assessment of outputs':'human_assessment_of_outputs',
}
statuses=['Oui','Non rapporté','Incertain','Non','Non applicable']
practice_counts={label:collections.Counter(r[col] for r in coding) for label,col in practices.items()}
assert all(sum(practice_counts[k].values())==100 for k in practices)
strata={
    'All studies':set(ids),
    'Quantitative studies':{x['study_id'] for x in corpus if x['evaluation_practice_coding']['quantitative_evaluation']['valeur']=='Oui'},
    'Quantitative studies with multiple language entries':{x['study_id'] for x in corpus if x['evaluation_practice_coding']['quantitative_evaluation']['valeur']=='Oui' and len(x['languages'])>1},
    'Quantitative studies with one language entry':{x['study_id'] for x in corpus if x['evaluation_practice_coding']['quantitative_evaluation']['valeur']=='Oui' and len(x['languages'])==1},
    'Other studies':{x['study_id'] for x in corpus if x['evaluation_practice_coding']['quantitative_evaluation']['valeur']!='Oui'},
}
stratum_summary={}
for label,member_ids in strata.items():
    c=collections.Counter(coded_by_id[sid]['french_result_category'] for sid in member_ids)
    stratum_summary[label]={'N':len(member_ids), **{key:c[key] for key in category_labels},
                            'strict':c['F1']+c['F2'], 'broad':c['F1']+c['F2']+c['F3']}

def source_summary(group):
    subset={x['study_id'] for x in group}
    result={k:dict(collections.Counter(r[k] for r in group)) for k in
            ['year','period','task_family','method_generation_harmonized','french_role_harmonized',
             'dataset_public','code_public','model_public','legal_domain_harmonized']}
    result['jurisdiction']=dict(collections.Counter(j for r in group for j in set(r['jurisdiction'])))
    result['documents']=dict(collections.Counter(j for r in group for j in set(r['legal_document_type'])))
    result['evaluation']=dict(collections.Counter(x['pratique'] for x in evaluation if x['study_id'] in subset and x['valeur']=='Oui'))
    result['gaps']=dict(collections.Counter(x['theme_id'] for x in gaps if x['study_id'] in subset))
    result['limitations']=dict(collections.Counter(x['theme_id'] for x in limitations if x['study_id'] in subset))
    result['combinaisons']={
        'au_moins_une':sum(any(r[k]=='Oui' for k in ['dataset_public','code_public','model_public']) for r in group),
        'donnees_code':sum(r['dataset_public']==r['code_public']=='Oui' for r in group),
        'trois':sum(r['dataset_public']==r['code_public']==r['model_public']=='Oui' for r in group),
        'modele_applicable':sum(r['model_public']!='Non applicable' for r in group)
    }
    result['n']=len(group)
    return result

groups={
    'principal_100':corpus,
    'francais_central':[r for r in corpus if r['french_role_harmonized']=='Central'],
    'multilingue_important':[r for r in corpus if r['french_role_harmonized']=='Important dans une étude multilingue'],
    'recent':[r for r in corpus if r['period']=='2023–2025'],
    'avant_2023':[r for r in corpus if r['period']!='2023–2025'],
}
summary={key:source_summary(group) for key,group in groups.items()}
result={'descriptive_summary':summary,'french_results':{'strict':strict,'broad':broad,**{k:category_counts[k] for k in category_labels}},
        'french_results_by_stratum':stratum_summary,
        'evaluation_practices':{k:{status:practice_counts[k][status] for status in statuses} for k in practices}}
(ROOT/'resultats.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
with (ROOT/'resultats_F1_F6.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['stratum','N',*category_labels,'strict','broad'])
    for key,v in stratum_summary.items():w.writerow([key,v['N'],*(v[x] for x in category_labels),v['strict'],v['broad']])
with (ROOT/'resultats_pratiques.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['practice',*statuses])
    for key,v in practice_counts.items():w.writerow([key,*(v[status] for status in statuses)])

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
blue='#28617a'
colors=['#234e70','#48839c','#b2c7d0','#d3a553','#7d6655','#759568','#7a7296','#ae7871','#bfc1c4']

# Publication trend.
years=list(range(2006,2026))
year_counts=collections.Counter(r['year'] for r in corpus)
f,ax=plt.subplots(figsize=(7.1,2.4))
ax.bar(years,[year_counts[y] for y in years],color=blue,label='Included studies (n = 100)')
ax.set_xticks(years);ax.tick_params(axis='x',labelrotation=45,labelsize=8)
ax.set_ylabel('Studies');ax.set_ylim(0,max(year_counts.values())+4)
ax.legend(frameon=False,loc='upper left',ncol=2,fontsize=8)
ax.grid(axis='y',alpha=.18);f.tight_layout();f.savefig(FIG/'evolution.pdf');plt.close(f)

# Method families over time.
periods=['2006–2017','2018–2020','2021–2022','2023–2025']
methods=['Classical ML','Rule-based','Knowledge-based','Deep Learning','Transformer','Hybrid','LLM','RAG','Other']
mlabels=['Classical ML','Rule-based','Knowledge-based','Deep learning','Transformer','Hybrid','LLM','RAG','Other']
f,ax=plt.subplots(figsize=(7.1,3.0));bottom=np.zeros(4)
for i,(method,label) in enumerate(zip(methods,mlabels)):
    value=np.array([sum(r['period']==period and r['method_generation_harmonized']==method for r in corpus) for period in periods])
    ax.bar(periods,value,bottom=bottom,color=colors[i],label=label,width=.64);bottom+=value
ax.set_ylabel('Studies')
ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.13),frameon=False,fontsize=8)
ax.grid(axis='y',alpha=.15);f.tight_layout();f.savefig(FIG/'methodes.pdf',bbox_inches='tight');plt.close(f)

# Task-method cross-tabulation.
tasks=['Classification et prédiction','Extraction, entités et anonymisation',
       'Corpus, benchmarks et ressources de connaissances','Résumé et génération',
       'Recherche et similarité','Traduction et évaluation de traduction',
       'Questions-réponses','Autres tâches et évaluation du sens']
tlabels=['Classification / prediction','Extraction / anonymisation','Corpora / resources',
         'Summarisation / generation','Retrieval / similarity','Translation',
         'Question answering','Other tasks']
mat=np.array([[sum(r['task_family']==t and r['method_generation_harmonized']==method for r in corpus) for method in methods] for t in tasks])
assert int(mat.sum())==100
f,ax=plt.subplots(figsize=(7.5,3.8))
im=ax.imshow(mat,cmap='Blues',vmin=0,vmax=mat.max(),aspect='auto')
ax.set_xticks(range(len(methods)),mlabels,rotation=35,ha='right',fontsize=8)
ax.set_yticks(range(len(tasks)),tlabels);ax.tick_params(length=0)
for i in range(len(tasks)):
    for j in range(len(methods)):
        ax.text(j,i,str(mat[i,j]) if mat[i,j] else '–',ha='center',va='center',
                color='white' if mat[i,j]>=7 else '#25374a',fontsize=8)
f.colorbar(im,ax=ax,shrink=.8,label='Studies');f.tight_layout()
f.savefig(FIG/'taches_methodes.pdf');plt.close(f)

# Final audited article-level evaluation-practice codes, aligned with JSONL and extraction CSV.
practice_colors=['#2d6c75','#d0d5da','#c99c57','#834c55','#e9e9e9']
status_labels={'Oui':'Yes','Non rapporté':'Not reported','Incertain':'Uncertain',
               'Non':'No','Non applicable':'Not applicable'}
practice_names=list(practices)
f,ax=plt.subplots(figsize=(7.6,2.65));y=list(range(4));left=[0]*4
for status,color in zip(statuses,practice_colors):
    values=[practice_counts[k][status] for k in practice_names]
    ax.barh(y,values,left=left,color=color,label=status_labels[status],height=.58)
    for i,(l,v) in enumerate(zip(left,values)):
        if v>=7:ax.text(l+v/2,i,str(v),ha='center',va='center',fontsize=8,
                       color='white' if status in ('Oui','Non') else '#252525')
    left=[l+v for l,v in zip(left,values)]
ax.set_yticks(y,practice_names,fontsize=8);ax.invert_yaxis()
ax.set_xlim(0,100);ax.set_xlabel('Studies (n = 100)',fontsize=9)
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.21),ncol=5,frameon=False,fontsize=7.6)
ax.spines[['top','right','left']].set_visible(False)
f.tight_layout();f.savefig(FIG/'audit_pratiques.pdf',bbox_inches='tight');plt.close(f)
print(f'OK: {len(corpus)} studies; strict={strict}; broad={broad}; '+', '.join(f'{k}={practice_counts[k]["Oui"]}' for k in practices))
print('Figures: evolution.pdf, methodes.pdf, taches_methodes.pdf, audit_pratiques.pdf')
