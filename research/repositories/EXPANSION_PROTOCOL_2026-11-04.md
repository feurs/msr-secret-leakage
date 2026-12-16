# Additional repository batch: protocol fixed before secret scanning

Date: 4 November 2026. Status at protocol creation: no additional repository has been scanned for secrets.

## Scope and stopping rule

Select **10 additional repositories** as a bounded weekly workload, not a power or precision target. Continue the original frozen SHA-256 ordering from `randomised_candidates.json`, starting at rank 24. Exclude all repositories already included in the twenty-project pilot and preserve its three screening exclusions. Rank 24 was a previously eligible reserve; recheck it along with subsequent candidates. Stop selection at the tenth eligible repository, before examining scanner findings. Do not replace selected repositories because they contain no candidates or because their eventual scan fails.

The sampling frame remains the original single ranked page of 100 projects; this is an extension of a feasibility sample, not an independent or representative GitHub sample. Additional repositories have new cutoff commits observed in this session. Original pilot cutoffs and results remain unchanged; batch rates must be reported separately before any explicitly labelled combined description.

## Eligibility and evidence

Retain the exact absolute thresholds from `selection_criteria.json`: public, Python as primary language, not a fork, archived, or disabled; created on or before 2024-10-14; pushed on or after 2025-10-14; 100–5,000 stars; at most 50,000 KiB. The pinned default-branch head must have a committer date on or after 2025-10-14, and at least 50 commits must be reachable from it. These absolute thresholds are retained for comparability, not reinterpreted as moving age windows.

Read current metadata and the first fifty commits reachable from the observed default branch through the GitHub connector. Save source URLs, observation times, metadata, the pinned first commit, its committer date, and sampled commit SHAs. Record each exclusion and reason in order. The first returned commit pins the cutoff; subsequent local processing must verify that commit exists in a non-shallow clone. The eligibility count is reachable commits, not first-parent commits. Access errors leave selection pending; they do not silently become eligibility exclusions.

Metadata checks may be prefetched independently of scanning. No source context or scanner findings inform selection. Freeze the completed manifest before launching Gitleaks. Record input hashes and preserve the original order/criteria files.

## Analysis and reporting

Use Gitleaks 8.30.1, the original fixed configuration, exact-value identity within each repository, and the existing first-parent reconstruction. Text blobs are those without a NUL in their first **8,000 bytes**, matching the implementation. Submodules and external LFS payloads remain outside scope. Do not change the scientific procedure while adding batch input/output support.

Use `E01`–`E10` as repository IDs and separate public/private batch directories. Record scanner, Git and Python versions, binary/configuration/script/manifest hashes, per-repository status, failures and elapsed time. A cached success is reusable only when repository, cutoff and run fingerprint match. Preserve failed or pending repositories in coverage counts, including projects with zero candidates. Preserve the original pilot and review records.

Report scanner candidates and automated historical events only. No credential activity checks, no execution of repository code, no new human labels, and no interpretation of removal as revocation. Raw scanner reports and exact values stay in the ignored private directory. Public exports omit values, value hashes and source snippets. Contextual interpretation and independent checks of newly observed returns remain subsequent work.
