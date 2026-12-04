# Paper (NeurIPS 2025 style, course preprint)

- `paper.tex`, `refs.bib` (all entries are from the verified list in `docs/audit/multi/agent6_citations.md` §6),
  `neurips_2025.sty` (official, media.neurips.cc/Conferences/NeurIPS2025/Styles.zip), `fig/` (copied from
  `figures/paper/`, made by `paper_figures.py`).
- Build: `tectonic -X compile paper.tex` (or upload the folder to Overleaf). Main text ends on page 6; references and
  the appendix follow.
- Every number comes from `docs/CLAIMS.md` or the committed CSVs it names.
- **Before submitting:** replace every red `[STUDENT: ...]` marker (`grep -n 'student{' paper.tex`): video URL, code URL at a
  commit, scored holdout weeks N, feedback received (or "none"), and your personal checks. Read every cited reference.
  If the course supplies its own NeurIPS template, swap the `\usepackage[preprint]{neurips_2025}` line.
