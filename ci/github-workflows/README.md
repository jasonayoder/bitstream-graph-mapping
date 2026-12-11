# GitHub Actions workflows (ACTIVE since 2026-12-11: now in .github/workflows/)

| Workflow | Runs on | Jobs |
|---|---|---|
| `ci.yml` | every push to `main`, pull requests, nightly, manual | `fast`: ruff + unit tests (no IceStorm; ~2 min) · `slow` (nightly/manual only): IceStorm from apt + `tests/slow` (not yet validated on a runner) |
| `docs.yml` | pushes that touch docs or the repo pages, PRs, manual | `build`: `mkdocs build --strict` + the site as an artifact · `deploy` to GitHub Pages: only when the repository is public |

Hardware tests (`tests/hw`) never run in CI (lab rules: hardware needs the user's go-ahead).

**Activate** (after the fine-grained token has *Workflows: Read and write* for this repository):

    git mv ci/github-workflows/ci.yml ci/github-workflows/docs.yml .github/workflows/
    git commit -m "ci: enable workflows" && git push

**Publish the docs** (once the repository is public): Settings → Pages → Source: *GitHub Actions* (or, with *Pages* and
*Administration* write permission on the token: `gh api -X POST repos/jasonayoder/bitstream-graph-mapping-claude/pages -f build_type=workflow`),
then re-run the `docs` workflow. Until then the docs are served on yatima: `lab/yatima/bgm-docs.service` (localhost:8008).
