# Parked GitHub Actions workflows

`ci.yml` (ruff + fast tests) and `docs.yml` (mkdocs build + GitHub Pages deploy) belong in `.github/workflows/`.
They are parked here because the current GitHub token cannot push workflow files (missing `workflow` scope) or
enable Pages. Once the token has those permissions:

    git mv ci/github-workflows/*.yml .github/workflows/ && git commit -m "ci: enable workflows" && git push
    gh api -X POST repos/jasonayoder/bitstream-graph-mapping-claude/pages -f build_type=workflow

Note: GitHub Pages on a private repository requires a paid GitHub plan (Pro/Team/Enterprise).
