"""Command line: ``bgm run CONFIG [--set k=v]``, ``bgm resume RUN_DIR``, ``bgm validate CONFIG``, ``bgm list``,
``bgm info``."""

from __future__ import annotations

import argparse
import sys

from bgm import __version__


def _info(_a):
    import deap
    import numpy
    import ribs

    from bgm.chip.env import HAVE_ICEBOX, ICEBOX_PATH

    print(f"bgm {__version__}\nnumpy {numpy.__version__}\ndeap {deap.__version__}\nribs {ribs.__version__}")
    print(f"icebox {'found' if HAVE_ICEBOX else 'NOT found'} ({ICEBOX_PATH})")
    return 0


def _list(_a):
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
    from bgm.config import dump_config, load_config
    from bgm.modes import get_mode

    cfg = load_config(a.config, a.set)
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    print(dump_config(cfg))
    print(f"# OK: genome {m.genome_length} bits")
    return 0


def _run(a):
    import subprocess

    from bgm.config import load_config
    from bgm.scheduler import Runner

    cfg = load_config(a.config, a.set)
    if cfg.backend.name != "sim" and cfg.boards.strategy == "per_board" and len(cfg.boards.serials) > 1:
        # one population per board: one process each (decision 13)
        procs = []
        for s in cfg.boards.serials:
            sets = [*a.set, f"boards.serials=[{s}]", "boards.strategy=pool", f"name={cfg.name}-{s[-6:]}"]
            cmd = [sys.executable, "-m", "bgm.cli", "run", a.config] + [x for kv in sets for x in ("--set", kv)]
            procs.append(subprocess.Popen(cmd))
        return max(p.wait() for p in procs)
    s = Runner.start(cfg).run()
    print(
        f"done: {s['generations']} generations, best train {s['best_train']:.4f}, held-out {s['heldout']:.4f}"
        f"{' SOLVED' if s['solved'] else ''}"
    )
    return 0


def _resume(a):
    from bgm.scheduler import Runner

    s = Runner.resume(a.run_dir).run()
    print(f"done: {s['generations']} generations, held-out {s['heldout']:.4f}{' SOLVED' if s['solved'] else ''}")
    return 0


def _report(a):
    from bgm.recorder.report import plot, summarize

    print(summarize(a.run_dir))
    if a.plot:
        print("plot:", plot(a.run_dir))
    return 0


def main(argv=None) -> int:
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
    s = sub.add_parser("resume", help="continue a checkpointed run")
    s.add_argument("run_dir")
    s.set_defaults(fn=_resume)
    a = p.parse_args(argv)
    if not getattr(a, "fn", None):
        p.print_help()
        return 1
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
