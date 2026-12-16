"""Reproduce a candidate order from the frozen search pool; makes no network requests."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = "msr-secrets-pilot-2026-10-14-v1"
pool = json.loads((ROOT / "search_pool_2026-10-14.json").read_text(encoding="utf-8"))
unique = {}
for repo in pool["repositories"]:
    repo_id = repo["id"]
    if repo_id in unique:
        raise ValueError(f"Duplicate repository ID: {repo_id}")
    unique[repo_id] = repo

ranked = sorted(unique.values(), key=lambda repo: (
    hashlib.sha256(f"{SEED}|{repo['id']}".encode("utf-8")).hexdigest(),
    repo["id"],
))
output = {
    "seed": SEED,
    "algorithm": "Sort ascending by SHA-256(seed + '|' + decimal repository ID)",
    "pool_file": "search_pool_2026-10-14.json",
    "planned_pilot_size": 20,
    "selection_rule": "Take the first 20 eligible repositories in this order after metadata/history screening.",
    "candidate_order": [
        dict(repo, random_rank=index + 1,
             selection_hash=hashlib.sha256(f"{SEED}|{repo['id']}".encode("utf-8")).hexdigest())
        for index, repo in enumerate(ranked)
    ],
}
(ROOT / "randomised_candidates.json").write_text(
    json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({"pool_count": len(ranked), "first_30_candidates":
    [repo["full_name"] for repo in ranked[:30]]}, ensure_ascii=False))

