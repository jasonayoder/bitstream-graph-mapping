# timing/bram/loader/ — writing block RAM while a design runs (WORKLOG item 15, M3)

**What it is.** A small FPGA design, the *BRAM loader*, that writes and reads the 30 block RAMs of the iCE40UP5K while
it runs, and the scripts that simulate it, build it and measure it on a board. It answers route (b) of the design note
([`../README.md`](../README.md)): how fast can selected block-RAM words be changed **without reprogramming the FPGA**?

**Why this way.** The lab's [ice40_memory_controller](https://github.com/evolvablehardware/ice40_memory_controller)
does run-time writes over a UART at 115,200 baud on extra FPGA pins (9, 11, 23). The RP2350 would have to drive two of
them, which needs new interlock entries, new firmware and new safety masks. The loader instead uses only the pins every
bgm design has: the clock on pin 35 and data in on pin 26 (both driven by the RP2350, both input-only in the design)
and data out on pin 27. So it runs on the existing clocked-digital-stream firmware (one input bit per clock cycle,
pin 27 sampled after every cycle). It is checked by S3 and the full S4 like any design, and its speed is set by the
stream's clock rate.

**Protocol** (`frames.py`): a write is 31 clock cycles (start bit, write bit, 5-bit block, 8-bit address, 16-bit
word), a read is 33 cycles (the word comes back on pin 27 from cycle 16), and frames may follow each other directly.
At the firmware's fastest stream clock (1 MHz), 31 µs per written word.

```mermaid
flowchart LR
    PC[PC: loader_trial.py] -- "S hz=… bits=frames" + 1-byte patch --> W[iCEFARM worker]
    W -- USB --> RP[RP2350: clocked-digital-stream v4]
    RP -- "clock 35, data 26" --> L[FPGA: bram_loader<br/>30 block RAMs]
    L -- "read words on 27" --> RP
```

| File | What |
|---|---|
| `bram_loader.v` | the loader: a frame receiver, 30 block RAMs (256 × 16 bit each), a word sender |
| `loader.pcf` | its pins: clk 35, din 26 (inputs), dout 27 |
| `frames.py` | the protocol as bits per cycle: write and read frames, finding the read words in the output |
| `stream_tb.cc` | the simulation twin of the stream firmware (CXXRTL), adapted from `ctrnn/sim/stream_tb.cc` |
| `build.sh` | `bitstream` (yosys → nextpnr → icepack, into `build/loader/`) or `sim BITS` (the twin) |
| `loader_trial.py` | `sim` (protocol check), `measure --board E` (read-back at every stream clock rate, time per word), `report` |

The place-and-route tool is the rebuilt nextpnr of the ctrnn work (`ctrnn/build/tools/nextpnr-ice40`; arachne-pnr
bitstreams fail the firmware's header check). The tests are in `tests/slow/test_bram_loader.py`.
