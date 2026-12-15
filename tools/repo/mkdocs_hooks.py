"""mkdocs hook: render the repository-level pages (STATUS, lab/, examples/, configs/, tools/, src/, tests/, firmware/,
results/, presentations/, timing/) inside the documentation site and fix the links that leave `docs/`.

- The pages listed in REPO_PAGES are added as generated pages under `repo/<path>` (their source stays where it is).
- In every page, a link to a file outside `docs/` becomes a link to its `repo/...` page when that file is included, and
  a link to the file on GitHub otherwise (code, configs, folders). Links inside `docs/` are left to mkdocs.
So `mkdocs build --strict` passes and the site has no dead links. Configured in mkdocs.yml (`hooks:`)."""

from __future__ import annotations

import glob
import os
import posixpath
import re

from mkdocs.structure.files import File

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GITHUB = "https://github.com/jasonayoder/bitstream-graph-mapping"
RAW = "https://raw.githubusercontent.com/jasonayoder/bitstream-graph-mapping/main"
# removed from main (WORKLOG item 4), kept on the branch archive/legacy (tag legacy-final): links point there
ARCHIVED = (
    "legacy/",
    "presentations/slides/",
    "presentations/slides2/",
    "presentations/slides3/",
    "presentations/slides_combined/",
)
ARCHIVE_REF = "legacy-final"
REPO_PAGES = [
    "README.md",
    "STATUS.md",
    "examples/README.md",
    "configs/README.md",
    *sorted(
        os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "tools", "**", "README.md"), recursive=True)
    ),
    *sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "src", "**", "README.md"), recursive=True)),
    *sorted(
        os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "tests", "**", "README.md"), recursive=True)
    ),
    *sorted(
        os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "firmware", "**", "README.md"), recursive=True)
    ),
    "results/README.md",
    "presentations/README.md",
    "timing/README.md",
    "timing/data/README.md",
    "timing/bram/README.md",
    *sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "lab", "**", "*.md"), recursive=True)),
]
TEXT_LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def on_files(files, config):
    for path in REPO_PAGES:
        with open(os.path.join(ROOT, path), encoding="utf-8") as f:
            files.append(File.generated(config, "repo/" + path, content=f.read()))
    return files


def _real_path(page) -> str:
    uri = page.file.src_uri
    return uri[len("repo/") :] if uri.startswith("repo/") else "docs/" + uri


def _rewrite(target: str, real: str, page_uri: str, image: bool = False) -> str:
    """Where a link in a page should point on the site: docs pages stay relative, repository pages rendered on the
    site get their site path, other repository files their GitHub address (images: the raw file, so they display)."""
    if re.match(r"^[a-z]+:", target) or target.startswith("#"):
        return target
    path, _, anchor = target.partition("#")
    anchor = "#" + anchor if anchor else ""
    repo_path = posixpath.normpath(posixpath.join(posixpath.dirname(real), path))
    here = posixpath.dirname(page_uri)
    if repo_path.startswith("docs/"):
        if not page_uri.startswith("repo/"):
            if page_uri.startswith("references/") and not os.path.exists(os.path.join(ROOT, repo_path)):
                return None  # a copied external document pointing into its own repository: keep the text only
            return target  # docs → docs: mkdocs resolves and validates it
        return posixpath.relpath(repo_path[len("docs/") :], here) + anchor
    if repo_path in REPO_PAGES:
        return posixpath.relpath("repo/" + repo_path, here) + anchor
    if (repo_path + "/").startswith(ARCHIVED) or repo_path.startswith(ARCHIVED):
        kind = "tree" if path.endswith("/") or "." not in posixpath.basename(repo_path) else "blob"
        return f"{GITHUB}/{kind}/{ARCHIVE_REF}/{repo_path}{anchor}"
    if image and not repo_path.startswith("docs/"):
        return f"{RAW}/{repo_path}"
    kind = "tree" if os.path.isdir(os.path.join(ROOT, repo_path)) or path.endswith("/") else "blob"
    return f"{GITHUB}/{kind}/main/{repo_path}{anchor}"


def on_page_markdown(markdown, page, config, files):
    real, uri = _real_path(page), page.file.src_uri

    def fix(m):
        image = m.start() > 0 and m.string[m.start() - 1] == "!"  # ![alt](path): an embedded picture
        new = _rewrite(m.group(2), real, uri, image)
        if new is None:
            return m.group(1)  # keep the link text only
        return m.group(0).replace("](" + m.group(2), "](" + new, 1)

    out, fence = [], False
    for line in markdown.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        out.append(line if fence else TEXT_LINK.sub(fix, line))
    return "\n".join(out)
