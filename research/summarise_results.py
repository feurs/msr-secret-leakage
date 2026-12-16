"""Recompute the reported metrics from the published tables, offline."""

from collections import Counter
import csv
import json
from pathlib import Path
from statistics import median, quantiles

RESEARCH = Path(__file__).resolve().parent


def read_table(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def summarise(directory):
    repositories = read_table(directory / "repositories.csv")
    candidates = read_table(directory / "candidates.csv")
    durations = [
        float(row["time_to_first_removal_days"])
        for row in candidates
        if row["time_to_first_removal_days"] and row["timestamp_anomaly"] == "False"
    ]
    q1, _, q3 = quantiles(durations, method="inclusive")
    eligible = [row for row in candidates if row["eligible_90_days"] == "True"]
    assert sum(int(row["distinct_candidates"]) for row in repositories) == len(candidates)
    return {
        "repositories": len(repositories),
        "repositories_with_candidates": sum(int(row["distinct_candidates"]) > 0 for row in repositories),
        "distinct_candidates": len(candidates),
        "scanner_occurrences": sum(int(row["scanner_occurrences"]) for row in candidates),
        "categories": dict(Counter(row["category"] for row in candidates)),
        "first_removals": sum(bool(row["time_to_first_removal_days"]) for row in candidates),
        "present_at_cutoff": sum(row["present_at_cutoff"] == "True" for row in candidates),
        "removal_median_days": round(median(durations), 1),
        "removal_q1_days": round(q1, 1),
        "removal_q3_days": round(q3, 1),
        "eligible_90_days": len(eligible),
        "returns_within_90_days": sum(row["returned_within_90_days"] == "True" for row in eligible),
        "return_delays_days": sorted(
            round(float(row["time_to_first_return_days"]), 1)
            for row in candidates if row["time_to_first_return_days"]
        ),
    }


if __name__ == "__main__":
    results = {
        "pilot": summarise(RESEARCH / "pilot/summary"),
        "additional": summarise(RESEARCH / "batches/2026-11-04/summary"),
    }
    print(json.dumps(results, indent=2))
