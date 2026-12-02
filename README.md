# bitstream-graph-mapping (bgm)

Direct-bitstream evolvable hardware on Lattice **iCE40UP5K** FPGAs (pico2-ice boards, iCEFARM). Circuits are compiled
straight to bitstream bits, so genome changes are small, predictable bit changes. Tasks: Thompson-style analog tone
discrimination and a digital task suite (delay line, sequence detection, counting, debouncing, digital tone).
Algorithms: DEAP-based GAs and pyribs quality-diversity (MAP-Elites, CMA-MAE, novelty).

- Documentation: `docs/` (built with mkdocs; start at `docs/index.md`)
- New package: `src/bgm/` (`pip install -e ".[dev]"`, CLI `bgm`)
- Original research code: repo root and `tone/` (moving to `legacy/`)
- After a reboot: `tools/icefarm_up.sh --go` (see `docs/guide/icefarm-startup.md`)

Status (2026-12-02): v0.1 in development — M1–M5 done, M6/M7 code done and offline-tested; hardware stages wait for
a host RAM fix (`docs/history/19_HOST_RAM_FAULT.md`). Licence: MIT.
