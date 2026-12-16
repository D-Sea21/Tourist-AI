"""Task 06.1: isolated evaluation-protocol, generalization, cold-start, and ablation analyses."""
from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import OneHotEncoder, normalize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data.split import temporal_split
from src.features.item_features import build_item_features
from src.recommenders.models import RecommenderSet, recommend, row_minmax
from src.evaluation.ranking_metrics import ranking_metrics

POSITIVE = {"like", "save", "visit"}
KS = (5, 10)


def read(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))


def write(path, rows, fields=None):
    path = ROOT / path; path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)


def sha(path): return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def protocol_eval(models, events, users, items, protocol, split_name, models_to_run=None):
    item_ix = models.item_index
    positive_train = defaultdict(set)
    any_train = models.seen_history
    for e in models._fit_events:
        if e["event_type"] in POSITIVE: positive_train[e["user_id"]].add(item_ix[e["item_id"]])
    excluded = positive_train if protocol == "A_seen_positive" else any_train
    raw_by_user = defaultdict(set); positive_event_rows = defaultdict(list)
    for e in events:
        if e["event_type"] in POSITIVE:
            idx = item_ix[e["item_id"]]; raw_by_user[e["user_id"]].add(idx); positive_event_rows[e["user_id"]].append(e)
    raw_events = sum(len(v) for v in positive_event_rows.values())
    candidate_eligible = {u: raw - excluded.get(u, set()) for u, raw in raw_by_user.items()}
    excluded_events = sum(1 for u, es in positive_event_rows.items() for e in es if item_ix[e["item_id"]] in excluded.get(u, set()))
    evaluated = [u for u, rel in candidate_eligible.items() if rel]
    model_ids = models_to_run or ["popularity_count", "popularity_weighted", "content", "collaborative", "hybrid"]
    alpha = 0.75
    rows = []
    for model in model_ids:
        for k in KS:
            vals = defaultdict(list); no_recs = 0
            for user in evaluated:
                candidates_excluded = excluded.get(user, set())
                score_model = model
                if model == "hybrid": score_model = "hybrid"
                scores = models.scores(user, score_model, alpha=alpha, beta=0.15)
                ranked = recommend(scores, candidates_excluded, k)
                if not ranked: no_recs += 1; continue
                met = ranking_metrics(ranked, candidate_eligible[user])
                for key, val in met.items():
                    if val is not None: vals[key].append(val)
            rows.append({"split": split_name, "protocol": protocol, "model": model, "k": k,
                         "positive_event_targets_before_exclusion": raw_events,
                         "positive_event_targets_after_exclusion": raw_events - excluded_events,
                         "excluded_positive_event_targets": excluded_events,
                         "unique_positive_user_item_targets_before": sum(map(len, raw_by_user.values())),
                         "unique_positive_user_item_targets_after": sum(map(len, candidate_eligible.values())),
                         "users_with_positive_targets_before": len(raw_by_user), "users_evaluated_after": len(evaluated),
                         "users_without_candidate_recommendations": no_recs,
                         **{m: sum(v)/len(v) if v else "" for m, v in vals.items()}})
    return rows, raw_by_user, positive_event_rows, candidate_eligible, excluded


def feature_variant(items, sources, mode):
    """Build provenance-gated features for the five requested content ablations."""
    supported = defaultdict(set)
    aliases = {"keywords": "tags", "name_en": "name", "label": "name", "city_en": "province"}
    for row in sources:
        supported[row["item_id"]].update(aliases.get(f, f) for f in row.get("fields_supported", "").split("|") if f)
    cats = {"category": ("category",), "category_region": ("category", "region"), "category_region_province": ("category", "region", "province")}
    text_modes = {"text_tfidf", "combined_metadata_text"}
    text = []; cat_rows = []
    for item in items:
        ok = supported[item["item_id"]]
        text.append(" ".join(str(item.get(k) or "") if k in ok else "" for k in ("name", "description", "tags")))
        fields = ("category", "region", "province") if mode in {"category_region_province", "combined_metadata_text"} else cats.get(mode, ())
        cat_rows.append([str(item.get(k) or "") if k in ok else "" for k in fields])
    matrices = []
    if mode in text_modes:
        tv = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=12000, sublinear_tf=True)
        matrices.append(tv.fit_transform(text) * 0.75)
    if cat_rows and cat_rows[0]:
        enc = OneHotEncoder(handle_unknown="ignore", dtype=float)
        matrices.append(enc.fit_transform(cat_rows) * 0.5)
    matrix = normalize(hstack(matrices).tocsr())
    return matrix


def score_history(models, user_id, hist, model, alpha=.5, beta=.15, profile=None, features=None):
    """Score an arbitrary visible history for cold-user and ablation tests."""
    ids = sorted(hist); vec = np.zeros(len(models.items), dtype=float)
    if ids: vec[ids] = 1.0
    content = np.asarray(vec @ models.content_similarity.toarray()).ravel()
    cf = np.asarray(vec @ models.item_similarity.toarray()).ravel()
    pop = models.weighted_popularity
    if model == "popularity_count": return models.popularity.copy()
    if model == "popularity_weighted": return pop.copy()
    if model == "content": return content if ids else pop.copy()
    if model == "collaborative": return cf if ids else pop.copy()
    if model == "hybrid":
        return alpha*row_minmax(content) + (1-alpha-beta)*row_minmax(cf) + beta*row_minmax(pop) if ids else pop.copy()
    if model == "profile_content":
        cats, regions, secondary, disliked, category_supported, region_supported = profile
        result = np.zeros(len(models.items), dtype=float)
        for i, item in enumerate(models.items):
            cat = item.get("category", "") if i in category_supported else ""
            region = item.get("region", "") if i in region_supported else ""
            result[i] = (1.65 if cat in cats else .65 if cat in secondary else -1.75 if cat in disliked else 0) + (.42 if region in regions else 0)
        return result
    if model == "ablation_content":
        sim = features @ features.T
        return np.asarray(vec @ sim.toarray()).ravel()
    raise ValueError(model)


def eval_custom(models, targets, history_by_user, models_config, candidate_exclusion, feature_matrix=None, profile_map=None, protocol_name="", tagged_items=None):
    out = []
    for model_name, model_spec in models_config:
        per_k = {k: defaultdict(list) for k in KS}; coverage_items = {k: set() for k in KS}
        no_recs = Counter(); truth_users = 0; raw_target_events = 0; scored_target_pairs = 0; tagged_recs = Counter()
        for user, event_list in targets.items():
            raw_target_events += len(event_list)
            rel = {models.item_index[e["item_id"]] for e in event_list}
            model_excluded = set(candidate_exclusion.get(user, set()))
            if model_spec == "collaborative" and tagged_items: model_excluded.update(tagged_items)
            eligible = rel - model_excluded
            if not eligible: continue
            truth_users += 1; scored_target_pairs += len(eligible)
            profile = profile_map.get(user) if profile_map else None
            scores = score_history(models, user, history_by_user.get(user, set()), model_spec, profile=profile, features=feature_matrix)
            for k in KS:
                ranked = recommend(scores, model_excluded, k)
                if not ranked: no_recs[k] += 1; continue
                met = ranking_metrics(ranked, eligible)
                for name, value in met.items():
                    if value is not None: per_k[k][name].append(value)
                coverage_items[k].update(ranked)
                if tagged_items: tagged_recs[k] += sum(idx in tagged_items for idx in ranked)
        for k in KS:
            out.append({"protocol_or_experiment": protocol_name, "model": model_name, "k": k,
                        "target_events": raw_target_events, "eligible_target_pairs": scored_target_pairs,
                        "users_evaluated": truth_users, "users_without_recommendations": no_recs[k],
                        "catalog_coverage": len(coverage_items[k])/len(models.items),
                        "tagged_item_recommendations": tagged_recs[k],
                        **{m: sum(v)/len(v) if v else "" for m,v in per_k[k].items()}})
    return out


def main():
    users=read("data/processed/synthetic_v2/users.csv"); events=read("data/processed/synthetic_v2/interactions.csv")
    items=read("data/processed/tourism_catalog/items_v4.csv"); sources=read("data/processed/tourism_catalog/item_sources_v4.csv")
    splits={k:read(f"data/processed/modeling/{k}.csv") for k in ("train","validation","test")}
    config=json.loads((ROOT/"config/modeling_config.json").read_text(encoding="utf-8"))
    feature,_,_=build_item_features(items,sources,config["content_feature_weights"])
    supported_fields=defaultdict(set)
    field_aliases={"keywords":"tags","name_en":"name","label":"name","city_en":"province"}
    for source in sources:
        supported_fields[source["item_id"]].update(field_aliases.get(f,f) for f in source.get("fields_supported","").split("|") if f)
    models=RecommenderSet(users,items,splits["train"],feature,config["popularity_event_weights"])
    # Preserve all original train events separately for positive-only protocol A.
    models._fit_events=splits["train"]

    # B: side-by-side candidate/ground-truth protocols. Raw targets are retained and excluded targets reported.
    comp=[]; excluded_audit=[]; protocol_targets={}
    train_pairs=defaultdict(list)
    for e in splits["train"]: train_pairs[(e["user_id"],e["item_id"])].append(e)
    item_map={i["item_id"]:i for i in items}
    for split in ("validation","test"):
        for protocol in ("A_seen_positive","B_seen_any_event"):
            rows, raw, evrows, eligible, exclusion=protocol_eval(models,splits[split],users,items,protocol,split)
            comp.extend(rows); protocol_targets[(split,protocol)]=(raw,evrows,eligible,exclusion)
            if split=="validation" and protocol=="B_seen_any_event":
                excluded_pair_map={}
                for user, event_list in evrows.items():
                    for e in event_list:
                        tr=train_pairs.get((user,e["item_id"]),[])
                        if not tr: continue
                        key=(user,e["item_id"])
                        if key not in excluded_pair_map:
                            train_types=sorted({x["event_type"] for x in tr})
                            excluded_pair_map[key]={"user_id":user,"item_id":e["item_id"],"item_name":item_map[e["item_id"]].get("name",""),
                                "train_event_types":"|".join(train_types),"train_timestamps":"|".join(sorted(x["event_timestamp"] for x in tr)),
                                "validation_positive_event_types":set(),"validation_timestamps":[],
                                "reason_category":"positive_before_cutoff_and_view" if set(train_types)&POSITIVE else "view_before_positive",
                                "reason_excluded":"train event(s): "+"|".join(train_types)}
                        excluded_pair_map[key]["validation_positive_event_types"].add(e["event_type"])
                        excluded_pair_map[key]["validation_timestamps"].append(e["event_timestamp"])
                for value in excluded_pair_map.values():
                    value["validation_positive_event_types"]="|".join(sorted(value["validation_positive_event_types"]))
                    value["validation_timestamps"]="|".join(sorted(value["validation_timestamps"]))
                    excluded_audit.append(value)
    write("reports/evaluation_protocol_comparison.csv",comp)
    write("reports/excluded_validation_positives_audit.csv",excluded_audit)

    # D: event/category/region distribution by partition.
    distribution=[]
    for part, rows in splits.items():
        for field in ("event_type","category","region"):
            counts=Counter()
            for e in rows:
                val=e["event_type"] if field=="event_type" else item_map[e["item_id"]].get(field) or "unknown"
                counts[val]+=1
            for value,count in sorted(counts.items()): distribution.append({"partition":part,"dimension":field,"value":value,"event_count":count,"share":count/len(rows) if rows else 0})
    write("reports/train_validation_test_distribution.csv",distribution)
    # Item popularity for each period; report event and positive-pair counts separately.
    poprows=[]
    for item in items:
        row={"item_id":item["item_id"],"name":item.get("name",""),"category":item.get("category",""),"region":item.get("region",""),"train_events":0,"validation_events":0,"test_events":0,"train_positive_events":0,"validation_positive_events":0,"test_positive_events":0}
        for part in splits:
            ir=[e for e in splits[part] if e["item_id"]==item["item_id"]]
            row[f"{part}_events"]=len(ir); row[f"{part}_positive_events"]=sum(e["event_type"] in POSITIVE for e in ir)
        poprows.append(row)
    trainp=[r["train_positive_events"] for r in poprows]; valp=[r["validation_positive_events"] for r in poprows]; testp=[r["test_positive_events"] for r in poprows]
    def corr(a,b):
        return float(np.corrcoef(a,b)[0,1]) if np.std(a)>0 and np.std(b)>0 else ""
    ranks=[]
    for field in ("train_positive_events","validation_positive_events","test_positive_events"):
        ranks.extend(sorted(poprows,key=lambda r:(-r[field],r["item_id"]))[:10])
    ranksets={field:{r["item_id"] for r in sorted(poprows,key=lambda x:(-x[field],x["item_id"]))[:10]} for field in ("train_positive_events","validation_positive_events","test_positive_events")}
    overlap_summaries={}
    for left,right in (("train_positive_events","validation_positive_events"),("train_positive_events","test_positive_events"),("validation_positive_events","test_positive_events")):
        overlap=len(ranksets[left]&ranksets[right])
        overlap_summaries[f"top10_overlap_{left.split('_')[0]}_{right.split('_')[0]}"]=overlap
    concentration={f"top10_positive_share_{part}":sum(r[f"{part}_positive_events"] for r in sorted(poprows,key=lambda x:(-x[f"{part}_positive_events"],x["item_id"]))[:10])/max(1,sum(r[f"{part}_positive_events"] for r in poprows)) for part in ("train","validation","test")}
    for r in poprows:
        r.update({"train_validation_positive_count_correlation":corr(trainp,valp),"train_test_positive_count_correlation":corr(trainp,testp),
                  "positive_item_share_train":r["train_positive_events"]/max(1,sum(trainp)),"positive_item_share_validation":r["validation_positive_events"]/max(1,sum(valp)),"positive_item_share_test":r["test_positive_events"]/max(1,sum(testp)),
                  "in_train_top10":r["item_id"] in ranksets["train_positive_events"],"in_validation_top10":r["item_id"] in ranksets["validation_positive_events"],"in_test_top10":r["item_id"] in ranksets["test_positive_events"],**overlap_summaries,**concentration})
    write("reports/item_popularity_temporal_analysis.csv",poprows)

    # D: activity-stratified performance, using protocol B and the validation-selected fixed models.
    train_activity=Counter(e["user_id"] for e in splits["train"] if e["event_type"] in POSITIVE)
    activity_by_user={u:train_activity[u] for u in {x["user_id"] for x in users}}
    bounds=np.quantile(list(activity_by_user.values()),[.25,.5,.75]).tolist()
    user_bin={u:("low" if n<=bounds[0] else "lower_mid" if n<=bounds[1] else "upper_mid" if n<=bounds[2] else "high") for u,n in activity_by_user.items()}
    activity_rows=[]
    for part in ("validation","test"):
        raw, evrows, eligible, excluded=protocol_targets[(part,"B_seen_any_event")]
        for model_name in ("content","popularity_count","hybrid"):
            for level in ("low","lower_mid","upper_mid","high"):
                group_users=[u for u,rel in eligible.items() if rel and user_bin.get(u)==level]
                for k in KS:
                    vals=defaultdict(list)
                    for u in group_users:
                        rec=recommend(models.scores(u,model_name,alpha=.75,beta=.15),excluded.get(u,set()),k)
                        met=ranking_metrics(rec,eligible[u])
                        for m,v in met.items():
                            if v is not None: vals[m].append(v)
                    activity_rows.append({"partition":part,"model":model_name,"activity_level":level,"train_positive_event_quantile_cutoffs":"|".join(map(str,bounds)),"k":k,"users":len(group_users),**{m:sum(v)/len(v) if v else "" for m,v in vals.items()}})
    write("reports/model_metrics_by_user_activity.csv",activity_rows)

    # Category/region target strata under the same Protocol B candidate and target rule.
    group_rows=[]
    for part in ("validation","test"):
        _, _, eligible, exclusion=protocol_targets[(part,"B_seen_any_event")]
        target_events=defaultdict(list)
        source_rows=splits[part]
        for e in source_rows:
            if e["event_type"] in POSITIVE:
                target_events[e["user_id"]].append(e)
        for dimension in ("category","region"):
            groups=defaultdict(lambda:defaultdict(set))
            for u,es in target_events.items():
                for e in es:
                    item=item_map[e["item_id"]]; groups[item.get(dimension) or "unknown"][u].add(models.item_index[e["item_id"]])
            for model_name in ("content","popularity_count","hybrid"):
                for group,users_in_group in groups.items():
                    for k in KS:
                        vals=defaultdict(list)
                        for u,rel in users_in_group.items():
                            eligible_rel=rel-exclusion.get(u,set())
                            if not eligible_rel:continue
                            scores=models.scores(u,model_name,alpha=.75,beta=.15)
                            rec=recommend(scores,exclusion.get(u,set()),k); met=ranking_metrics(rec,eligible_rel)
                            for metric,value in met.items():
                                if value is not None:vals[metric].append(value)
                        group_rows.append({"partition":part,"protocol":"B_seen_any_event","dimension":dimension,"group":group,"model":model_name,"k":k,
                                           "users_evaluated":len(vals["recall"]),**{m:sum(v)/len(v) if v else "" for m,v in vals.items()}})
    write("reports/model_performance_temporal_groups.csv",group_rows)

    # E1: seeded held-out users. Hide all of each selected user's train events from fit; expose 0/1/3 positives.
    positives_by_user=defaultdict(list)
    for e in splits["train"]:
        if e["event_type"] in POSITIVE: positives_by_user[e["user_id"]].append(e)
    eligible_users=sorted(u for u,es in positives_by_user.items() if len({e["item_id"] for e in es})>=4)
    rng=random.Random(42); cohort=rng.sample(eligible_users,min(40,len(eligible_users)))
    cold_rows=[]
    for history_size in (0,1,3):
        hidden_ids={e["interaction_id"] for u in cohort for e in positives_by_user[u]}
        fitted=[e for e in splits["train"] if e["user_id"] not in cohort]
        cold_models=RecommenderSet(users,items,fitted,feature,config["popularity_event_weights"])
        history_map={}; targets=defaultdict(list); exclusion=defaultdict(set); profile_map={}
        for u in cohort:
            es=sorted(positives_by_user[u],key=lambda e:(e["event_timestamp"],e["interaction_id"]))
            by_item=defaultdict(list)
            for e in es:by_item[e["item_id"]].append(e)
            ordered_items=sorted(by_item,key=lambda item:(by_item[item][0]["event_timestamp"],item))
            visible_items=set(ordered_items[:history_size])
            hidden=[e for item in ordered_items if item not in visible_items for e in by_item[item]]
            hist={cold_models.item_index[item] for item in visible_items}; history_map[u]=hist; exclusion[u]=hist
            targets[u]=hidden
            user=next(x for x in users if x["user_id"]==u)
            category_supported={cold_models.item_index[i] for i in supported_fields if "category" in supported_fields[i]}
            region_supported={cold_models.item_index[i] for i in supported_fields if "region" in supported_fields[i]}
            profile_map[u]=(set(filter(None,user.get("preferred_categories","").split("|"))),set(filter(None,user.get("preferred_regions","").split("|"))),set(filter(None,user.get("secondary_categories","").split("|"))),set(filter(None,user.get("disliked_categories","").split("|"))),category_supported,region_supported)
        config_list=[("popularity_count","popularity_count"),("popularity_weighted","popularity_weighted"),("content_history","content"),("collaborative_history","collaborative"),("hybrid_history","hybrid")]
        entries=[]
        for label,spec in config_list:
            entries.append((label,spec))
        entries.append(("content_explicit_profile_assisted","profile_content"))
        metrics=eval_custom(cold_models,targets,history_map,entries,exclusion,profile_map=profile_map,protocol_name=f"new_user_history_{history_size}")
        for row in metrics:
            row.update({"cohort_users":len(cohort),"history_positive_items_per_user":history_size,"seed":42,"fit_excluded_all_heldout_user_events":True,"profile_assisted_uses_generation_inputs":row["model"]=="content_explicit_profile_assisted"})
            cold_rows.append(row)
    write("reports/cold_start_simulation_metrics.csv",cold_rows)

    # E2: hide train history of a seeded 20% item holdout; no hidden label used for fit/tuning.
    item_ids=sorted({e["item_id"] for e in splits["train"] if e["event_type"] in POSITIVE})
    item_holdout=sorted(random.Random(43).sample(item_ids,max(1,round(.2*len(item_ids)))))
    hidden_item_events=[e for e in splits["train"] if e["item_id"] in item_holdout and e["event_type"] in POSITIVE]
    new_item_fit=[e for e in splits["train"] if e["item_id"] not in item_holdout]
    new_item_models=RecommenderSet(users,items,new_item_fit,feature,config["popularity_event_weights"])
    new_targets=defaultdict(list); user_hist={u:set(new_item_models.matrix.getrow(i).indices) for u,i in new_item_models.user_index.items()}
    for e in hidden_item_events: new_targets[e["user_id"]].append(e)
    no_candidates={u:set(hist) for u,hist in new_item_models.seen_history.items()}
    cold_indices={new_item_models.item_index[i] for i in item_holdout}
    new_metrics=eval_custom(new_item_models,new_targets,user_hist,[("content","content"),("collaborative","collaborative"),("hybrid_a0.75","hybrid"),("popularity_count","popularity_count"),("popularity_weighted","popularity_weighted")],no_candidates,protocol_name="new_item_holdout",tagged_items=cold_indices)
    # Annotate cold item coverage and CF candidate behavior.
    for row in new_metrics:
        row.update({"heldout_items":len(item_holdout),"heldout_item_ids":"|".join(item_holdout),"hidden_positive_events_not_fit":len(hidden_item_events),"seed":43,"hidden_labels_used_for_model_selection":False})
    write("reports/cold_start_simulation_metrics.csv",cold_rows+new_metrics)

    # F: content feature ablation on validation under seen-any-event candidate/target protocol.
    raw, evrows, eligible, exclusion=protocol_targets[("validation","B_seen_any_event")]
    ablation_rows=[]
    for name,mode in (("category_only","category"),("category_region","category_region"),("category_region_province","category_region_province"),("text_tfidf","text_tfidf"),("combined_metadata_text","combined_metadata_text")):
        ab_features=feature_variant(items,sources,mode)
        ab_models=RecommenderSet(users,items,splits["train"],ab_features,config["popularity_event_weights"])
        history={u:set(ab_models.matrix.getrow(i).indices) for u,i in ab_models.user_index.items()}
        targets={u:[e for e in splits["validation"] if e["user_id"]==u and e["event_type"] in POSITIVE] for u in eligible}
        targets={u:es for u,es in targets.items() if es}
        metric_rows=eval_custom(ab_models,targets,history,[(name,"ablation_content")],exclusion,feature_matrix=ab_features,protocol_name="content_ablation_validation")
        ablation_rows.extend(metric_rows)
    write("reports/content_feature_ablation.csv",ablation_rows)

    # G: validation-only weighted hybrid combinations; no test selection.
    hyb_rows=[]; targets={u:es for u,es in evrows.items() if eligible.get(u)}
    histories=models.seen_history
    # Score combinations directly from raw component scores and normalized components.
    component_defs=[("content_collaborative",[("content",.25),("collaborative",.75)]),("content_collaborative",[("content",.5),("collaborative",.5)]),("content_collaborative",[("content",.75),("collaborative",.25)]),
       ("content_popularity",[("content",.25),("popularity_weighted",.75)]),("content_popularity",[("content",.5),("popularity_weighted",.5)]),("content_popularity",[("content",.75),("popularity_weighted",.25)]),
       ("collaborative_popularity",[("collaborative",.25),("popularity_weighted",.75)]),("collaborative_popularity",[("collaborative",.5),("popularity_weighted",.5)]),("collaborative_popularity",[("collaborative",.75),("popularity_weighted",.25)]),
       ("all_equal",[("content",1/3),("collaborative",1/3),("popularity_weighted",1/3)]),("all_content_heavy",[("content",.6),("collaborative",.25),("popularity_weighted",.15)]),("all_cf_heavy",[("content",.25),("collaborative",.6),("popularity_weighted",.15)])]
    for combo,weights in component_defs:
        vals={k:defaultdict(list) for k in KS}; users_eval=0
        for u, rel in eligible.items():
            if not rel:continue
            users_eval+=1
            score=np.zeros(len(items))
            for component,wgt in weights: score+=wgt*row_minmax(models.scores(u,component))
            for k in KS:
                rec=recommend(score,exclusion.get(u,set()),k); met=ranking_metrics(rec,rel)
                for key,val in met.items():
                    if val is not None: vals[k][key].append(val)
        for k in KS:
            hyb_rows.append({"split":"validation","protocol":"B_seen_any_event","combination":combo,"weights":"|".join(f"{n}:{w:.3f}" for n,w in weights),"k":k,"users_evaluated":users_eval,**{m:sum(v)/len(v) if v else "" for m,v in vals[k].items()}})
    write("reports/hybrid_component_ablation.csv",hyb_rows)

    # Fresh hashes for inputs/frozen Task06 artifacts.
    before=read("reports/task061_integrity_before.csv")
    after=[{**r,"sha256_after":sha(r["path"]),"unchanged":sha(r["path"])==r["sha256_before"]} for r in before]
    write("reports/task061_integrity_after.csv",after)
    print(json.dumps({"protocol_comparison_rows":len(comp),"validation_excluded_positive_event_rows":sum(len(x["validation_timestamps"].split("|")) for x in excluded_audit),"validation_excluded_unique_pairs":len(excluded_audit),
        "new_user_cold_rows":len(cold_rows),"heldout_new_items":len(item_holdout),"content_ablation_rows":len(ablation_rows),
        "hybrid_ablation_rows":len(hyb_rows),"frozen_inputs_unchanged":all(r["unchanged"] for r in after)},indent=2))


if __name__=="__main__":main()
