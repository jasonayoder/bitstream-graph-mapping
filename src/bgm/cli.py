"""The ``bgm`` command: the entry point a user types. It only parses the command line and hands over to the package.

    bgm run CONFIG [--set key=value ...]   start a run (configs/README.md explains every option)
    bgm resume RUN_DIR                     continue a run from its last checkpoint
    bgm validate CONFIG [--set ...]        check a config and print the resolved settings, without running
    bgm report RUN_DIR [--plot]            summary of a finished or running run
    bgm results RUN_DIR OUT_DIR [--force]  write a results folder (README, figures, configs) from a finished run
    bgm list                               the registered modes, tasks, algorithms, backends and descriptors
    bgm info                               library versions and whether IceStorm was found

Each subcommand is one function below; ``main`` picks it from the command line."""

from __future__ import annotations

import argparse
import sys

from bgm import __version__


def _info(_a):
    """``bgm info``: print the versions of bgm and its main libraries and whether IceStorm (needed to build
    bitstreams) was found. Why: the first thing to check when a new installation misbehaves."""
    import deap
    import numpy
    import ribs

    from bgm.chip.env import HAVE_ICEBOX, ICEBOX_PATH

    print(f"bgm {__version__}\nnumpy {numpy.__version__}\ndeap {deap.__version__}\nribs {ribs.__version__}")
    print(f"icebox {'found' if HAVE_ICEBOX else 'NOT found'} ({ICEBOX_PATH})")
    return 0


def _list(_a):
    """``bgm list``: print every name a config may use for mode, task, algorithm, backend and descriptors (the
    registries)."""
    from bgm.algorithms import ALGORITHMS
    from bgm.backends import BACKENDS
    from bgm.descriptors import DESCRIPTORS
    from bgm.modes import MODES
    from bgm.tasks import TASKS

    for title, reg in (
        ("modes", MODES),
        ("tasks", TASKS),
        ("algorithms", ALGORITHMS),
        ("backends", BACKENDS),
        ("descriptors", DESCRIPTORS),
    ):
        print(f"{title}: {', '.join(sorted(reg))}")
    return 0


def _validate(a):
    """``bgm validate``: load and check a config (with overrides) and print the resolved settings and the genome
    length, without running anything. Why: catch mistakes before spending time or board hours."""
    from bgm.config import dump_config, load_config
    from bgm.modes import get_mode

    cfg = load_config(a.config, a.set)
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    print(dump_config(cfg))
    print(f"# OK: genome {m.genome_length} bits")
    return 0


def _run(a):
    """``bgm run``: load the config and run it to the end. With ``boards.strategy: per_board`` and several boards,
    one independent run per board is started as its own process (each with one board and its own run name), which
    is how runs on different boards are compared."""
    import subprocess

    from bgm.config import load_config
    from bgm.scheduler import Runner

    cfg = load_config(a.config, a.set)
    if cfg.backend.name != "sim" and cfg.boards.strategy == "per_board" and len(cfg.boards.serials) > 1:
        # one population per board: one process each (decision 13 in docs/decisions/0001-bgm-v1.md)
        procs = []
        for s in cfg.boards.serials:
            sets = [*a.set, f"boards.serials=[{s}]", "boards.strategy=pool", f"name={cfg.name}-{s[-6:]}"]
            cmd = [sys.executable, "-m", "bgm.cli", "run", a.config] + [x for kv in sets for x in ("--set", kv)]
            procs.append(subprocess.Popen(cmd))
        return max(p.wait() for p in procs)
    s = Runner.start(cfg, source=a.config, command=["bgm", *a.argv], overrides=a.set).run()
    print(
        f"done: {s['generations']} generations, best train {s['best_train']:.4f}, held-out {s['heldout']:.4f}"
        f"{' SOLVED' if s['solved'] else ''}"
    )
    return 0


def _resume(a):
    """``bgm resume``: continue a run from its run directory (config and checkpoint are read from there)."""
    from bgm.scheduler import Runner

    s = Runner.resume(a.run_dir).run()
    print(f"done: {s['generations']} generations, held-out {s['heldout']:.4f}{' SOLVED' if s['solved'] else ''}")
    return 0


def _report(a):
    """``bgm report``: print a text summary of a run directory; with ``--plot`` also write a fitness plot."""
    from bgm.recorder.report import plot, summarize

    print(summarize(a.run_dir))
    if a.plot:
        print("plot:", plot(a.run_dir))
    return 0


def _results(a):
    """``bgm results``: turn a finished run directory into a results folder with a README (no LLM involved); prints
    the files written and the row to add to results/README.md."""
    from bgm.recorder.results import make_results

    r = make_results(a.run_dir, a.out_dir, force=a.force)
    print(f"wrote {r['readme']} and {len(r['files'])} files: {', '.join(r['files'])}")
    if not r["figures"]:
        print("no figures: matplotlib is not installed (pip install -e '.[plot]'), then run again with --force")
    print("still to do by hand: the Conclusion in the README (and the Question if notes: was empty)")
    print("optional: ask an agent for a first draft with results/AGENT_PROMPT.md")
    print("row for results/README.md:", r["index_row"])
    return 0


def _safety_rebuild(workers: int) -> int:
    """Rebuild every stored safety mask that no longer loads (built under older safety rules or an older mask
    version), from the mode options recorded in it — the step docs/guide/safety-checks.md requires after any change to
    a safety rule. Masks that still load are left alone."""
    import glob
    import json
    import os

    from bgm.chip import safety_mask
    from bgm.modes import get_mode

    done, n = set(), 0
    for f in sorted(glob.glob(os.path.join(safety_mask.SAFETY_DIR, "*.json"))):
        meta = json.load(open(f))
        opts = dict(meta["options"])
        if "codes" in opts:  # options() names some constructor arguments differently
            opts["input_codes"] = tuple(opts.pop("codes"))
        opts = {k: tuple(v) if isinstance(v, list) and k in ("in_node", "out_node") else v for k, v in opts.items()}
        try:
            m = get_mode(meta["mode"], **opts)
        except TypeError as e:
            print(f"skipping {os.path.basename(f)}: cannot recreate the mode ({e}); use bgm safety build <config>")
            continue
        if m.template_key() != meta["template_key"]:
            print(f"skipping {os.path.basename(f)}: the template changed; use bgm safety build <config>")
            continue
        vk = {k: set(v) for k, v in meta.get("verify_kw", {}).items()}
        key = safety_mask.mask_key(m, meta["clocked"], vk)
        if key in done or safety_mask.load(m, meta["clocked"], vk) is not None:
            continue
        print(f"rebuilding {os.path.basename(f)} -> {key}", flush=True)
        safety_mask.build(m, meta["clocked"], vk, workers=workers)
        done.add(key)
        n += 1
    print(f"{n} mask(s) rebuilt")
    return 0


def _safety(a):
    """``bgm safety build|status CONFIG``: build (minutes; once per template and variant) or report the safety mask
    that lets hardware runs of this config skip the slow full bitstream decode for bitstreams that provably keep the
    verified pin configuration (docs/guide/safety-checks.md). ``status`` exits 1 if the run would use the full check.
    ``bgm safety rebuild`` rebuilds every stored mask that the current safety rules invalidated."""
    import json

    from bgm.chip import safety_mask
    from bgm.chip.interlock import output_cells
    from bgm.config import load_config
    from bgm.modes import get_mode

    if a.action == "rebuild":
        return _safety_rebuild(a.workers)
    if not a.config:
        print("bgm safety build|status needs a config")
        return 2
    cfg = load_config(a.config, a.set)
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    outs = (cfg.backend.params or {}).get("outs")
    verify_kw = {"outputs": output_cells([str(o) for o in outs])} if outs else {}
    if a.action == "build":
        safety_mask.build(m, cfg.clocked, verify_kw, workers=a.workers)
        return 0
    sm = safety_mask.load(m, cfg.clocked, verify_kw)
    if sm is None:
        print(f"no valid safety mask for {cfg.mode.name} (clocked={cfg.clocked}): hardware runs use the full check")
        print(f"build one with: bgm safety build {a.config}")
        return 1
    keep = (
        "mode",
        "clocked",
        "changeable_bits",
        "changeable_by_tile_type",
        "bram_data_bytes",
        "mask_bits",
        "validation",
        "built",
    )
    print(json.dumps({k: sm.meta[k] for k in keep}, indent=1))
    return 0


def main(argv=None) -> int:
    """Parse the command line and call the chosen subcommand; returns the exit code (0 = success). Without a
    subcommand it prints the help and returns 1."""
    p = argparse.ArgumentParser(prog="bgm", description="bitstream graph mapping: evolvable hardware on the iCE40UP5K")
    p.add_argument("--version", action="version", version=f"bgm {__version__}")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("info", help="versions and tool availability").set_defaults(fn=_info)
    sub.add_parser("list", help="registered modes, tasks, algorithms, backends, descriptors").set_defaults(fn=_list)
    for name, fn, hlp in (("run", _run, "start a run"), ("validate", _validate, "check a configuration")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("config")
        s.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override (dotted key)")
        s.set_defaults(fn=fn)
    s = sub.add_parser("report", help="summary of a run directory (--plot: fitness.png)")
    s.add_argument("run_dir")
    s.add_argument("--plot", action="store_true")
    s.set_defaults(fn=_report)
    s = sub.add_parser("results", help="write a results folder (README, figures, configs) from a finished run")
    s.add_argument("run_dir")
    s.add_argument("out_dir", help="e.g. results/<date>_<what>")
    s.add_argument("--force", action="store_true", help="replace an existing README.md")
    s.set_defaults(fn=_results)
    s = sub.add_parser("safety", help="build or show the safety mask that speeds up the bitstream check of a config")
    s.add_argument("action", choices=("build", "status", "rebuild"))
    s.add_argument("config", nargs="?", help="the run config (build, status); rebuild uses the stored masks")
    s.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override (dotted key)")
    s.add_argument("--workers", type=int, default=4, help="processes for the enumeration and validation")
    s.set_defaults(fn=_safety)
    s = sub.add_parser("resume", help="continue a checkpointed run")
    s.add_argument("run_dir")
    s.set_defaults(fn=_resume)
    a = p.parse_args(argv)
    a.argv = list(sys.argv[1:] if argv is None else argv)  # recorded in meta.json by `bgm run`
    if not getattr(a, "fn", None):
        p.print_help()
        return 1
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
