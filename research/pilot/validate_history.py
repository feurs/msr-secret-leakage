"""Reproduce the history checks using a temporary local Git fixture."""

from datetime import datetime
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from history_analysis import ENV, git, reconstruct


def local_git_at(repo, date, *args):
    timestamp = f"2024-{date}T12:00:00+00:00"
    environment = dict(ENV, GIT_AUTHOR_DATE=timestamp, GIT_COMMITTER_DATE=timestamp)
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(repo), *args],
                   check=True, capture_output=True, env=environment)


def validate(repo):
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "Synthetic Fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    first = "DEMO_ONLY_VALUE_ONE"
    second = "DEMO_ONLY_VALUE_TWO"

    def commit(date, message):
        git(repo, "add", "-A")
        local_git_at(repo, date, "commit", "--allow-empty", "-m", message)
        return git(repo, "rev-parse", "HEAD").decode().strip()

    commit("01-01", "Initial state")
    (repo / "original.txt").write_text(first + "\n")
    introduction = commit("01-02", "Introduce the first value")
    (repo / "copy.txt").write_text(first + "\n")
    commit("01-03", "Make a second copy")
    (repo / "original.txt").unlink()
    commit("01-04", "Remove one copy")
    (repo / "copy.txt").unlink()
    commit("01-05", "Remove the final copy")
    (repo / "returned.txt").write_text(first + "\n")
    commit("01-06", "Return the first value")
    (repo / "returned.txt").unlink()
    commit("01-07", "Remove the first value again")

    git(repo, "checkout", "-b", "feature")
    (repo / "feature.txt").write_text(second + "\n")
    branch_commit = commit("01-08", "Introduce the second value on a branch")
    git(repo, "checkout", "main")
    (repo / "marker.txt").write_text("Independent change\n")
    commit("01-09", "Change main independently")
    local_git_at(repo, "01-10", "merge", "--no-ff", "feature", "-m", "Merge feature")
    cutoff = commit("05-01", "Provide a follow-up window")

    findings = [
        {"Secret": first, "Commit": introduction, "File": "original.txt", "RuleID": "fixture"},
        {"Secret": first, "Commit": introduction, "File": "copy.txt", "RuleID": "fixture"},
        {"Secret": second, "Commit": branch_commit, "File": "feature.txt", "RuleID": "fixture"},
    ]
    first_result, second_result = reconstruct(repo, cutoff, findings, "FIXTURE")

    def expected_date(day):
        return datetime.fromisoformat(f"2024-{day}T12:00:00+00:00").isoformat()

    assert first_result["scanner_occurrences"] == 2, "Equal copies should form a single candidate"
    assert first_result["first_presence_date"] == expected_date("01-02")
    assert first_result["first_removal_date"] == expected_date("01-05"), "A partial deletion was counted"
    assert first_result["first_return_date"] == expected_date("01-06")
    assert first_result["eligible_90_days"] and first_result["returned_within_90_days"]
    assert not first_result["present_at_cutoff"]
    assert second_result["first_presence_date"] == expected_date("01-10"), "Expected the merge date"
    assert second_result["first_removal_date"] is None
    assert second_result["present_at_cutoff"]


if __name__ == "__main__":
    with TemporaryDirectory(prefix="msr-history-") as temporary:
        validate(Path(temporary))
    print("Synthetic history checks passed.")
