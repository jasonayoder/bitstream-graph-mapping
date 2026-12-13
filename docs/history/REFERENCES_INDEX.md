> **2026-12-02:** the downloaded files listed here moved from `docs/` to the git-ignored `refs/` folder at the repo root
> (e.g. `docs/pico2-ice/…` → `refs/pico2-ice/…`, `docs/references/thompson1996/…` → `refs/references/thompson1996/…`).

# docs/

**Knowledge base (read `00_START_HERE.md` first):**
`00_START_HERE.md`, `01_ICE40_BITSTREAM_AND_TILES.md`, `02_GRAPH_TO_ASC_MAPPING.md`,
`03_SPAN_ROUTING_AND_IO.md`, `04_HARDWARE_AND_ICEFARM.md`, `05_FIRMWARE_V2.md`, `06_RESULTS_LOG.md`,
`07_DECISIONS_AND_OPEN_QUESTIONS.md`, `08_FILE_INDEX.md`.

The rest of this file indexes the downloaded reference material.

# Reference documentation (downloaded 2026-11-24)

## pico2-ice/ — the board (tinyVision.ai)
| File | What | Source |
|---|---|---|
| `site/*.html` | The documentation site: getting started, learn, pinout, PMODs, programming the FPGA and MCU, MicroPython, CRAM API | https://pico2-ice.tinyvision.ai/ |
| `schematic/pico2-ice-Rev2.pdf` | Board schematic, Rev2 (newest in the repo, `main` branch) | https://raw.githubusercontent.com/tinyvision-ai-inc/pico2-ice/main/Board/Rev2/pico2-ice.pdf |
| `schematic/pico2-ice-Rev1.pdf` | Board schematic, Rev1 (the version the docs site links to, `docs` branch) | https://raw.githubusercontent.com/tinyvision-ai-inc/pico2-ice/docs/Board/Rev1/pico2-ice.pdf |
| `schematic/*ibom*.html` | Interactive BOM / board viewer (open in a browser) | from the repo |
| `repo-pico2-ice/` | Hardware repo (shallow clone): `Docs/*.md` (the site's source), `Board/Rev0-2` KiCad files | https://github.com/tinyvision-ai-inc/pico2-ice |
| `repo-pico-ice-sdk/` | Firmware SDK for pico-ice and pico2-ice (shallow clone, commit f3ddedc, 2026-03-06). Pin definitions: `include/boards/pico2_ice.h`; FPGA pin constraints: `rtl/pico_ice.pcf`; examples: `examples/` | https://github.com/tinyvision-ai-inc/pico-ice-sdk |

Note: `~/Desktop/pico-ice-sdk` is an older local clone (2025-10-05).

## lattice-ice40up5k/ — the FPGA (Lattice)
| File | What |
|---|---|
| `FPGA-DS-02008-2-4-iCE40-UltraPlus-Family-Data-Sheet.pdf` | **Datasheet / spec sheet** (v2.4) |
| `FPGA-TN-02001-3-5-iCE40-Programming-Configuration.pdf` | Configuration: SPI loading, boot modes, bitstream loading (v3.5) |
| `FPGA-TN-02026-3-3-iCE40-Technology-Library.pdf` | Primitives: SB_LUT4, SB_DFF*, SB_IO, SB_GB, SB_HFOSC, … (v3.3) |
| `FPGA-TN-02008-1-8-iCE40-Oscillator-User-Guide.pdf` | Internal 48 MHz / 10 kHz oscillators |
| `FPGA-TN-02052-1-4-iCE40-sysCLOCK-PLL-Design-User-Guide.pdf` | PLL |
| `FPGA-TN-02022-1-4-iCE40-SPRAM-User-Guide.pdf` | 1 Mbit single-port RAM |
| `FPGA-TN-02002-1-7-Memory-Usage-Guide-for-iCE40-Devices.pdf` | Block RAM (EBR) |
| `FPGA-TN-02007-1-2-DSP-Function-Usage-Guide-for-iCE40-Devices.pdf` | DSP (MAC16) blocks |
| `FPGA-TN-02010-1-8-…I2C-and-SPI-Hardened-IP-User-Guide.pdf`, `FPGA-TN-02011-…Advanced…` | Hard I2C/SPI IP |
| `FPGA-TN-02021-1-5-iCE40-LED-Driver-User-Guide.pdf` | RGB LED driver (the board's RGB LED) |
| `FPGA-TN-02006-2-4-iCE40-Hardware-Checklist.pdf`, `FPGA-AN-02109-1-0-iCE40-Design-Guidelines.pdf` | Hardware design rules |
| `iCE40UP-5k-Pinout.xlsx`, `iCE40UltraUltraPlusSG48PinMigration.xlsx` | Package pin tables |
| `FPGA-DS-02053-8-8-Package-Diagrams.pdf`, `SN_SG48.pdf` | Package drawings |
| `iCE40UltraPlusProductBrochure.pdf`, `iCE40UltraPlusWhitePaper.pdf` | Overview |

Source: https://www.latticesemi.com/Products/FPGAandCPLD/iCE40UltraPlus (each file via `view_document?document_id=…`).

## rp2350/ — the microcontroller (Raspberry Pi)
| File | What |
|---|---|
| `rp2350-datasheet.pdf` | **RP2350 datasheet / spec sheet** (covers the RP2350B on the pico2-ice) |
| `rp2350-product-brief.pdf` | One-page summary |
| `hardware-design-with-rp2350.pdf` | Board-level design guide |
| `raspberry-pi-pico-c-sdk.pdf` | Pico-series C/C++ SDK manual (the base of pico-ice-sdk) |
| `getting-started-with-pico.pdf` | Toolchain setup, building, picotool, debugging |

Source: https://datasheets.raspberrypi.com/

## bitstream/ — bitstream format
| File | What | Source |
|---|---|---|
| `icestorm-html/*.html` | Project IceStorm docs: overview, format, logic, IO and RAM tiles, UltraPlus | https://prjicestorm.readthedocs.io/en/latest/ |
| `repo-icestorm/` | IceStorm source (shallow clone): docs source, icebox, icepack, chip databases | https://github.com/YosysHQ/icestorm |
| `chipdb-5k.txt` | The UP5K chip database used by our tools (bit-to-function and wire tables) | copied from `/usr/local/share/icebox/` |

The official bitstream/configuration description from Lattice is `lattice-ice40up5k/FPGA-TN-02001-…`.
IceStorm's generated per-tile bit pages exist online only for the 1K and 384 devices (icebox_html has no UP5K mode), so for the UP5K use `chipdb-5k.txt` and our `TILE_ANATOMY.md`.

## References
| File | What | Source |
|---|---|---|
| `references/thompson1996/thompson1996_evolved_circuit.pdf` | Thompson, "An evolved circuit, intrinsic in silicon, entwined with physics" (ICES96, LNCS 1259, 1997) | https://cgi.cse.unsw.edu.au/~cs4601/refs/papers/es97thompson.pdf (approved by the user 2026-11-27) |
| `references/xc6200/xc6200_datasheet_v1.10_1997.pdf` | Xilinx XC6200 data sheet v1.10 (24 Apr 1997); config tables, reset state, edge behaviour. Comparison: `references/xc6200/NOTES.md` | https://ls12-www.cs.tu-dortmund.de/daes/media/documents/teaching/courses/ws1213/ses/6kconf.pdf (approved by the user 2026-11-29) |
| `references/xc6200/xilinx_databook_1996.pdf` | 1996 Xilinx Programmable Logic Data Book; XC6200 v1.0 (1 Jun 1996) at PDF pp. 486-521 | https://ftp.mirrorservice.org/sites/www.bitsavers.org/components/xilinx/_dataBooks/1996_Xilinx_Programmable_Logic_Data_Book.pdf (approved by the user 2026-11-29) |

**Papers of the group this project grows out of (added 2026-12-13, from https://evolvablehardware.github.io; cited,
not downloaded):** Whitley, Yoder, Carpenter, *Resurrecting FPGA intrinsic analog evolvable hardware*, ALIFE 2021,
doi:10.1162/isal_a_00448 · Whitley, Yoder, Carpenter, *Intrinsic evolution of analog circuits using field programmable
gate arrays*, Artificial Life 28(4), 2022, doi:10.1162/artl_a_00377 · Whitley, *Neuroevolving electronic dynamical
networks*, arXiv:2404.04587, 2024 · Loyd, Gaull, Manthey, Carpenter, Whitley, Yoder, *Bitstream Evolution: an
open-source FPGA intrinsic evolvable hardware toolkit*, IEEE Access 13:194896–194914, 2025,
doi:10.1109/ACCESS.2025.3631393 · Loyd, Yoder, *Evolution of wavelets and hardware for satellite image compression*,
IJCCI 2025, Springer, 442–457. Summarised in [the learning page on the background](../learn/background.md).

**Not in git (2026-12-01):** the downloaded third-party files and repository clones listed here are excluded
from the repository (`.gitignore`); re-download them from the links above. `references/user/` (the user's own
files) and small notes such as `references/xc6200/NOTES.md` are tracked.
