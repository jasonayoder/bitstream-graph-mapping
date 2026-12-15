# tools/repo — the repository itself

### `readability_check.py` — how far the repository follows the documentation rules
- **What it does:** counts folders without a `README.md`, files without a purpose header, and Python functions/classes
  without a docstring — the rules in [docs/guide/contributing.md](../../docs/guide/contributing.md) — over the files
  tracked by git (`legacy/` excluded). CI runs it on every push as a report.
- **Run:** `python tools/repo/readability_check.py` (summary) · `--list` (every missing item) · `src/bgm/modes --strict`
  (exit 1 if anything is missing there)
- **Use it when:** before committing documentation work, or to find what is still undocumented in an area.
- **You get:** a table per area and a total.

### `change_map.py` + `change_map.yaml` — what else to update when something changes
- **What it does:** the dependency map of the repository (binding rule 7 of
  [contributing](../../docs/guide/contributing.md#7-update-everything-that-depends-on-a-change)): for each kind of change
  (firmware, worker image, backend options, timings, safety, modes, tasks, CLI, layout, deck, learning pages) the places
  that depend on it, the judgement calls for the user, and how to confirm it is done. Matches changed files against it
  and prints the checklist; generates the readable page [`docs/guide/change-map.md`](../../docs/guide/change-map.md).
- **Run:** `python tools/repo/change_map.py` (working tree) · `--since origin/main` (everything not pushed) · `<files>` ·
  `--write-page` (after editing the YAML) · `--check-page` (tests: is the page current?)
- **Use it when:** before calling any change of behaviour done; when a dependency was missed, add it to the YAML. CI runs
  it for every push and pull request (report only, never fails; also on the run's summary page).
- **You get:** per matching area: why it matters, the files that triggered it, `[ ]` items to check, questions to ask.

### `link_refs.py` — turn plain references in Markdown into links
- **What it does:** links journal numbers ("journal 25", "journals 24 and 25") to their entries in `docs/history/`, and
  backticked file or folder names to the file when it exists (relative to the page or the repository root); leaves
  existing links, code blocks and headings alone; running it twice changes nothing more.
- **Run:** `python tools/repo/link_refs.py results/*/README.md results/README.md timing/README.md` · `--check` (list only)
- **Use it when:** after writing or editing a README that cites journals or files (the user asked that references link
  wherever possible, WORKLOG item 7).
- **You get:** the files rewritten in place and a count of changed lines.

### `mkdocs_hooks.py` — repository pages in the documentation site
- **What it does:** a hook that MkDocs runs while building the site: it adds the repository-level pages (README,
  STATUS, `lab/`, `examples/`, `configs/`, `tools/`, …) to the site and turns links that leave `docs/` into site pages or
  GitHub links, so `mkdocs build --strict` passes with no dead links.
- **Run:** not by hand — `mkdocs build --strict` / `mkdocs serve` use it (configured in `mkdocs.yml`).
- **Use it when:** you add a repository-level page that should appear in the site: list it in `REPO_PAGES`.
- **You get:** a site with those pages under `repo/…`.
