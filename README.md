# Potential Secrets in Public GitHub Repositories

Coursework in Mining Software Repositories by Denis Leonov, Technical University of Košice.

The study tracks prevalence, first complete removal, and reintroduction of potential secrets in the Git histories of 30 public Python projects. The sample contains a pilot group of 20 and an additional group of 10. A finding means the scanner marked a candidate value. Human classification remains pending.

## Article

[Read the seven-page article](ESS_EN_Leonov.pdf). The LaTeX entry point is [paper/main.tex](paper/main.tex). Compile it with IEEEtran, pdfLaTeX, and BibTeX. From the repository root, `cd paper` followed by `latexmk -pdf -outdir=../latex-build main.tex` builds the PDF.

## Reproduce the reported calculations

With Python 3 and Git installed, run the following from the repository root.

```sh
python3 research/summarise_results.py
python3 research/pilot/validate_history.py
```

The first command recomputes the published counts, removal intervals, and 90-day return measures from the two sets of CSV tables. The second runs the history-analysis logic on a temporary Git repository with artificial values and preassigned findings. The checked-in validation reports document the original experiment's end-to-end checks, which also included Gitleaks.

- [Selection files](research/repositories) record the frozen search, eligibility criteria, and the two manifests. The two Python selectors use saved inputs.
- [Pilot tables](research/pilot/summary) and [additional-group tables](research/batches/2026-11-04/summary) provide repository-level counts and group-level candidate rows with elapsed times and observation flags.
- [Historical analysis](research/pilot/history_analysis.py) follows Git snapshots using the first parent at merges.
- [Workplace example](research/examples/credential-migration) uses fictional values to show the separation of ordinary settings and local credentials.

The public submission supports offline verification of the reported statistics and rerunning the synthetic Git exercise. Individual candidate values and identifying source details are protected. The original acquisition and inspection steps used private local working files.
