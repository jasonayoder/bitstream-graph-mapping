/*
 * timed-analog-measurement — RP2350 firmware that runs ONE evaluation of an evolved FPGA circuit and measures its
 * output pin over precisely timed segments (high time, rising edges, ADC voltage), optionally while playing a tone
 * into its input pin. Version 5 (history: CHANGELOG.md; formerly "tone4"): v4 + patch uploads (firmware/common/patch.h).
 *
 * How it connects: the iCEFARM worker flashes this firmware when a client reserves a board in the
 * `timed-analog-measurement` state (formerly `tone`); bgm's backend of the same name sends, per evaluation, a header
 * line and a bitstream; this firmware checks the bitstream (interlock), loads the FPGA, runs the segments and prints
 * one result line, which the worker parses and returns. Used by the analog tone task, the pulse-count / oscillation
 * (frequency) tasks and variance maximisation. Folder README: firmware/timed-analog-measurement/README.md.
 *
 * Per bitstream, an optional one-shot header line
 *   T clk=<0|1> div=<n> fa=<Hz> fb=<Hz> settle_us=<us> report=<edges|high|tone_edges|adc> [tonesrc=<pwm|gpout|none>]
 *     [vdec=<n>] seq=A<us>,B<us>,...
 * selects clock on/off (48 MHz / div on GPIO 21 -> FPGA pin 35), the two tones and the segment list.
 * The tone is a square wave on GPIO 24 -> FPGA pin 26; the output is FPGA pin 27 -> GPIO 20.
 * Without a T line: no tone, clock 48 MHz, 1 s count of GPIO 20 edges ("pulses: N"), like iCEFARM's pulsecount.
 *
 * SAFETY RULES (each named in docs/guide/operations.md; from the tone-task safety design, journal 09 section 3):
 *  S1 GPIO 24 (the tone) is driven only after the bitstream passed the interlock, the load succeeded and CDONE
 *     (GPIO 40) reads high (ice_cram_close() does NOT report CDONE); it is released (SIO input with pull-down)
 *     before reporting and on every error path.
 *  S2 GPIO 24 at 2 mA drive, slow slew.
 *  S3 the firmware interlock, interlock_check() (tone_parse.h): size, header, and the output-enable bits of FPGA pins
 *     26 and 35 (driven by the RP2350) must be off, else the bitstream is NOT loaded and nothing is driven
 *     ("tone: rejected").
 *  TONE_ARMED=0 builds never drive GPIO 24 at all (used for interlock tests on hardware, rule S8, disarmed builds for failure tests).
 *
 * Result line (first field stays "pulses: N" so a pulsecount-style parser also works):
 *   pulses: N tone: ok fw=5 n=<segs> fa=<Hz> fb=<Hz> clk=<0|1> div=<n> settle_us=<us> armed=<0|1> adc_overrun=<0|1>
 *     temp0=<C> temp1=<C> seg: <A|B>,<scored_us>,<high_us>,<edges>,<tone_edges>,<adc1_0.1mV>,<adc3_0.1mV>,<high_ns>,
 *     <var1_dec_x100>,<var1_raw_x100>;...
 *   N = sum over segments of the field chosen by report= (edges on GPIO 20, high_us, GPIO 24 edges, or the
 *   per-segment mean of ADC3 in 0.1 mV). temp0/temp1 (die temperature) are printed but contaminated by FPGA activity:
 *   never recorded (docs/guide/operations.md).
 * VERSION 5 (WORKLOG item 15, patch.h): every full bitstream that passes the interlock becomes the board's BASE. Instead
 *   of a bitstream the PC may then send  P n=<bytes> base=<crc32> crc=<crc32>  + a patch (records: 3-byte offset,
 *   2-byte length, data), after the T line: applied to a copy of the base, refused unless both CRC-32s match
 *   ("tone: rejected patch <why>"), then interlock + load + segments as usual. Full uploads behave exactly as in v4.
 * USB OUTPUT (journal 28): every line the firmware sends goes through cdc_write_all() / cdc_status(), which pads a
 *   line whose length is a multiple of 64 with one space before CRLF and waits (<= 200 ms) until the TX FIFO is empty
 *   and the CDC IN endpoint idle — each line is its own USB burst ending with a SHORT packet. Without this, a burst
 *   ending on a full 64-byte packet needed a zero-length packet that never reached the host: the last 64 bytes (the
 *   ready line) stayed stuck and the worker waited forever.
 * DITHERING (journal 12, dithered readout): tonesrc=gpout makes the tone with clock generator GPOUT2 (GPIO 24 function 9) from
 *   clk_usb (48 MHz) with an ODD number of 48 MHz cycles per half period (e.g. 24001 -> 999.958 Hz), so tone edges fall
 *   at 16 different phases of the 13.33 ns sample grid instead of always the same one: the high-time readout then
 *   resolves ~0.83 ns instead of 13.33 ns. tonesrc=pwm keeps the PWM tone (locked to the sampler); tonesrc=none never
 *   drives GPIO 24 (input-free circuits). Divisor changes are synchronised to the end of the output cycle (datasheet
 *   8.1.3.3), so switches are glitch-free; the switch moment is taken from GPIO 24's next rising edge.
 * ANALOG READOUT (docs/reference/analog-wiring.md): the ADC alternates (round robin) between ADC1 = GPIO 41 = J3-19
 *   (wire from J3-9 = FPGA pin 27: raw copy) and ADC3 = GPIO 43 = J3-37 (RC integrator, if fitted), 250 kS/s each,
 *   DMA ring buffer, averaged per segment; also the per-segment ADC1 variance (mean |delta|). Unwired, they read noise.
 *   GPIO 41 and 43 are analog inputs only.
 */
#ifndef TONE_ARMED
#define TONE_ARMED 0
#endif
// TONE_DIAG=1: early-exit paths report a code instead of "pulses: 0" (route A only sees the number):
//   91000000 + k  interlock rejected (k = bit index 0-3; 8 = header; 9 = size)
//   92000000      parameters rejected
//   9300vvvv      FPGA not configured: CDONE read vvvv mV (needs > 1000 mV)
//   9401BCDE..    a load step failed: digits = init/start/open/write/close succeeded (1/0)
#ifndef TONE_DIAG
#define TONE_DIAG 0
#endif

#include <stdio.h>
#include <stdlib.h>
#include "pico/stdlib.h"
#include "pico/stdio.h"
#include "pico/bootrom.h"
#include "hardware/pio.h"
#include "hardware/pwm.h"
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "hardware/watchdog.h"
#include "hardware/adc.h"
#include "hardware/dma.h"
#include "boards.h"
#include "ice_cram.h"
#include "ice_fpga.h"
#include "ice_led.h"
#include "tone.pio.h"
#include "tone_parse.h"
#include "patch.h"

static const unsigned long bitstreamSizeLengthBytes = 104090;
uint8_t bitstream[bitstreamSizeLengthBytes] = {};
static uint8_t base[bitstreamSizeLengthBytes];          // v5: the last full bitstream that passed the interlock
static bool have_base = false;
static uint32_t base_crc32 = 0;
static uint8_t patchbuf[PATCH_MAX];
static PatchCfg pcfg;                                   // v5: one-shot, set by a valid P line
static bool patch_pending = false;

long long watchdogTimout_us = 2'000'000; // bitstream receive timeout (not the HW watchdog)
uint32_t numReceivedBitstreamBytes = 0;

#include "ice_usb.h"
#include "leds_helpers.hpp"

#ifndef FPGA_DATA
#define FPGA_DATA pico2_fpga
#endif

static const uint32_t WATCHDOG_MS = 3000;
static inline void feed(void) { watchdog_update(); }

static const uint OUT_GPIO = 20, CLK_GPIO = 21, TONE_GPIO = 24, CDONE_GPIO = 40;

// CDONE (ICE_DONE|ADC0, GPIO 40) has a 2.2k pull-up AND the "FPGA done" LED D3 straight to ground, so a
// released (configured) CDONE sits at the LED forward voltage (~1.8-2.1 V), near the digital input
// threshold. pico-ice-sdk only initialises the pin in ice_fpga_configured(), which the load path never
// calls (an uninitialised RP2350 pad reads 0). Read it with the ADC instead: configured = > 1000 mV.
static uint32_t cdone_mv(void)
{
    adc_init();
    adc_gpio_init(CDONE_GPIO);                 // GPIO 40 = ADC input 0 on RP2350B (input only)
    adc_select_input(CDONE_GPIO - 40);
    uint32_t acc = 0;
    for (int i = 0; i < 16; i++) acc += adc_read();
    return (acc / 16) * 3300u / 4095u;
}
static ToneCfg cfg;                       // one-shot: cleared after every bitstream
static uint pwm_slice, pwm_chan;

// ---------------------------------------------------------------- output helpers
static void cdc_write_n(const char *s, size_t len)
{
    while (len) {
        uint32_t n = tud_cdc_n_write(0, s, len);
        s += n;
        len -= n;
        tud_cdc_n_write_flush(0);
        tud_task();
        feed();
    }
}

#include "device/usbd_pvt.h"                  // usbd_edpt_busy
static const uint8_t CDC0_EP_IN = 0x82;       // usb_descriptors.c: TUD_CDC_DESCRIPTOR(ITF_NUM_CDC0, ..., EPIN+2, 64)

static void cdc_drain(uint32_t timeout_ms)    // TX FIFO empty and the IN endpoint idle (or timeout: host not reading)
{
    absolute_time_t deadline = make_timeout_time_ms(timeout_ms);
    while (absolute_time_diff_us(get_absolute_time(), deadline) > 0) {
        tud_cdc_n_write_flush(0);
        tud_task();
        feed();
        if (tud_cdc_n_write_available(0) == CFG_TUD_CDC_TX_BUFSIZE && !usbd_edpt_busy(0, CDC0_EP_IN))
            return;
    }
}

// every line goes through here (TX_SAFE: padded so no burst ends on a full packet, one burst per line)
static void cdc_write_all(const char *s)
{
    size_t len = strlen(s);
    cdc_drain(200);
    if (len >= 2 && len % 64 == 0 && s[len - 2] == '\r' && s[len - 1] == '\n') {
        cdc_write_n(s, len - 2);
        cdc_write_n(" \r\n", 3);
    } else {
        cdc_write_n(s, len);
    }
    cdc_drain(200);
}

// status lines: tone3 writes them non-blocking (dropped if the FIFO is full); TX_SAFE sends them like every line
static inline void cdc_status(const char *s)
{
    cdc_write_all(s);
}

// ---------------------------------------------------------------- header lines ("H", "T ...")
static char hline[3000];

enum HDR { HDR_NONE, HDR_DONE, HDR_PATCH, HDR_REJECTED };

// v5: after a refused P line its patch bytes may still be arriving: drop input until it has been quiet for quiet_ms.
static void discard_input(uint32_t quiet_ms)
{
    absolute_time_t last = get_absolute_time();
    while (absolute_time_diff_us(last, get_absolute_time()) < (int64_t)quiet_ms * 1000) {
        feed();
        tud_task();
        uint8_t junk[64];
        if (tud_cdc_n_available(0) > 0) { tud_cdc_n_read(0, junk, sizeof(junk)); last = get_absolute_time(); }
    }
}

static int try_read_header(void)
{
    uint8_t first;
    if (!tud_cdc_n_peek(0, &first) || (first != 'T' && first != 'H' && first != 'P'))
        return HDR_NONE;
    uint n = 0;
    absolute_time_t deadline = make_timeout_time_ms(1000);
    bool eol = false;
    while (n < sizeof(hline) - 1 && absolute_time_diff_us(get_absolute_time(), deadline) > 0) {
        feed();
        tud_task();
        if (tud_cdc_n_available(0) <= 0)
            continue;
        uint8_t c;
        tud_cdc_n_read(0, &c, 1);
        if (c == '\n') { eol = true; break; }
        hline[n++] = (char)c;
    }
    hline[n] = 0;
    if (hline[0] == 'H') {
        cdc_write_all("Recovery test: hanging without feeding the watchdog\r\n");
        absolute_time_t t = make_timeout_time_ms(200);
        while (absolute_time_diff_us(get_absolute_time(), t) > 0)
            tud_task();
        while (true)
            tight_loop_contents();      // watchdog fires -> reboot -> USB bootloader
    }
    if (hline[0] == 'P') {                              // v5: patch line
        char buf[96];
        if (!eol || !patch_parse(hline, &pcfg)) {
            discard_input(300);
            snprintf(buf, sizeof(buf), "pulses: 0 tone: rejected patch params %s\r\n",
                     eol ? pcfg.err : "line too long or timed out");
            cdc_write_all(buf);
            memset(&cfg, 0, sizeof(cfg));
            return HDR_REJECTED;
        }
        cdc_write_all("Patch header accepted\r\n");
        patch_pending = true;
        return HDR_PATCH;
    }
    if (!eol) {
        memset(&cfg, 0, sizeof(cfg));
        cfg.present = 1;
        cfg.valid = 0;
        snprintf(cfg.err, sizeof(cfg.err), "header line too long or timed out");
    } else {
        tone_parse(hline, &cfg);
    }
    char buf[96];
    snprintf(buf, sizeof(buf), "Tone header %s%s\r\n", cfg.valid ? "accepted" : "rejected: ", cfg.valid ? "" : cfg.err);
    cdc_write_all(buf);
    return HDR_DONE;
}

// ---------------------------------------------------------------- analog readout (ADC1, GPIO 41)
static const uint ADC_RAW_GPIO = 41;                 // ADC1, J3-19 (plain wire from J3-9)
static const uint ADC_RC_GPIO = 43;                  // ADC3, J3-37 (10k from J3-9, 100 nF to GND)
#define ADC_RING_BITS 13                              // 8192 bytes = 4096 samples = 8.2 ms at 500 kS/s
static uint16_t adc_ring[1u << (ADC_RING_BITS - 1)] __attribute__((aligned(1u << ADC_RING_BITS)));
static int adc_dma = -1;
static uint32_t adc_rd = 0;
static uint64_t adc_sum[2] = {0, 0}, adc_cnt[2] = {0, 0}, adc_last_us = 0, adc_total = 0;   // [0] = ADC1 raw, [1] = ADC3 RC
static bool adc_overrun = false;
// tone2 variance of ADC1 (raw copy of FPGA pin 27): sum of |x[k] - x[k-1]| over all ADC1 samples (raw, 250 kS/s) and
// over every vdec-th ADC1 sample (decimated; vdec = 25 -> 10 kS/s like iCEFARM VarMax)
static uint64_t vraw_sum = 0, vraw_cnt = 0, vdec_sum = 0, vdec_cnt = 0, adc1_n = 0;
static int32_t vraw_prev = -1, vdec_prev = -1;

static void adc_stream_start(void)
{
    adc_init();
    adc_gpio_init(ADC_RAW_GPIO);                      // analog inputs: digital input and pulls off, never driven
    adc_gpio_init(ADC_RC_GPIO);
    adc_select_input(ADC_RAW_GPIO - 40);              // first conversion = ADC1, then alternate with ADC3
    adc_set_round_robin((1u << (ADC_RAW_GPIO - 40)) | (1u << (ADC_RC_GPIO - 40)));
    adc_fifo_setup(true, true, 1, false, false);      // FIFO on, DREQ at 1 sample, 12-bit samples
    adc_set_clkdiv(0);                                // free-running at the maximum rate (500 kS/s)
    adc_dma = dma_claim_unused_channel(true);
    dma_channel_config c = dma_channel_get_default_config(adc_dma);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_16);
    channel_config_set_read_increment(&c, false);
    channel_config_set_write_increment(&c, true);
    channel_config_set_ring(&c, true, ADC_RING_BITS);
    channel_config_set_dreq(&c, DREQ_ADC);
    adc_rd = 0; adc_total = 0; adc_overrun = false;
    adc_sum[0] = adc_sum[1] = adc_cnt[0] = adc_cnt[1] = 0;
    vraw_sum = vraw_cnt = vdec_sum = vdec_cnt = adc1_n = 0; vraw_prev = vdec_prev = -1;
    dma_channel_configure(adc_dma, &c, adc_ring, &adc_hw->fifo, 0x0FFFFFFF, true);
    adc_last_us = time_us_64();
    adc_run(true);
}

static inline void adc_consume(void)
{
    if (adc_dma < 0) return;
    uint64_t now = time_us_64();
    if (now - adc_last_us > 7000) adc_overrun = true;  // ring holds 8.2 ms: older samples may be lost
    adc_last_us = now;
    uint32_t wr = (((uint32_t)dma_hw->ch[adc_dma].write_addr - (uint32_t)adc_ring) >> 1) & ((1u << (ADC_RING_BITS - 1)) - 1);
    while (adc_rd != wr) {
        int ch = (int)(adc_total & 1);                // round robin: even samples ADC1, odd samples ADC3
        int32_t x = adc_ring[adc_rd];
        adc_sum[ch] += (uint32_t)x;
        adc_cnt[ch]++;
        if (ch == 0) {                                  // ADC1 variance (tone2)
            if (vraw_prev >= 0) { vraw_sum += (uint32_t)(x > vraw_prev ? x - vraw_prev : vraw_prev - x); vraw_cnt++; }
            vraw_prev = x;
            if (adc1_n++ % (cfg.vdec ? cfg.vdec : 25u) == 0) {
                if (vdec_prev >= 0) { vdec_sum += (uint32_t)(x > vdec_prev ? x - vdec_prev : vdec_prev - x); vdec_cnt++; }
                vdec_prev = x;
            }
        }
        adc_total++;
        adc_rd = (adc_rd + 1) & ((1u << (ADC_RING_BITS - 1)) - 1);
    }
}

static void adc_stream_stop(void)
{
    if (adc_dma < 0) return;
    adc_run(false);
    adc_set_round_robin(0);
    dma_channel_abort(adc_dma);
    dma_channel_unclaim(adc_dma);
    adc_dma = -1;
    adc_fifo_drain();
}

// ---------------------------------------------------------------- counters (pio0 only, GPIO base 0)
static uint sm_edges20, sm_high20, sm_edges24, off_edges, off_high;

static void counters_init(void)
{
    gpio_init(OUT_GPIO);
    gpio_disable_pulls(OUT_GPIO);
    gpio_set_dir(OUT_GPIO, GPIO_IN);
    gpio_init(TONE_GPIO);                   // released: SIO input with pull-down
    gpio_set_dir(TONE_GPIO, GPIO_IN);
    gpio_pull_down(TONE_GPIO);
    pwm_slice = pwm_gpio_to_slice_num(TONE_GPIO);   // slice 4 A (GPIO 9 = 4 B is the blue LED, but it is SIO)
    pwm_chan = pwm_gpio_to_channel(TONE_GPIO);
    off_edges = pio_add_program(pio0, &count_pulses_program);
    off_high = pio_add_program(pio0, &high_count_program);
    sm_edges20 = 0; sm_high20 = 1; sm_edges24 = 2;
    pio_sm_claim(pio0, sm_edges20); pio_sm_claim(pio0, sm_high20); pio_sm_claim(pio0, sm_edges24);
    pio_sm_config c = count_pulses_program_get_default_config(off_edges);
    sm_config_set_in_pins(&c, OUT_GPIO);
    pio_sm_init(pio0, sm_edges20, off_edges, &c);
    c = count_pulses_program_get_default_config(off_edges);
    sm_config_set_in_pins(&c, TONE_GPIO);
    pio_sm_init(pio0, sm_edges24, off_edges, &c);
    c = high_count_program_get_default_config(off_high);
    sm_config_set_jmp_pin(&c, OUT_GPIO);
    pio_sm_init(pio0, sm_high20, off_high, &c);
}

static void counters_start(void)
{
    uint32_t mask = (1u << sm_edges20) | (1u << sm_high20) | (1u << sm_edges24);
    pio_set_sm_mask_enabled(pio0, mask, false);
    const uint sms[3] = {sm_edges20, sm_high20, sm_edges24};
    const uint offs[3] = {off_edges, off_high, off_edges};
    for (int i = 0; i < 3; i++) {
        pio_sm_clear_fifos(pio0, sms[i]);
        pio_sm_restart(pio0, sms[i]);
        pio_sm_exec(pio0, sms[i], pio_encode_set(pio_x, 0));
        pio_sm_exec(pio0, sms[i], pio_encode_jmp(offs[i]));
    }
    pio_enable_sm_mask_in_sync(pio0, mask);
}

static void counters_stop(void)
{
    pio_set_sm_mask_enabled(pio0, (1u << sm_edges20) | (1u << sm_high20) | (1u << sm_edges24), false);
}

static inline uint32_t read_count(uint sm)       // safe on a running SM: does not touch X or the PC
{
    pio_sm_exec(pio0, sm, pio_encode_mov(pio_isr, pio_x));
    pio_sm_exec(pio0, sm, pio_encode_push(false, false));
    return 0u - pio_sm_get_blocking(pio0, sm);
}

struct Snap { uint64_t t; uint32_t e20, h20, e24; uint64_t asum[2], acnt[2], vrs, vrc, vds, vdc; };
static inline Snap snap(void)
{
    Snap s;
    adc_consume();
    s.asum[0] = adc_sum[0]; s.asum[1] = adc_sum[1]; s.acnt[0] = adc_cnt[0]; s.acnt[1] = adc_cnt[1];
    s.vrs = vraw_sum; s.vrc = vraw_cnt; s.vds = vdec_sum; s.vdc = vdec_cnt;
    s.t = time_us_64();
    s.e20 = read_count(sm_edges20);
    s.h20 = read_count(sm_high20);
    s.e24 = read_count(sm_edges24);
    return s;
}

static void wait_until(uint64_t t)
{
    while (true) {
        uint64_t now = time_us_64();
        if (now >= t) break;
        if (t - now > 2000) tud_task();         // service USB only when far from the deadline
        adc_consume();
        feed();
    }
}

// ---------------------------------------------------------------- clock + tone
static void clock_apply(int on, uint32_t div)
{
    if (on) {
        clock_gpio_init(CLK_GPIO, CLOCKS_CLK_GPOUT0_CTRL_AUXSRC_VALUE_CLK_USB, (float)div);
    } else {
        gpio_init(CLK_GPIO);                     // FPGA pin 35 is an input (interlock): hold it low
        gpio_set_dir(CLK_GPIO, GPIO_OUT);
        gpio_put(CLK_GPIO, 0);
    }
}

static uint32_t pwm_div, top_a, top_b;
static uint32_t gp_div_a, gp_div_b;                   // tonesrc=gpout: GPOUT2 divisors (even, half-period odd)
static double fa_act, fb_act;
static bool tone_driving = false;

static bool tone_setup(uint32_t fa, uint32_t fb)
{
    uint32_t sys = clock_get_hz(clk_sys);
    uint32_t fmin = fa < fb ? fa : fb;
    pwm_div = (uint32_t)((sys + (uint64_t)fmin * 65536 - 1) / ((uint64_t)fmin * 65536));
    if (pwm_div < 1) pwm_div = 1;
    if (pwm_div > 255) return false;
    top_a = (uint32_t)(((uint64_t)sys + (uint64_t)pwm_div * fa / 2) / ((uint64_t)pwm_div * fa)) - 1;
    top_b = (uint32_t)(((uint64_t)sys + (uint64_t)pwm_div * fb / 2) / ((uint64_t)pwm_div * fb)) - 1;
    if (top_a < 3 || top_b < 3 || top_a > 65535 || top_b > 65535) return false;
    fa_act = (double)sys / ((double)pwm_div * (top_a + 1));
    fb_act = (double)sys / ((double)pwm_div * (top_b + 1));
    pwm_slice = pwm_gpio_to_slice_num(TONE_GPIO);
    pwm_chan = pwm_gpio_to_channel(TONE_GPIO);
    return true;
}

static uint32_t gp_div_for(uint32_t f)
{
    uint32_t usb = clock_get_hz(clk_usb);
    uint32_t h = (uint32_t)((usb / 2 + f / 2) / f);   // 48 MHz cycles per half period, rounded
    if ((h & 1u) == 0) h += 1;                         // odd: edges walk through all 16 sample phases
    return 2 * h;
}

static uint64_t wait_edge24(bool to_high, uint64_t limit)   // time of the next rising (true) / falling edge
{
    while (gpio_get(TONE_GPIO) == to_high && time_us_64() < limit) feed();
    while (gpio_get(TONE_GPIO) != to_high && time_us_64() < limit) feed();
    return time_us_64();
}
static uint64_t wait_rise24(uint64_t limit) { return wait_edge24(true, limit); }

static bool tone_setup_gpout(uint32_t fa, uint32_t fb)
{
    gp_div_a = gp_div_for(fa);
    gp_div_b = gp_div_for(fb);
    if (gp_div_a > 65535 || gp_div_b > 65535 || gp_div_a < 8 || gp_div_b < 8) return false;
    fa_act = (double)clock_get_hz(clk_usb) / gp_div_a;
    fb_act = (double)clock_get_hz(clk_usb) / gp_div_b;
    return true;
}

static void tone_release(void)            // S1 (drive only after a verified load): always safe to call
{
    gpio_init(TONE_GPIO);                 // function SIO, input -> no longer driven
    gpio_set_dir(TONE_GPIO, GPIO_IN);
    gpio_pull_down(TONE_GPIO);
    pwm_set_enabled(pwm_slice, false);
    clock_stop(clk_gpout2);               // GPOUT2 tone source off (harmless if unused); pin already released
    tone_driving = false;
}

static uint64_t tone_start(char t)
{
    if (cfg.tonesrc == 2) { (void)t; return time_us_64(); }   // tone2: no stimulus, GPIO 24 stays released
#if TONE_ARMED
    if (cfg.tonesrc == 1) {
        // divisor BEFORE enable (the SDK's clock_gpio_init enables first, so the first cycle would run at
        // the previous divisor: found 2026-11-28, 10 edges lost at 10 kHz after a 1 kHz run)
        clocks_hw->clk[clk_gpout2].ctrl = 0;
        clocks_hw->clk[clk_gpout2].div = (t == 'A' ? gp_div_a : gp_div_b) << CLOCKS_CLK_GPOUT0_DIV_INT_LSB;
        clocks_hw->clk[clk_gpout2].ctrl = (CLOCKS_CLK_GPOUT2_CTRL_AUXSRC_VALUE_CLK_USB << CLOCKS_CLK_GPOUT0_CTRL_AUXSRC_LSB)
                                          | CLOCKS_CLK_GPOUT0_CTRL_ENABLE_BITS;
        gpio_set_drive_strength(TONE_GPIO, GPIO_DRIVE_STRENGTH_2MA);
        gpio_set_slew_rate(TONE_GPIO, GPIO_SLEW_RATE_SLOW);
        gpio_set_function(TONE_GPIO, GPIO_FUNC_GPCK);       // starts driving GPIO 24
        tone_driving = true;
        uint32_t d = t == 'A' ? gp_div_a : gp_div_b;
        return wait_rise24(time_us_64() + 3ull * 1000000ull * d / clock_get_hz(clk_usb) + 20);   // tone start
    }
    uint32_t top = t == 'A' ? top_a : top_b;
    pwm_config c = pwm_get_default_config();
    pwm_config_set_clkdiv_int(&c, pwm_div);
    pwm_config_set_wrap(&c, top);
    pwm_init(pwm_slice, &c, false);                       // counter 0, disabled, output low
    pwm_set_chan_level(pwm_slice, pwm_chan, (top + 1) / 2);
    gpio_set_drive_strength(TONE_GPIO, GPIO_DRIVE_STRENGTH_2MA);
    gpio_set_slew_rate(TONE_GPIO, GPIO_SLEW_RATE_SLOW);
    gpio_set_function(TONE_GPIO, GPIO_FUNC_PWM);          // starts driving (low)
    tone_driving = true;
    pwm_set_enabled(pwm_slice, true);
    return time_us_64();
#else
    (void)t;                                              // disarmed build: GPIO 24 is never driven
    return time_us_64();
#endif
}

// Switch to tone t at the next period boundary (TOP/CC are double-buffered and latch at wrap).
// Returns the time (us) at which the new tone starts.
static Snap switch_snap;                  // tonesrc=gpout: counters read right at the detected switch edge
static bool switch_snap_valid = false;

static uint64_t tone_switch(char cur, char t)
{
    switch_snap_valid = false;
    if (cfg.tonesrc == 2) { (void)cur; (void)t; return time_us_64(); }
#if TONE_ARMED
    if (cfg.tonesrc == 1) {
        // Measure where the change takes effect instead of assuming the divider's semantics. The divisor
        // change was observed (2026-11-28) to take effect within a cycle (half-period granularity), so
        // compare HALF-periods: write the new divisor right after a rising edge, then timestamp every
        // edge; the switch is the edge that starts the first half-interval matching the new tone.
        // (Even divisors with an odd half: high and low halves are equal, h cycles each.)
        uint32_t dnew = t == 'A' ? gp_div_a : gp_div_b;
        uint32_t dcur = cur == 'A' ? gp_div_a : gp_div_b;
        uint32_t usb = clock_get_hz(clk_usb);
        int64_t hcur = (int64_t)(500000ull * dcur / usb), hnew = (int64_t)(500000ull * dnew / usb);
        uint64_t limit = time_us_64() + 12ull * (uint64_t)(hcur > hnew ? hcur : hnew) + 20;
        // The switch is only RECOGNISED one new half-period after it happened, so the counters are read at
        // every edge and the reading taken at the switch edge is kept (exact segment attribution; found
        // 2026-11-28: reading after recognition shifted up to one half-period into the previous segment).
        uint64_t prev = wait_rise24(limit);
        Snap prev_snap = snap();
        clocks_hw->clk[clk_gpout2].div = dnew << CLOCKS_CLK_GPOUT0_DIV_INT_LSB;
        bool next_high = false;                              // after a rising edge the next edge falls
        for (int k = 0; k < 8 && time_us_64() < limit; k++) {
            uint64_t e = wait_edge24(next_high, limit);
            Snap es = snap();
            int64_t iv = (int64_t)(e - prev);
            int64_t dn = iv - hnew, dc = iv - hcur;
            if ((dn < 0 ? -dn : dn) < (dc < 0 ? -dc : dc)) {             // [prev, e] is a new half-period
                switch_snap = prev_snap; switch_snap_valid = true;
                return prev;
            }
            prev = e; prev_snap = es;
            next_high = !next_high;
        }
        switch_snap = prev_snap; switch_snap_valid = true;   // fallback (should not happen)
        return prev;
    }
    uint32_t top_cur = cur == 'A' ? top_a : top_b;
    uint32_t top = t == 'A' ? top_a : top_b;
    while (pwm_get_counter(pwm_slice) >= top_cur / 2) feed();   // write early in a period: no ambiguity
    pwm_set_wrap(pwm_slice, top);
    pwm_set_chan_level(pwm_slice, pwm_chan, (top + 1) / 2);
    uint32_t ctr = pwm_get_counter(pwm_slice);
    uint64_t now = time_us_64();
    uint64_t rem_cycles = (uint64_t)(top_cur - ctr + 1) * pwm_div;
    return now + (rem_cycles * 1000000ull) / clock_get_hz(clk_sys);
#else
    (void)cur; (void)t;
    return time_us_64();
#endif
}

// ---------------------------------------------------------------- one evaluation
static char res[22000];

// WARNING (journal 25, VarMax replicate, section CORRECTION): this reading is CONTAMINATED by FPGA activity (the sensor shares the ADC supply with the
// switching FPGA: 27.5 C with constants, ~4 C with a 17 MHz oscillator on the same board). It is NOT a temperature while a circuit
// runs; the host (bgm) deliberately does not record it. A valid reading needs the sensor sampled with the FPGA unconfigured.
// v3 (2026-12-09): RP2350 die temperature, as in clocked-digital-stream v2 (datasheet: T = 27 - (V - 0.706) / 0.001721,
// 32 conversions averaged). Read before the timed window (temp0) and after it (temp1), never during it: the sensor
// shares the ADC with the ADC1 variance sampling.
static float temp_c(void)
{
    adc_init();
    adc_set_temp_sensor_enabled(true);
    adc_select_input(ADC_TEMPERATURE_CHANNEL_NUM);
    uint32_t acc = 0;
    for (int i = 0; i < 32; i++) acc += adc_read();
    adc_set_temp_sensor_enabled(false);
    float v = (float)acc / 32.0f * 3.3f / 4095.0f;
    return 27.0f - (v - 0.706f) / 0.001721f;
}

static void evaluate_and_report(void)
{
    uint32_t sys = clock_get_hz(clk_sys);
    if (!cfg.present) {                              // plain pulsecount behaviour, no tone
        counters_start();
        Snap a = snap();
        wait_until(a.t + 1000000);
        Snap b = snap();
        counters_stop();
        snprintf(res, sizeof(res), "pulses: %lu tone: none window_us: %llu\r\n",
                 (unsigned long)(b.e20 - a.e20), (unsigned long long)(b.t - a.t));
        cdc_write_all(res);
        return;
    }
    if ((cfg.tonesrc != 2 && !tone_setup(cfg.fa, cfg.fb)) || (cfg.tonesrc == 1 && !tone_setup_gpout(cfg.fa, cfg.fb))) {
        cdc_write_all("pulses: 0 tone: error pwm setup\r\n");
        return;
    }
    clock_apply(cfg.clk, cfg.div);
    float temp0 = temp_c();                            // before the timed window
    adc_stream_start();
    counters_start();
    int n = snprintf(res, sizeof(res), "pulses: %%PULSES%% tone: ok fw=5 n=%u fa=%.3f fb=%.3f clk=%d div=%lu settle_us=%lu armed=%d tonesrc=%d adc_overrun=%%OVR%% temp0=%.1f temp1=%%TMP%% seg:",
                     cfg.nseg, fa_act, fb_act, cfg.clk, (unsigned long)cfg.div, (unsigned long)cfg.settle_us, TONE_ARMED, cfg.tonesrc, temp0);
    uint64_t total = 0;
    uint64_t seg_start = tone_start(cfg.tone[0]);      // gpout: the first real rising edge
    bool start_from_switch = false;                    // gpout: start segment i at the switch-edge reading
    for (int i = 0; i < cfg.nseg; i++) {
        Snap s;
        if (start_from_switch && cfg.settle_us == 0) {
            s = switch_snap;                          // the edge where the new tone began (found 2026-11-28:
        } else {                                      // reading after recognition lost up to a half-period)
            wait_until(seg_start + cfg.settle_us);
            s = snap();                               // scored part of segment i starts here
        }
        start_from_switch = false;
        uint64_t boundary = seg_start + cfg.us[i];
        uint64_t next_start;
        Snap e;
        if (i + 1 < cfg.nseg && cfg.tone[i + 1] != cfg.tone[i]) {
            wait_until(boundary);
            next_start = tone_switch(cfg.tone[i], cfg.tone[i + 1]);
            if (switch_snap_valid) {
                e = switch_snap;                              // gpout: reading taken at the switch edge
                start_from_switch = true;                     // ... which is also where segment i+1 begins
            } else {
                wait_until(next_start);                       // pwm: switch moment predicted, wait for it
                e = snap();
            }
        } else {
            wait_until(boundary);
            e = snap();
            next_start = e.t;
        }
        uint32_t high_us = (uint32_t)(((uint64_t)(e.h20 - s.h20) * 2ull * 1000000ull) / sys);
        uint64_t high_ns = ((uint64_t)(e.h20 - s.h20) * 2ull * 1000000000ull) / sys;   // finer, for dithering
        uint32_t edges = e.e20 - s.e20, tedges = e.e24 - s.e24;
        uint32_t a01[2];
        for (int c = 0; c < 2; c++) {
            uint64_t dn = e.acnt[c] - s.acnt[c];
            a01[c] = dn ? (uint32_t)(((e.asum[c] - s.asum[c]) * 33000ull) / (dn * 4095ull)) : 0;
        }
        uint64_t dvr = e.vrc - s.vrc, dvd = e.vdc - s.vdc;
        uint32_t var_raw = dvr ? (uint32_t)(((e.vrs - s.vrs) * 100ull) / dvr) : 0;   // mean |delta| x 100 (ADC counts)
        uint32_t var_dec = dvd ? (uint32_t)(((e.vds - s.vds) * 100ull) / dvd) : 0;
        uint64_t val = cfg.report == REP_EDGES ? edges : cfg.report == REP_HIGH ? high_us
                     : cfg.report == REP_TONE_EDGES ? tedges : a01[1];
        total += val;
        if (n < (int)sizeof(res) - 64)
            n += snprintf(res + n, sizeof(res) - n, "%s%c,%llu,%lu,%lu,%lu,%lu,%lu,%llu,%lu,%lu", i ? ";" : " ", cfg.tone[i],
                          (unsigned long long)(e.t - s.t), (unsigned long)high_us, (unsigned long)edges,
                          (unsigned long)tedges, (unsigned long)a01[0], (unsigned long)a01[1],
                          (unsigned long long)high_ns, (unsigned long)var_dec, (unsigned long)var_raw);
        seg_start = next_start;
    }
    tone_release();                                    // S1 (drive only after a verified load): release before reporting
    counters_stop();
    adc_stream_stop();
    float temp1 = temp_c();                            // after the timed window (fixed width 5, left-aligned: fills %TMP%)
    n += snprintf(res + n, sizeof(res) - n, "\r\n");
    // fill in the pulses value (kept first on the line for the pulsecount parser)
    char num[24];
    snprintf(num, sizeof(num), "%llu", (unsigned long long)total);
    char *o = strstr(res, "%OVR%");
    if (o) { o[0] = adc_overrun ? '1' : '0'; memmove(o + 1, o + 5, strlen(o + 5) + 1); }
    char *tp = strstr(res, "%TMP%");
    if (tp) { char t[8]; snprintf(t, sizeof(t), "%-5.1f", (double)temp1); memcpy(tp, t, 5); }
    char *p = strstr(res, "%PULSES%");
    if (p) {
        size_t nl = strlen(num), pl = 8;
        memmove(p + nl, p + pl, strlen(p + pl) + 1);
        memcpy(p, num, nl);
    }
    cdc_write_all(res);
}

// Load + evaluate one received bitstream (replaces the FLASH_FPGA body of edge-counter-10ch, formerly pulse_count_v2).
static void flash_and_evaluate(void);

// ---------------------------------------------------------------- flashing (unchanged)
enum STATES
{
    INIT,
    WAIT_FOR_USB_CONNECTION,
    USB_CONNECTED,
    USB_DISCONNECTED,
    WAIT_FOR_BITSTREAM_TRANSFER,
    TRANSFER_BITSTREAM,
    FLASH_FPGA,
    IDLE
};
enum STATES currentState = INIT;
enum STATES previousState = INIT;

struct FlashTimePacket
{
    long long initTime;
    long long startTime;
    long long openTime;
    long long writeTime;
    long long closeTime;
};

FlashTimePacket benchmarkFlashTime(const uint8_t *bitstream, uint32_t size)
{
    FlashTimePacket r;
    auto t1 = get_absolute_time();
    r.initTime = ice_fpga_init(FPGA_DATA, 48) != 0 ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.startTime = ice_fpga_start(FPGA_DATA) != 0 ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.openTime = ice_cram_open(FPGA_DATA) != true ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.writeTime = ice_cram_write(bitstream, size) != 0 ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.closeTime = ice_cram_close() != true ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    return r;
}

// NOT FOR PICO1-ice board
int main(void)
{
    // --- safety net: a previous hang/panic -> go straight to the ROM USB bootloader
    if (watchdog_enable_caused_reboot())
        reset_usb_boot(0, 0);
    watchdog_enable(WATCHDOG_MS, true);

    absolute_time_t startTime;

    ice_led_init();
    bool green_status = true;
    bool blue_status = false;
    bool red_status = true;
    ice_led_red(red_status);
    ice_led_green(green_status);

    ice_usb_init();
    stdio_init_all();

    counters_init();
    feed();

    while (1) {
        startTime = get_absolute_time();
        currentState = WAIT_FOR_USB_CONNECTION;
        while (!tud_cdc_connected())
        {
            feed();
            tud_task();
            sleep_ms(10);
        }
        cdc_status("USB Connected :)\r\n");
        currentState = USB_CONNECTED;
        green_status = true;
        ice_led_green(green_status);
        red_status = false;
        ice_led_red(red_status);

        startTime = get_absolute_time();
        auto numBytesAvailable = -1;
        auto bitstreamStartTime = get_absolute_time();
        bool done = false;
        while (1)
        {
            feed();
            if (done)
                break;
            tud_task();
            switch (currentState)
            {
            case USB_CONNECTED:
                if (previousState != currentState && previousState != INIT)
                {
                    red_status = false;
                    ice_led_red(red_status);
                    green_status = true;
                    ice_led_green(green_status);
                    cdc_status("USB Reconnected :)\r\n");
                    previousState = currentState;
                }
                currentState = WAIT_FOR_BITSTREAM_TRANSFER;
                break;
            case USB_DISCONNECTED:
                if (!tud_cdc_connected())
                {
                    if (previousState != currentState)
                    {
                        red_status = true;
                        ice_led_red(red_status);
                        green_status = false;
                        ice_led_green(green_status);
                        cdc_status("USB Disconnected :(\r\n");
                        previousState = currentState;
                    }
                    else if (absolute_time_diff_us(startTime, get_absolute_time()) > blinkPeriod_us / 2)
                    {
                        red_status = !red_status;
                        ice_led_red(red_status);
                        startTime = get_absolute_time();
                    }
                }
                else
                {
                    previousState = currentState;
                    currentState = USB_CONNECTED;
                }
                break;

            case WAIT_FOR_BITSTREAM_TRANSFER:
                if (previousState != currentState)
                {
                    cdc_status("Waiting for bitstream transfer\r\n");
                    previousState = currentState;
                }
                if (absolute_time_diff_us(startTime, get_absolute_time()) > blinkPeriod_us / 2)
                {
                    green_status = !green_status;
                    ice_led_green(green_status);
                    startTime = get_absolute_time();
                }
                if (tud_cdc_available())
                {
                    int h = patch_pending ? (int)HDR_NONE : try_read_header();   // patch bytes are not a header
                    if (h == HDR_DONE)
                        break;
                    if (h == HDR_REJECTED) { currentState = IDLE; break; }
                    if (h == HDR_PATCH && !tud_cdc_available())
                        break;                          // the patch bytes follow: TRANSFER starts when they arrive
                    cdc_status("Bitstream transfer started\r\n");
                    currentState = TRANSFER_BITSTREAM;
                }
                if (!tud_cdc_connected())
                    currentState = USB_DISCONNECTED;
                break;
            case TRANSFER_BITSTREAM:
                if (previousState != currentState)
                {
                    numReceivedBitstreamBytes = 0;
                    bitstreamStartTime = get_absolute_time();
                    green_status = false;
                    ice_led_green(green_status);
                    blue_status = true;
                    ice_led_blue(blue_status);
                    cdc_status(patch_pending ? "Receiving patch\r\n" : "Receiving bitstream\r\n");
                    previousState = currentState;
                }
                if (!tud_cdc_connected())
                {
                    previousState = currentState;
                    currentState = USB_DISCONNECTED;
                    blue_status = false;
                    ice_led_blue(blue_status);
                    numReceivedBitstreamBytes = 0;
                    patch_pending = false;
                    break;
                }
                if (absolute_time_diff_us(startTime, get_absolute_time()) > blinkPeriod_us / 2)
                {
                    blue_status = !blue_status;
                    ice_led_blue(blue_status);
                    startTime = get_absolute_time();
                }
                if (absolute_time_diff_us(bitstreamStartTime, get_absolute_time()) > watchdogTimout_us)
                {
                    char buf[64];
                    snprintf(buf, 64, "Watchdog timeout, %lu bytes received of %lu\r\n",
                             (unsigned long)numReceivedBitstreamBytes,
                             (unsigned long)(patch_pending ? pcfg.n : bitstreamSizeLengthBytes));
                    patch_pending = false;
                    cdc_status(buf);
                    previousState = currentState;
                    currentState = WAIT_FOR_BITSTREAM_TRANSFER;
                    blue_status = false;
                    ice_led_blue(blue_status);
                    bitstreamStartTime = get_absolute_time();
                }
                numBytesAvailable = tud_cdc_n_available(0);
                {
                    uint8_t *rx = patch_pending ? patchbuf : bitstream;       // v5: a patch goes to its own buffer
                    uint32_t want = patch_pending ? pcfg.n : bitstreamSizeLengthBytes;
                    if (numBytesAvailable > 0)
                    {
                        int numToRead = numBytesAvailable;
                        if (numReceivedBitstreamBytes + numBytesAvailable > want)
                            numToRead = want - numReceivedBitstreamBytes;
                        uint32_t count = tud_cdc_n_read(0, &rx[numReceivedBitstreamBytes], numToRead);
                        numReceivedBitstreamBytes += count;
                    }
                    if (numReceivedBitstreamBytes < want)
                        break;
                }
                {
                    char buf[64];
                    if (patch_pending)
                        snprintf(buf, 64, "Received patch in %lu us (%lu bytes)\r\n",
                                 (unsigned long)absolute_time_diff_us(bitstreamStartTime, get_absolute_time()),
                                 (unsigned long)pcfg.n);
                    else
                        snprintf(buf, 64, "Received bitstream in %lu us :)\r\n",
                                 (unsigned long)absolute_time_diff_us(bitstreamStartTime, get_absolute_time()));
                    cdc_status(buf);
                    previousState = currentState;
                    currentState = FLASH_FPGA;
                }
                break;
            case FLASH_FPGA:
                if (previousState != currentState)
                {
                    blue_status = true;
                    ice_led_blue(blue_status);
                    red_status = true;
                    ice_led_red(red_status);
                    cdc_status("Flashing FPGA\r\n");
                    previousState = currentState;
                }
                flash_and_evaluate();
                currentState = IDLE;
                break;
            case IDLE:
                if (previousState != currentState)
                {
                    blue_status = true;
                    ice_led_blue(blue_status);
                    green_status = true;
                    ice_led_green(green_status);
                    red_status = true;
                    ice_led_red(red_status);
                    cdc_status("IDLE\r\n");
                    previousState = currentState;
                }
                done = true;
                break;
            default:
                blue_status = false;
                ice_led_blue(blue_status);
                green_status = false;
                ice_led_green(green_status);
                red_status = true;
                ice_led_red(red_status);
                if (absolute_time_diff_us(startTime, get_absolute_time()) > blinkPeriod_us * 2)
                {
                    cdc_status("UNKNOWN STATE\r\n");
                    startTime = get_absolute_time();
                }
                break;
            }
        }
    }
    return 0;
}


// ---------------------------------------------------------------- load + evaluate (safety rules S1 drive only after a verified load, S3 firmware interlock)
// v5: build the bitstream from the base and the received patch. Returns 0 if OK, else the reason (nothing loaded).
static const char *apply_received_patch(void)
{
    crc_tabs_init();
    if (!have_base) return "no base";
    if (pcfg.base_crc != base_crc32) return "base";     // the board holds another base: the PC sends a full upload
    auto t0 = get_absolute_time();
    const char *why = patch_apply(base, patchbuf, pcfg.n, bitstream);
    if (why) return why;
    if (crc32_of(bitstream, bitstreamSizeLengthBytes) != pcfg.crc) return "crc";
    char buf[64];
    snprintf(buf, sizeof(buf), "Patch applied in %lu us\r\n", (unsigned long)absolute_time_diff_us(t0, get_absolute_time()));
    cdc_write_all(buf);
    return 0;
}

static void flash_and_evaluate(void)
{
    char buf[160];
    bool patched = patch_pending;
    patch_pending = false;
    if (patched) {
        const char *why = apply_received_patch();
        if (why) {                                      // never load a bitstream the PC did not verify
            snprintf(buf, sizeof(buf), "pulses: 0 tone: rejected patch %s\r\n", why);
            cdc_write_all(buf);
            memset(&cfg, 0, sizeof(cfg));
            return;
        }
    }
    const char *bad = interlock_check(bitstream, bitstreamSizeLengthBytes);
    if (bad) {                                          // S3 (firmware interlock): never load, never drive
        unsigned long code = 0;
#if TONE_DIAG
        code = 91000000ul + (!strcmp(bad, "header") ? 8 : !strcmp(bad, "size") ? 9 : 0);
        for (uint32_t k = 0; k < IL_NBITS; k++) if (!strcmp(bad, IL_NAMES[k])) code = 91000000ul + k;
#endif
        snprintf(buf, sizeof(buf), "pulses: %lu tone: rejected interlock %s\r\n", code, bad);
        cdc_write_all(buf);
        memset(&cfg, 0, sizeof(cfg));
        return;
    }
    if (cfg.present && !cfg.valid) {                   // invalid parameters: do not run anything
        snprintf(buf, sizeof(buf), "pulses: %lu tone: rejected params %s\r\n", TONE_DIAG ? 92000000ul : 0ul, cfg.err);
        cdc_write_all(buf);
        memset(&cfg, 0, sizeof(cfg));
        return;
    }
    if (!patched) {                                     // v5: a full bitstream that passed the interlock = the new base
        crc_tabs_init();
        auto t0 = get_absolute_time();
        memcpy(base, bitstream, bitstreamSizeLengthBytes);
        base_crc32 = crc32_of(base, bitstreamSizeLengthBytes);
        have_base = true;
        snprintf(buf, sizeof(buf), "Base stored crc=%08lx in %lu us\r\n", (unsigned long)base_crc32,
                 (unsigned long)absolute_time_diff_us(t0, get_absolute_time()));
        cdc_write_all(buf);
    }
    tone_release();                                     // S1 (drive only after a verified load): GPIO 24 released before (re)loading
    FlashTimePacket ft = benchmarkFlashTime(bitstream, bitstreamSizeLengthBytes);
    feed();
    uint32_t mv = cdone_mv();                           // ice_cram_close() does not report CDONE
    bool cdone = mv > 1000;
    snprintf(buf, sizeof(buf),
             "FPGA Flash times (us): init %lld, start %lld, open %lld, write %lld, close %lld, cdone %lu mV\r\n",
             ft.initTime, ft.startTime, ft.openTime, ft.writeTime, ft.closeTime, (unsigned long)mv);
    cdc_write_all(buf);
    if (!cdone || ft.initTime < 0 || ft.startTime < 0 || ft.openTime < 0 || ft.writeTime < 0 || ft.closeTime < 0) {
        unsigned long code = 0;
#if TONE_DIAG
        bool steps_ok = ft.initTime >= 0 && ft.startTime >= 0 && ft.openTime >= 0 && ft.writeTime >= 0 && ft.closeTime >= 0;
        code = steps_ok ? 93000000ul + mv
                        : 94000000ul + 10000ul * (ft.initTime >= 0) + 1000ul * (ft.startTime >= 0)
                          + 100ul * (ft.openTime >= 0) + 10ul * (ft.writeTime >= 0) + 1ul * (ft.closeTime >= 0);
#endif
        snprintf(buf, sizeof(buf), "pulses: %lu tone: error fpga not configured\r\n", code);
        cdc_write_all(buf);
        memset(&cfg, 0, sizeof(cfg));
        return;
    }
    evaluate_and_report();
    tone_release();                                     // belt and braces
    memset(&cfg, 0, sizeof(cfg));                       // one-shot header
}
