# tools/repo — the repository itself

### `readability_check.py` — how far the repository follows the documentation rules
- **What it does:** counts folders without a `README.md`, files without a purpose header, and Python functions/classes
  without a docstring — the rules in [docs/guide/contributing.md](../../docs/guide/contributing.md) — over the files
  tracked by git (`legacy/` excluded). CI runs it on every push as a report.
- **Run:** `python tools/repo/readability_check.py` (summary) · `--list` (every missing item) · `src/bgm/modes --strict`
  (exit 1 if anything is missing there)
- **Use it when:** before committing documentation work, or to find what is still undocumented in an area.
- **You get:** a table per area and a total.

### `mkdocs_hooks.py` — repository pages in the documentation site
- **What it does:** a hook that MkDocs runs while building the site: it adds the repository-level pages (README,
  STATUS, `lab/`, `examples/`, `configs/`, `tools/`, …) to the site and turns links that leave `docs/` into site pages or
  GitHub links, so `mkdocs build --strict` passes with no dead links.
- **Run:** not by hand — `mkdocs build --strict` / `mkdocs serve` use it (configured in `mkdocs.yml`).
- **Use it when:** you add a repository-level page that should appear in the site: list it in `REPO_PAGES`.
- **You get:** a site with those pages under `repo/…`.
