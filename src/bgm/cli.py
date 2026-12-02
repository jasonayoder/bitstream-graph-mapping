"""Command-line interface: ``bgm <command>``."""

from __future__ import annotations

import argparse
import sys

from bgm import __version__


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bgm", description="Direct-bitstream evolvable hardware on iCE40UP5K.")
    p.add_argument("--version", action="version", version=f"bgm {__version__}")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("info", help="show versions and environment")
    args = p.parse_args(argv)
    if args.cmd == "info":
        import deap
        import numpy
        import ribs

        print(f"bgm {__version__} | numpy {numpy.__version__} | deap {deap.__version__} | ribs {ribs.__version__}")
        return 0
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
