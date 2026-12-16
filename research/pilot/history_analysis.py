"""Exact-value reconstruction for the artificial-history validation exercise."""

import datetime
import hashlib
import os
import subprocess
from pathlib import Path

ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1",
           GIT_CONFIG_GLOBAL=os.devnull, GIT_LFS_SKIP_SMUDGE="1")

def git(repo, *args, timeout=180):
    p = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(repo), *args],
                       capture_output=True, env=ENV, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"Git operation failed with code {p.returncode}")
    return p.stdout

def file_category(path):
    name = path.decode("utf-8", "replace").rsplit("/", 1)[-1]
    if name == ".env" or name.startswith(".env."):
        return ".env"
    return Path(name).suffix.lower() or "extensionless"

def secret_category(rules):
    if "private-key" in rules:
        return "private_key"
    if any(r.startswith(("aws-", "azure-", "gcp-")) for r in rules):
        return "cloud_credential"
    if any(any(x in r for x in ("mysql", "postgres", "mongodb", "redis", "database")) for r in rules):
        return "database_credential"
    if any(r.startswith("generic") for r in rules):
        return "generic_candidate"
    return "service_credential"

class BlobMatcher:
    """Cache value presence per blob; detect binary blobs by NUL in first 8 KiB."""
    def __init__(self, repo, values):
        self.process = subprocess.Popen(
            ["git", "-C", str(repo), "cat-file", "--batch"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, env=ENV)
        self.values = values
        self.overlap = max((len(v) for v in values), default=1)-1
        self.cache = {}
        self.binary_count = 0
        self.bytes_read = 0

    def matches(self, sha):
        if sha in self.cache:
            return self.cache[sha]
        self.process.stdin.write(sha+b"\n"); self.process.stdin.flush()
        header = self.process.stdout.readline().strip().split()
        if len(header) != 3 or header[1] != b"blob":
            raise RuntimeError("Unable to read a Git blob")
        remaining = int(header[2]); found = set(); previous = b""
        binary = False; first = True
        while remaining:
            data = self.process.stdout.read(min(remaining, 1024*1024))
            if not data:
                raise RuntimeError("Incomplete Git blob")
            remaining -= len(data); self.bytes_read += len(data)
            if first:
                binary = b"\0" in data[:8000]; first = False
            if not binary:
                combined = previous+data
                for i, value in enumerate(self.values):
                    if i not in found and value in combined:
                        found.add(i)
                previous = combined[-self.overlap:] if self.overlap else b""
        if self.process.stdout.read(1) != b"\n":
            raise RuntimeError("Invalid cat-file framing")
        if binary:
            self.binary_count += 1
        answer = frozenset(found)
        self.cache[sha] = answer
        return answer

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=30)
        if self.process.returncode:
            raise RuntimeError("Blob reader failed")

def reconstruct(repo, cutoff, findings, pilot_id):
    lines = git(repo, "log", "--first-parent", "--reverse", "--format=%H %ct", cutoff).splitlines()
    timeline = [(line.split()[0].decode(), int(line.split()[1])) for line in lines]
    indexes = {sha: i for i, (sha, _) in enumerate(timeline)}
    grouped = {}
    missing_values = 0
    for finding in findings:
        value = finding.get("Secret", "")
        if not value:
            missing_values += 1; continue
        grouped.setdefault(value, []).append(finding)
    def anchor(item):
        value, occurrences = item
        return min((indexes.get(f.get("Commit"), 10**12), f.get("File", ""),
                    f.get("StartLine", 0), f.get("RuleID", ""),
                    hashlib.sha256(value.encode()).hexdigest()) for f in occurrences)
    candidates = []
    values = []
    for i, (value, occurrences) in enumerate(sorted(grouped.items(), key=anchor)):
        rules = sorted({f.get("RuleID", "unknown") for f in occurrences})
        candidates.append({"candidate_id": f"{pilot_id}-C{i+1:04d}",
            "rule_ids": rules, "category": secret_category(rules),
            "scanner_occurrences": len(occurrences), "paths": set(),
            "first_presence": None, "first_removal": None, "first_return": None,
            "first_file_categories": [], "return_file_categories": [],
            "events": []})
        values.append(value.encode("utf-8"))
    matcher = BlobMatcher(repo, values)
    path_matches = {}
    previous_commit = None
    for commit, timestamp in (timeline if values else []):
        if previous_commit is None:
            data = git(repo, "diff-tree", "--root", "--no-commit-id", "-r", "--raw",
                       "-z", "--no-renames", "--no-abbrev", commit)
        else:
            data = git(repo, "diff-tree", "--no-commit-id", "-r", "--raw", "-z",
                       "--no-renames", "--no-abbrev", previous_commit, commit)
        parts = data.split(b"\0")
        affected = set()
        formerly_present = {}
        for j in range(0, len(parts)-1, 2):
            header, path = parts[j], parts[j+1]
            if not header:
                continue
            fields = header.split()
            if len(fields) != 5 or not fields[0].startswith(b":"):
                raise RuntimeError("Unexpected raw Git diff")
            new_mode, new_sha = fields[1], fields[3]
            old = path_matches.get(path, frozenset())
            new = (frozenset() if new_mode in (b"000000", b"160000")
                   else matcher.matches(new_sha))
            for index in old | new:
                formerly_present.setdefault(index, bool(candidates[index]["paths"]))
                affected.add(index)
            for index in old-new:
                candidates[index]["paths"].discard(path)
            for index in new-old:
                candidates[index]["paths"].add(path)
            if new:
                path_matches[path] = new
            else:
                path_matches.pop(path, None)
        for index in affected:
            candidate = candidates[index]
            before, after = formerly_present[index], bool(candidate["paths"])
            categories = sorted({file_category(p) for p in candidate["paths"]})
            if not before and after:
                event = {"commit": commit, "timestamp": timestamp, "categories": categories,
                         "kind": "presence"}
                candidate["events"].append(event)
                if candidate["first_presence"] is None:
                    candidate["first_presence"] = event
                    candidate["first_file_categories"] = categories
                elif candidate["first_removal"] is not None and candidate["first_return"] is None:
                    candidate["first_return"] = event
                    candidate["return_file_categories"] = categories
            elif before and not after:
                event = {"commit": commit, "timestamp": timestamp, "kind": "absence"}
                candidate["events"].append(event)
                if candidate["first_removal"] is None:
                    candidate["first_removal"] = event
        previous_commit = commit
    matcher.close()
    public = []
    def date(event):
        if event is None:
            return None
        return datetime.datetime.fromtimestamp(event["timestamp"], datetime.timezone.utc).isoformat()
    cutoff_time = timeline[-1][1]
    for candidate in candidates:
        start, removal, returned = (candidate[k] for k in
                                  ("first_presence", "first_removal", "first_return"))
        duration = ((removal["timestamp"]-start["timestamp"])/86400 if start and removal else None)
        return_delay = ((returned["timestamp"]-removal["timestamp"])/86400
                        if removal and returned else None)
        followup = ((cutoff_time-removal["timestamp"])/86400 if removal else None)
        anomaly = (any(a["timestamp"] > b["timestamp"] for a, b in
                       zip(candidate["events"], candidate["events"][1:]))
                   or duration is not None and duration < 0
                   or followup is not None and followup < 0
                   or return_delay is not None and return_delay < 0)
        public.append({"candidate_id": candidate["candidate_id"],
            "rule_ids": candidate["rule_ids"], "category": candidate["category"],
            "scanner_occurrences": candidate["scanner_occurrences"],
            "history_presence_observed": start is not None,
            "first_presence_date": date(start), "first_removal_date": date(removal),
            "first_return_date": date(returned), "present_at_cutoff": bool(candidate["paths"]),
            "time_to_first_removal_days": duration,
            "time_to_first_return_days": return_delay, "available_followup_days": followup,
            "eligible_90_days": followup is not None and followup >= 90 and not anomaly,
            "returned_within_90_days": return_delay is not None and 0 <= return_delay <= 90 and not anomaly,
            "first_file_categories": candidate["first_file_categories"],
            "return_file_categories": candidate["return_file_categories"],
            "timestamp_anomaly": bool(anomaly), "review_status": "not_reviewed"})
    return public

