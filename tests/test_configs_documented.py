"""Every configuration option must be documented in configs/README.md (development rules; WORKLOG item 1).

The YAML configs are how experiments are defined, so a reader must find every key explained. This test fails when the
code gains an option — a top-level setting, or a constructor parameter of a registered mode, task, algorithm or backend
— that the README does not mention, so the documentation cannot silently fall behind. It also loads every example
config, so a documented example can never be invalid."""

import glob
import inspect
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = open(os.path.join(ROOT, "configs", "README.md")).read()
# set by the runner or internal (documented in prose, not as config keys)
RUNNER_SET = {"self", "kw", "state_opts", "mode", "n_bits", "seed", "initial"}


def _sections():
    """Split the README into {heading text: section text} for its '#### ...' sections (e.g. '`twoin`')."""
    out, cur = {}, None
    for line in README.splitlines():
        if line.startswith("#### "):
            cur = line[5:].strip()
            out[cur] = ""
        elif line.startswith("## ") or line.startswith("---"):
            cur = None
        elif cur:
            out[cur] += line + "\n"
    return out


def _params(cls, method="__init__"):
    """Parameter names of a component constructor (or of a backend's configure())."""
    return [p for p in inspect.signature(getattr(cls, method)).parameters if p not in RUNNER_SET]


def _components():
    """(kind, name, class) for every registered mode, task, algorithm and backend."""
    from bgm.algorithms import ALGORITHMS
    from bgm.backends import BACKENDS
    from bgm.modes import MODES
    from bgm.tasks import TASKS

    for kind, reg in (("mode", MODES), ("task", TASKS), ("algorithm", ALGORITHMS), ("backend", BACKENDS)):
        for name, cls in sorted(reg.items()):
            yield kind, name, cls


QD_SHARED = "Quality-diversity algorithms (`map_elites`, `cma_mae`, `novelty`, `dns`)"
HW_SHARED = "`clocked-digital-stream`, `timed-analog-measurement`, `varmax` (hardware, through iCEFARM)"


@pytest.mark.parametrize("kind,name,cls", list(_components()), ids=lambda x: x if isinstance(x, str) else "")
def test_component_parameters_documented(kind, name, cls):
    """Each registered component has a README section, and every constructor parameter is mentioned in it (or in the
    shared section of its family)."""
    sec = _sections()
    text = sec.get(f"`{name}`", "")
    if kind == "algorithm" and name in ("map_elites", "cma_mae", "novelty", "dns"):
        text += sec.get(QD_SHARED, "") + README  # shared QD params are listed once
    if kind == "backend" and name != "sim":
        text = sec.get(HW_SHARED, "")
    assert text, f"configs/README.md has no section '#### `{name}`' ({kind})"
    names = _params(cls)
    if kind == "backend" and hasattr(cls, "configure"):
        names += [p for p in inspect.signature(cls.configure).parameters if p not in RUNNER_SET]
    missing = [p for p in names if f"`{p}`" not in text and not re.search(rf"`{p}`,", text)]
    assert not missing, f"{kind} {name}: parameters not documented in configs/README.md: {missing}"


def test_top_level_settings_documented():
    """Every field of the run configuration (and of its nested sections) appears in the README tables."""
    from bgm.config.schema import Boards, Budget, Oscillation, Recorder, RunConfig

    for model in (RunConfig, Budget, Boards, Recorder, Oscillation):
        for field in model.model_fields:
            assert f"`{field}`" in README, f"{model.__name__}.{field} is not documented in configs/README.md"


def test_descriptors_documented():
    """Every registered descriptor has a row in the descriptor table."""
    from bgm.descriptors import DESCRIPTORS

    for name in DESCRIPTORS:
        assert f"| `{name}` |" in README, f"descriptor {name} is not documented in configs/README.md"


@pytest.mark.parametrize(
    "path",
    sorted(glob.glob(os.path.join(ROOT, "configs", "*.yaml")) + glob.glob(os.path.join(ROOT, "examples", "*.yaml"))),
    ids=os.path.basename,
)
def test_example_configs_load(path):
    """Every example config passes the configuration checker (unknown keys and impossible combinations are errors)."""
    from bgm.config import load_config

    load_config(path)
