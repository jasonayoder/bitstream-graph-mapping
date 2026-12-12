"""Tests for tools/repo/readability_check.py, the measure of the development rules (docs/guide/contributing.md): folder
READMEs, file purpose headers and docstrings. The tool lives in tools/, so it is loaded from its path."""

import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _tool():
    """Load tools/repo/readability_check.py as a module (tools/ is not a package)."""
    path = os.path.join(ROOT, "tools", "repo", "readability_check.py")
    spec = importlib.util.spec_from_file_location("readability_check", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_python_header_accepts_docstring_or_comment_and_skips_shebang():
    """A module docstring or a leading comment counts as the stated purpose; a shebang line is not one."""
    rc = _tool()
    assert rc.has_header("a.py", '"""Purpose."""\nx = 1\n')
    assert rc.has_header("a.py", "#!/usr/bin/env python3\n# Purpose.\nx = 1\n")
    assert not rc.has_header("a.py", "#!/usr/bin/env python3\nimport os\n")
    assert rc.has_header("a.py", "")  # an empty __init__.py has nothing to explain


def test_other_languages_need_a_leading_comment():
    """C/C++ need /* or //, shell and YAML need # right at the top."""
    rc = _tool()
    assert rc.has_header("m.c", "/* purpose */\nint x;\n")
    assert not rc.has_header("m.cpp", "#include <stdio.h>\n")
    assert rc.has_header("b.sh", "#!/bin/bash\n# builds things\nset -e\n")
    assert not rc.has_header("c.yaml", "name: x\n")


def test_missing_docstrings_reports_functions_and_classes_but_not_dunders():
    """Every function, method and class without a docstring is reported; __init__ and friends are exempt."""
    rc = _tool()
    src = (
        'class A:\n    """Doc."""\n    def __init__(self):\n        pass\n'
        "    def m(self):\n        pass\n\ndef f():\n    return 1\n"
    )
    assert rc.missing_docstrings(src) == ["m (line 5)", "f (line 8)"]


def test_scan_finds_folders_without_readme(tmp_path):
    """scan() works on a plain file list (no git needed) and accepts README.md or index.md as the folder README."""
    rc = _tool()
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "x.py").write_text('"""Purpose."""\n\ndef f():\n    """Doc."""\n')
    (tmp_path / "b" / "y.py").write_text("def g():\n    pass\n")
    (tmp_path / "b" / "index.md").write_text("# b\n")
    r = rc.scan(str(tmp_path), ["a/x.py", "b/y.py", "b/index.md"])
    assert r["folders"] == ["a"]
    assert r["headers"] == ["b/y.py"]
    assert r["docstrings"] == [("b/y.py", ["g (line 1)"])]


def test_area_groups_by_subpackage():
    """Paths inside src/bgm are grouped by subpackage, everything else by its top-level folder."""
    rc = _tool()
    assert rc.area("src/bgm/modes/twoin.py") == "src/bgm/modes"
    assert rc.area("src/bgm/cli.py") == "src/bgm"
    assert rc.area("src/bgm/modes", is_dir=True) == "src/bgm/modes"
    assert rc.area("tools/x.py") == "tools"
    assert rc.area("README.md") == "."
