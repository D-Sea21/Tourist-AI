"""Create Task 06.1 audit charts from computed report CSVs."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'reports/figures/evaluation_audit'
def rows(p):
    with (ROOT/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def finish(fig,name):fig.tight_layout();fig.savefig(OUT/name,dpi=150);plt.close(fig)
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p=rows('reports/evaluation_protocol_comparison.csv')
    fig,ax=plt.subplots(figsize=(8,5)); labels=[];vals=[]
    for split in ('validation','test'):
      for protocol in ('A_seen_positive','B_seen_any_event'):
        r=next(x for x in p if x['split']==split and x['protocol']==protocol and x['model']=='content' and x['k']=='10')
        labels.append(f'{split}\n{protocol[0]}');vals.append(float(r['ndcg']))
    ax.bar(labels,vals,color=['#70ad47','#4472c4']*2);ax.set(title='Content NDCG@10 by evaluation protocol',xlabel='Partition and protocol',ylabel='Mean NDCG@10');finish(fig,'01_protocol_comparison.png')
    fig,ax=plt.subplots(figsize=(7,4)); ex=[int(next(x for x in p if x['split']=='validation' and x['protocol']==q and x['model']=='content' and x['k']=='10')['excluded_positive_event_targets']) for q in ('A_seen_positive','B_seen_any_event')]
    ax.bar(['A: seen-positive','B: seen-any-event'],ex,color=['#ed7d31','#c0504d']);ax.set(title='Validation positive events excluded from ranking',xlabel='Protocol',ylabel='Positive event rows (count)');finish(fig,'02_excluded_validation_targets.png')
    d=rows('reports/train_validation_test_distribution.csv'); cats=sorted({x['value'] for x in d if x['dimension']=='category'});parts=('train','validation','test')
    fig,ax=plt.subplots(figsize=(9,5));x=np.arange(len(cats));width=.24
    for j,part in enumerate(parts):
        vals=[int(next((q['event_count'] for q in d if q['partition']==part and q['dimension']=='category' and q['value']==c),0)) for c in cats]
        ax.bar(x+(j-1)*width,vals,width,label=part)
    ax.set_xticks(x,cats,rotation=25,ha='right');ax.set(title='Event counts by catalog category and partition',xlabel='Catalog category',ylabel='Events (count)');ax.legend();finish(fig,'03_category_distribution.png')
    it=rows('reports/item_popularity_temporal_analysis.csv');fig,ax=plt.subplots(figsize=(6,5));
    ax.scatter([int(r['train_positive_events']) for r in it],[int(r['validation_positive_events']) for r in it],alpha=.75,label='Validation')
    ax.scatter([int(r['train_positive_events']) for r in it],[int(r['test_positive_events']) for r in it],alpha=.75,label='Test')
    ax.set(title='Positive item popularity across periods',xlabel='Train positive event count',ylabel='Later positive event count');ax.legend();finish(fig,'04_temporal_popularity_scatter.png')
    cold=rows('reports/cold_start_simulation_metrics.csv');usr=[r for r in cold if r['protocol_or_experiment'].startswith('new_user') and r['k']=='10']
    fig,ax=plt.subplots(figsize=(9,5));
    for model in sorted({r['model'] for r in usr}):
      vals=[float(next(x for x in usr if x['model']==model and x['protocol_or_experiment']==f'new_user_history_{n}')['ndcg']) for n in (0,1,3)]
      ax.plot([0,1,3],vals,marker='o',label=model)
    ax.set(title='New-user simulation: NDCG@10 by visible history',xlabel='Visible positive items per held-out user',ylabel='Mean NDCG@10');ax.legend(fontsize=7);finish(fig,'05_new_user_cold_start.png')
    fig,ax=plt.subplots(figsize=(8,4));ii=[r for r in cold if r['protocol_or_experiment']=='new_item_holdout' and r['k']=='10']
    ax.bar([r['model'] for r in ii],[int(r['tagged_item_recommendations']) for r in ii],color='#8064a2');ax.tick_params(axis='x',rotation=25)
    ax.set(title='Held-out cold items surfaced in top-ten lists',xlabel='Model',ylabel='Held-out item recommendations (count)');finish(fig,'06_new_item_cold_start.png')
    ab=rows('reports/content_feature_ablation.csv');ab=[r for r in ab if r['k']=='10']
    fig,ax=plt.subplots(figsize=(9,4));ax.bar([r['model'] for r in ab],[float(r['ndcg']) for r in ab],color='#4472c4');ax.tick_params(axis='x',rotation=25)
    ax.set(title='Content feature ablation on validation',xlabel='Feature configuration',ylabel='Mean NDCG@10');finish(fig,'07_content_ablation.png')
    h=rows('reports/hybrid_component_ablation.csv');h=[r for r in h if r['k']=='10'];fig,ax=plt.subplots(figsize=(11,5));
    ax.bar([r['combination']+'\n'+r['weights'] for r in h],[float(r['ndcg']) for r in h],color='#70ad47');ax.tick_params(axis='x',rotation=75,labelsize=7)
    ax.set(title='Hybrid component/weight sensitivity (validation)',xlabel='Component combination and weights',ylabel='Mean NDCG@10');finish(fig,'08_hybrid_ablation.png')
    activity=rows('reports/model_metrics_by_user_activity.csv');activity=[r for r in activity if r['partition']=='test' and r['k']=='10']
    fig,ax=plt.subplots(figsize=(9,4));levels=['low','lower_mid','upper_mid','high'];x=np.arange(len(levels));width=.24
    for j,model in enumerate(('content','popularity_count','hybrid')):
      vals=[float(next(r for r in activity if r['activity_level']==level and r['model']==model)['ndcg']) for level in levels]
      ax.bar(x+(j-1)*width,vals,width,label=model)
    ax.set_xticks(x,levels);ax.set(title='Test NDCG@10 by train activity stratum (Protocol B)',xlabel='Train positive activity stratum',ylabel='Mean NDCG@10');ax.legend();finish(fig,'09_activity_performance.png')
    groups=rows('reports/model_performance_temporal_groups.csv');groups=[r for r in groups if r['partition']=='test' and r['model']=='content' and r['k']=='10']
    labels=[f"{r['dimension']}:{r['group']}" for r in groups];values=[float(r['ndcg']) for r in groups]
    fig,ax=plt.subplots(figsize=(10,5));ax.bar(labels,values,color='#ed7d31');ax.tick_params(axis='x',rotation=65,labelsize=8)
    ax.set(title='Content model test NDCG@10 by category and region',xlabel='Target group',ylabel='Mean NDCG@10');finish(fig,'10_category_region_performance.png')
    print(f'Rendered 10 Task 06.1 figures to {OUT}')
if __name__=='__main__':main()
