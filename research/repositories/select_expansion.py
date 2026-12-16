"""Freeze ten additional repositories from saved metadata/history evidence; offline.

No repository source or scanner findings are inspected during selection.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def choose(order, evidence, criteria, original_ids, prior_exclusions, target=10):
    indexed = {r["id"]: r for r in evidence["records"]}
    selected, decisions = [], []
    for entry in order["candidate_order"]:
        rid = entry["id"]
        if rid in original_ids or rid in prior_exclusions:
            continue
        if rid not in indexed:
            raise ValueError(f"Missing metadata evidence at rank {entry['random_rank']}; selection pending")
        r = indexed[rid]
        reasons = []
        checks = {
            "not_public": not r["private"] and r["visibility"] == "public",
            "not_python": r["language"] == criteria["primary_language"],
            "fork": not r["fork"], "archived": not r["archived"], "disabled": not r["disabled"],
            "created_too_recently": r["created_at"][:10] <= criteria["created_on_or_before"],
            "pushed_too_old": r["pushed_at"][:10] >= criteria["pushed_on_or_after"],
            "stars_out_of_range": criteria["min_stars"] <= r["stargazers_count"] <= criteria["max_stars"],
            "size_too_large": r["size"] <= criteria["max_size_kib"],
        }
        reasons.extend(k for k, passed in checks.items() if not passed)
        if not reasons:
            if "selection_cutoff_sha" not in r:
                raise ValueError(f"Missing history evidence at rank {entry['random_rank']}; selection pending")
            if r["head_committer_date"][:10] < criteria["default_head_committer_date_on_or_after"]:
                reasons.append("default_branch_head_too_old")
            if r["reachable_commits_checked"] < criteria["minimum_reachable_commits_at_cutoff"]:
                reasons.append("fewer_than_50_reachable_commits")
        decision = {"repository_id": rid, "random_rank": entry["random_rank"],
                    "full_name": r["full_name"], "eligible": not reasons, "reasons": reasons,
                    "metadata_source": r["metadata_source"],
                    "reachable_commits_checked": r.get("reachable_commits_checked")}
        decisions.append(decision)
        if reasons:
            continue
        row = {**r, "repository_id": rid, "random_rank": entry["random_rank"],
               "pilot_id": f"E{len(selected)+1:02d}", "url": r["html_url"],
               "eligible": True, "secret_scan_status": "not_scanned_at_selection"}
        selected.append(row)
        if len(selected) == target:
            return selected, decisions
    raise ValueError("Frozen pool exhausted before the target was reached")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default="2026-11-04")
    args = parser.parse_args()
    paths = {"order": HERE/"randomised_candidates.json", "criteria": HERE/"selection_criteria.json",
             "pilot": HERE/"pilot_manifest_2026-10-14.json", "prior_screening": HERE/"screening_results_2026-10-14.json",
             "evidence": HERE/f"expansion_evidence_{args.date}.json",
             "protocol": HERE/f"EXPANSION_PROTOCOL_{args.date}.md"}
    data = {key: json.loads(path.read_text()) for key,path in paths.items() if key != "protocol"}
    original = {r["repository_id"] for r in data["pilot"]["repositories"]}
    exclusions = {r["repository_id"] for r in data["prior_screening"]["results"] if not r["eligible"]}
    selected, decisions = choose(data["order"],data["evidence"],data["criteria"],original,exclusions)
    manifest = {"schema_version": 1, "batch_id": f"expansion-{args.date}", "selection_date": args.date,
                "status": "Frozen before scanning; candidate counts unknown at selection",
                "target": 10, "selected_count": len(selected), "screened_count": len(decisions),
                "population_warning": "Continuation of original one-page feasibility sample; not representative of GitHub",
                "observation_time_utc": data["evidence"]["observation_time_utc"],
                "input_sha256": {path.name:digest(path) for path in paths.values()},
                "selector_sha256":digest(Path(__file__)), "screening_decisions":decisions,
                "repositories":selected}
    target = HERE/f"expansion_manifest_{args.date}.json"
    text = json.dumps(manifest,indent=2)+"\n"
    if target.exists() and target.read_text() != text:
        raise ValueError("Frozen manifest differs; preserve it and document a separate amendment")
    target.write_text(text)
    print(json.dumps({"selected":len(selected),"screened":len(decisions),
                      "excluded": [d for d in decisions if not d["eligible"]],
                      "repository_names":[r["full_name"] for r in selected]}))

if __name__ == "__main__":
    main()
