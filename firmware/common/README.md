# firmware/common — code shared by several firmware families

**What it is.** The one source of code that more than one firmware needs. Each family's build copies its own folder
into the build container, so shared files are copied into every family that uses them (by its `build.sh`) and
committed there; never edit a copy — change the source here and rebuild.

| File | What |
|---|---|
| `patch.h` | patch uploads (WORKLOG item 15): the `P` line, applying a patch to the board's base bitstream, the bitstream's checksum (CRC-16) and CRC-32, the block-RAM structure check and the `R` bench line. Used by clocked-digital-stream v4 and timed-analog-measurement v5; tested against bgm (`bgm.chip.bram`) by `tests/slow/test_firmware_patch.py` |
| `gen_patch_files.py` | copies `patch.h` into a family folder and writes its `bram_layout.h` from `src/bgm/data/bram_layout.json` |
