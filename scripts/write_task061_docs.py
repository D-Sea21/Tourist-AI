"""Generate the Task 06.1 audit documents from the audit CSV outputs."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def rows(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def mdtable(headers,data):
    return ['| '+' | '.join(headers)+' |','|'+'|'.join('---' for _ in headers)+'|']+['| '+' | '.join(map(str,r))+' |' for r in data]
def fmt(x,n=4):return f'{float(x):.{n}f}' if x not in ('',None) else '—'
def main():
    protocols=rows('reports/evaluation_protocol_comparison.csv'); excluded=rows('reports/excluded_validation_positives_audit.csv')
    dist=rows('reports/train_validation_test_distribution.csv'); popularity=rows('reports/item_popularity_temporal_analysis.csv')
    cold=rows('reports/cold_start_simulation_metrics.csv'); ab=rows('reports/content_feature_ablation.csv'); hyb=rows('reports/hybrid_component_ablation.csv')
    integrity=rows('reports/task061_integrity_after.csv')
    def pr(split,protocol,model='content',k='10'):
        return next(x for x in protocols if x['split']==split and x['protocol']==protocol and x['model']==model and x['k']==str(k))
    selected_rows=[]
    for split in ('validation','test'):
        for protocol in ('A_seen_positive','B_seen_any_event'):
            x=pr(split,protocol)
            selected_rows.append([split,protocol,x['positive_event_targets_before_exclusion'],x['positive_event_targets_after_exclusion'],x['excluded_positive_event_targets'],x['users_evaluated_after'],fmt(x['ndcg']),fmt(x['recall']),fmt(x['precision']),fmt(x['map'])])
    unique_excluded=len(excluded); reason_counts={}
    for x in excluded:reason_counts[x['reason_category']]=reason_counts.get(x['reason_category'],0)+1
    val_b=pr('validation','B_seen_any_event'); val_a=pr('validation','A_seen_positive')
    protocol_doc=['# Evaluation protocol audit','','## Implementation and protocol definitions','',
      'Task 06 used all train user-item pairs (any event, including view) as the candidate exclusion set. The user scoring profile and CF matrix use only train like/save/visit positives; ratings and views do not contribute positive preference. For each protocol here, candidate exclusions and eligible ranking targets use the same rule. Raw positive target events/pairs remain counted before exclusion, and excluded target counts are explicit; ranking metrics are computed on eligible target pairs only.',
      '', '| Protocol | Candidate items removed per user | Ground truth eligible for ranking |','|---|---|---|',
      '| A — seen-positive exclusion | Items with train like/save/visit | Validation/test positives on candidate-eligible items; targets on train-positive items retained in raw counts and reported as excluded |',
      '| B — seen-any-event exclusion | Items with any train event, including view | Validation/test positives on candidate-eligible items; targets on any train-seen item reported as excluded |',
      '', '## Content-Based protocol comparison at K=10','',*mdtable(['Partition','Protocol','Positive events before','After','Excluded events','Users evaluated','NDCG@10','Recall@10','Precision@10','MAP@10'],selected_rows),
      '',f"The 19 validation positive events affected by Protocol B are **19 event rows across {unique_excluded} user-item pairs**. Protocol A excludes only {val_a['excluded_positive_event_targets']} positive event rows from train-positive pairs; Protocol B excludes {val_b['excluded_positive_event_targets']} because prior views also remove those pairs. Protocol B reduces users with an eligible positive target from {val_a['users_evaluated_after']} to {val_b['users_evaluated_after']}.",
      '',f"At pair level, {reason_counts.get('view_before_positive',0)} had only prior views and {reason_counts.get('positive_before_cutoff_and_view',0)} also had a prior train positive. These 18 pairs account for 19 target event rows: 17 on view-only pairs and 2 on previously-positive pairs. One view-only pair has two validation positive outcomes. There were no other prior-event categories. See `reports/excluded_validation_positives_audit.csv` for pair-level event types and timestamps.",
      '', 'The raw 897 validation positive events are not silently dropped: Protocol A retains 895 eligible events and reports 2 excluded; Protocol B retains 878 and reports 19 excluded. Unique target pairs are tracked separately in the comparison CSV. Test has no positive target event on any train-seen pair in this split.',
      '', '## Protocol interpretation','',
      'Protocol A answers “rank items without prior positive feedback” while allowing an item previously viewed to remain recommendable. Protocol B answers “rank items not previously exposed at all.” Both are valid but evaluate different tasks. Protocol B reproduces the Task 06 implementation. For post-exposure engagement prediction, B is too restrictive because previously viewed items may be the outcome of interest; for novel-item recommendation, B is appropriate.',
      '', 'Results are computed with identical train models and fixed Task 06 parameters; no test tuning occurred. See `reports/evaluation_protocol_comparison.csv` for all five model variants and K=5/10.']
    (ROOT/'docs/evaluation_protocol_audit.md').write_text('\n'.join(protocol_doc)+'\n',encoding='utf-8')

    # Generalization aggregates.
    dim_rows=[]
    for dim in ('category','region'):
        data=[x for x in dist if x['dimension']==dim]
        for part in ('train','validation','test'):
            total=sum(int(x['event_count']) for x in data if x['partition']==part)
            top=sorted((x for x in data if x['partition']==part),key=lambda x:(-int(x['event_count']),x['value']))[:5]
            dim_rows.append([part,dim,', '.join(f"{x['value']} {x['event_count']} ({float(x['share']):.1%})" for x in top)])
    pop0=popularity[0]
    shares=[float(pop0[f'top10_positive_share_{p}']) for p in ('train','validation','test')]
    overlaps=[pop0[k] for k in ('top10_overlap_train_validation','top10_overlap_train_test','top10_overlap_validation_test')]
    top_items=[]
    for field,label in (('train_positive_events','train'),('validation_positive_events','validation'),('test_positive_events','test')):
        top=sorted(popularity,key=lambda x:(-int(x[field]),x['item_id']))[:5]
        top_items.append([label,', '.join(f"{x['item_id']} {x['name']} ({x[field]})" for x in top)])
    activity=rows('reports/model_metrics_by_user_activity.csv')
    activity_lines=[]
    for x in activity:
        if x['k']=='10' and x['model'] in ('content','popularity_count','hybrid'):
            activity_lines.append([x['partition'],x['activity_level'],x['model'],x['users'],fmt(x['ndcg']),fmt(x['recall'])])
    groups=rows('reports/model_performance_temporal_groups.csv')
    group_lines=[]
    for dim in ('category','region'):
        for part in ('validation','test'):
            best=max((x for x in groups if x['dimension']==dim and x['partition']==part and x['model']=='content' and x['k']=='10' and x['ndcg']),key=lambda x:float(x['ndcg']),default=None)
            if best:group_lines.append([part,dim,best['group'],best['users_evaluated'],fmt(best['ndcg']),fmt(best['recall'])])
    gen=['# Model generalization analysis','','## Temporal composition','',*mdtable(['Partition','Dimension','Largest event-count groups'],dim_rows),
      '', '## Item popularity stability','',
      f"Train-to-validation item positive-count correlation is **{float(pop0['train_validation_positive_count_correlation']):.3f}**; train-to-test is **{float(pop0['train_test_positive_count_correlation']):.3f}**. Top-10 positive-item shares are {shares[0]:.1%} (train), {shares[1]:.1%} (validation), and {shares[2]:.1%} (test). Top-10 overlaps are {overlaps[0]} items (train/validation), {overlaps[1]} (train/test), and {overlaps[2]} (validation/test). These statistics show unstable head membership, especially validation; they do not by themselves explain model ranking changes.",
      '',*mdtable(['Partition','Top five by positive event count'],top_items),
      '', '## User activity and group performance','',*mdtable(['Partition','Train activity stratum','Model','Users','NDCG@10','Recall@10'],activity_lines),
      '', 'Largest Content-Based group results by each dimension:', '',*mdtable(['Partition','Dimension','Top group','Users','NDCG@10','Recall@10'],group_lines),
      '', 'Group results are descriptive and use Protocol B. Activity bins use train positive-event-count quartile cut points; tie values can make bin sizes unequal. Full breakdowns are in `reports/model_metrics_by_user_activity.csv` and `reports/model_performance_temporal_groups.csv`.',
      '', '## Validation/test divergence','',
      'Content was the validation leader under Protocol B, while train-count Popularity led test NDCG@10 and Recall@10. Popularity count rose from validation to test, while Content fell. The candidate/target protocol is identical for both partitions under B, and the test positive-target count is lower. Partition-specific category mix, the very low train-to-validation popularity correlation, and 0/3/0 top-10 overlap patterns are plausible contributors, but this audit does not establish a single cause. Results come from one synthetic seed and one temporal split.',
      '', 'All category/region/event distributions and item counts are available in `reports/train_validation_test_distribution.csv` and `reports/item_popularity_temporal_analysis.csv`.']
    (ROOT/'docs/model_generalization_analysis.md').write_text('\n'.join(gen)+'\n',encoding='utf-8')

    # Cold-start summaries.
    user_cold=[x for x in cold if x['protocol_or_experiment'].startswith('new_user') and x['k']=='10']
    user_lines=[]
    for size in (0,1,3):
        exp=f'new_user_history_{size}'
        for x in user_cold:
            if x['protocol_or_experiment']==exp:user_lines.append([size,x['model'],x['users_evaluated'],x['eligible_target_pairs'],fmt(x['ndcg']),fmt(x['recall'])])
    item_cold=[x for x in cold if x['protocol_or_experiment']=='new_item_holdout' and x['k']=='10']
    item_lines=[[x['model'],x['heldout_items'],x['target_events'],x['eligible_target_pairs'],x['users_evaluated'],fmt(x['ndcg']),x['tagged_item_recommendations']] for x in item_cold]
    cold_doc=['# Cold-start simulation report','','## New user experiment','',
      'Seed 42 selected 40 users with at least four distinct train positive items. For each selected user, all their train events were removed while fitting the recommender. The first zero, one, or three chronological positive items were then revealed as history; remaining positive train events served as held-out targets. The same cohort is used across history sizes. This is a simulation over train events, not the untouched temporal test.',
      '',*mdtable(['Visible positives','Model','Users','Eligible target pairs','NDCG@10','Recall@10'],user_lines),
      '', 'The “content_explicit_profile_assisted” row uses synthetic generation profile categories/regions and is not independent preference recovery. The “content_history” row uses only revealed positive interactions; zero-history content, CF, and hybrid fall back to weighted popularity because they otherwise have no personalized vector. At one/three positives the models use only the revealed items; hidden user events were withheld from fitting. These scores describe this synthetic generator and the seeded cohort.',
      '', '## New item experiment','',
      'Seed 43 selected 23 items (20% of train-positive items, rounded) and removed all train events for those items from popularity and CF fitting. Their positive train events were held out as evaluation targets and were not used for fit or model selection. Content metadata remained available only through the v4 item catalog and source-supported fields.',
      '',*mdtable(['Model','Held-out items','Hidden positive event rows','Eligible positive pairs','Users scored','NDCG@10','Cold-item recommendations at K=10'],item_lines),
      '', 'Collaborative Filtering explicitly removes items with no train interaction signal from its candidate set; it cannot recommend a new item. Popularity also assigns no learned demand to held-out items. Content can rank them from metadata. The selected hybrid did not surface any of the held-out items in its top-ten lists in this realization, despite having a content component; the component weights and score normalization favored seen-item signals.',
      '', 'No cold-start outcomes from either experiment replace the Task 06 temporal test. The held-out labels are used only to score this isolated simulation; model settings are fixed in advance.']
    (ROOT/'docs/cold_start_simulation_report.md').write_text('\n'.join(cold_doc)+'\n',encoding='utf-8')

    # Full addendum and recommendation.
    a10=[x for x in ab if x['k']=='10']; best_ab=max(a10,key=lambda x:float(x['ndcg']))
    h10=[x for x in hyb if x['k']=='10']; best_h=max(h10,key=lambda x:float(x['ndcg']))
    add=['# Model evaluation addendum — Task 06.1','','This addendum supplements Task 06; it does not replace or modify its outputs.','',
      '## Protocol sensitivity','',f"The Task 06 Protocol B reproduces the original candidate rule. Changing to Protocol A retains view-only prior exposures, increasing eligible validation positives from {val_b['positive_event_targets_after_exclusion']} to {val_a['positive_event_targets_after_exclusion']}. Content NDCG@10 changes from {fmt(val_b['ndcg'])} to {fmt(val_a['ndcg'])} on validation; on test it changes from {fmt(pr('test','B_seen_any_event')['ndcg'])} to {fmt(pr('test','A_seen_positive')['ndcg'])}. This shows protocol choice affects both eligible targets and scores.",
      '', '## Feature ablation','',*mdtable(['Content features','NDCG@10','Recall@10','Precision@10'],[[x['model'],fmt(x['ndcg']),fmt(x['recall']),fmt(x['precision'])] for x in a10]),
      '',f"Combined metadata+text is the top validation content setting (NDCG@10 {fmt(best_ab['ndcg'])}). Category-only is competitive; region/province and text-only changes are not uniformly beneficial. No inferred metadata was introduced.",
      '', '## Hybrid component ablation','',*mdtable(['Components','Weights','NDCG@10','Recall@10'],[[x['combination'],x['weights'],fmt(x['ndcg']),fmt(x['recall'])] for x in sorted(h10,key=lambda x:-float(x['ndcg']))[:6]]),
      '',f"Best tested validation combination was {best_h['combination']} ({best_h['weights']}) at NDCG@10={fmt(best_h['ndcg'])}. This differs from and is not a replacement for the original Task 06 alpha sweep; all ablation selection is validation-only.",
      '', '## Remaining limits','',
      '- Results use one synthetic seed and a small 116-item catalog; category supply is especially weak for adventure and food.',
      '- Test is small and popularity ordering changes across periods; observed test-leading popularity is not evidence to select it post hoc.',
      '- User explicit-profile cold-start is generation-input-assisted, not an independent benchmark.',
      '- Metadata cold-start depends on field provenance and completeness; unavailable values are not imputed.',
      '- Task 06 split, source data, and reports remain unchanged; checksums are in the Task 06.1 integrity manifests.']
    (ROOT/'docs/model_evaluation_addendum.md').write_text('\n'.join(add)+'\n',encoding='utf-8')
    rec=['# Model selection recommendation — Task 06.1','','## Recommendation','',
      'Keep Content-Based as the selected warm-start model because it was the strongest overall model on validation under the agreed Task 06 Protocol B. Do not replace it with Popularity because Popularity led the one test partition; that result is descriptive and test was not used for selection. Keep train-count popularity as a baseline and fallback for users with no interaction history. Retain the hybrid as an additional candidate, but the validation-only component ablation indicates content+popularity deserves a separately registered follow-up experiment.',
      '', 'Use Protocol B for “recommend items not previously exposed.” Use Protocol A for “recommend items without prior positive feedback” where repeat exposure is allowed. Report both definitions when the product question is not fixed; they exclude different target events.',
      '', '## Evidence','',
      f"- Protocol B validation NDCG@10: Content {fmt(pr('validation','B_seen_any_event')['ndcg'])}; selected hybrid {fmt(pr('validation','B_seen_any_event','hybrid')['ndcg'])}; count Popularity {fmt(pr('validation','B_seen_any_event','popularity_count')['ndcg'])}.",
      f"- Protocol B test NDCG@10: Content {fmt(pr('test','B_seen_any_event')['ndcg'])}; hybrid {fmt(pr('test','B_seen_any_event','hybrid')['ndcg'])}; count Popularity {fmt(pr('test','B_seen_any_event','popularity_count')['ndcg'])}. Test comparison does not alter model choice.",
      f"- New-user simulation: at zero history profile-assisted Content was {fmt(next(x for x in user_cold if x['protocol_or_experiment']=='new_user_history_0' and x['model']=='content_explicit_profile_assisted' and x['k']=='10')['ndcg'])} NDCG@10; label this generation-input-assisted.",
      f"- New-item simulation: Content recommended {next(x for x in item_cold if x['model']=='content' and x['k']=='10')['tagged_item_recommendations']} held-out items at K=10; CF recommended none by design.",
      '', 'Before product claims, repeat with a larger item catalog, multiple synthetic seeds and real or independently collected preference judgments. Do not use generated user profiles as independent ground truth.']
    (ROOT/'docs/model_selection_recommendation.md').write_text('\n'.join(rec)+'\n',encoding='utf-8')
    print('Wrote five Task 06.1 documents; integrity unchanged:',all(x['unchanged']=='True' for x in integrity))
if __name__=='__main__':main()
