/*
 * clocked-digital-stream — RP2350 firmware that tests an evolved FPGA circuit as a DIGITAL circuit: it steps the
 * FPGA's clock one cycle at a time, feeds one input bit per cycle and samples the output after every cycle.
 * Version 3 (history: CHANGELOG.md; formerly "stream3").
 *
 * How it connects: the iCEFARM worker flashes this firmware when a client reserves a board in the
 * `clocked-digital-stream` state (formerly `stream`); bgm's backend of the same name sends, per evaluation, a header
 * line with the whole input bit stream and a bitstream; this firmware checks the bitstream (interlock), loads the FPGA,
 * runs the stream and prints one result line with the sampled output bits, which the worker parses and returns. Used
 * by all digital tasks (delay line, sequence detectors, pulse counter, debouncer, digital tone discrimination). Folder
 * README: firmware/clocked-digital-stream/README.md.
 *
 * Per bitstream, a one-shot header line
 *   S hz=<125000|250000|500000|1000000> n=<cycles> bits=<hex, LSB-first nibbles> [outs=<pin,pin,...>]
 * gives the input bit for every FPGA clock cycle. After the load, a PIO state machine (pio0) steps the
 * FPGA clock (GPIO 21 -> FPGA pin 35): bit t on GPIO 24 (-> pin 26) before rising edge t, pin 27 (GPIO 20)
 * sampled after edge t (with outs=: up to 9 output pins sampled the same way).
 * Result:  pulses: <ones> stream: ok n=<n> hz=<hz> armed=<0|1> temp_c=<C> out=<hex> [o<pin>=<hex> ...]
 *   (temp_c is printed but contaminated by FPGA activity: never recorded.)
 * ZERO START: the 48 MHz clock that ice_fpga_init() starts on GPIO 21 is stopped (pin held low) BEFORE the
 * bitstream is written, so the configured fabric sees no clock edge before stream cycle 0.
 * USB OUTPUT (journal 28): every line goes through cdc_line() — one USB burst per line, a line whose length is a
 * multiple of 64 padded by one space — so no burst ends on a full 64-byte packet (that needed a zero-length packet
 * which never reached the host: the ready line stayed stuck and the worker waited forever).
 *
 * SAFETY RULES (each named in docs/guide/operations.md; from the tone-task safety design, journal 09 section 3):
 *  S1 GPIO 24 is driven only after the interlock passed, the load succeeded and CDONE reads high; it is
 *     released (SIO input, pull-down) after the run and on every error path. GPIO 21 is left low.
 *  S2 GPIO 24 at 2 mA drive, slow slew.
 *  S3 the firmware interlock, interlock_check(): size, header, and the output-enable bits of FPGA pins 26 and 35
 *     (driven by the RP2350) must be off, else the bitstream is not loaded.
 *  STREAM_ARMED=0 builds never run the stream (interlock tests on hardware, rule S8, disarmed builds for failure tests).
 */
#ifndef STREAM_ARMED
#define STREAM_ARMED 0
#endif
#ifndef STREAM_DIAG
#define STREAM_DIAG 0
#endif
#include <stdio.h>
#include <stdlib.h>
#include "pico/stdlib.h"
#include "pico/stdio.h"
#include "pico/bootrom.h"
#include "hardware/pio.h"
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "hardware/watchdog.h"
#include "hardware/adc.h"
#include "boards.h"
#include "ice_cram.h"
#include "ice_fpga.h"
#include "ice_led.h"
#include "stream.pio.h"
#include "stream_parse.h"

static const unsigned long bitstreamSizeLengthBytes = 104090;
uint8_t bitstream[bitstreamSizeLengthBytes] = {};

long long watchdogTimout_us = 2'000'000; // bitstream receive timeout (not the HW watchdog)
uint32_t numReceivedBitstreamBytes = 0;

#include "ice_usb.h"
#include "leds_helpers.hpp"

#ifndef FPGA_DATA
#define FPGA_DATA pico2_fpga
#endif

static const uint32_t WATCHDOG_MS = 3000;
static inline void feed(void) { watchdog_update(); }

static const uint OUT_GPIO = 20, CLK_GPIO = 21, IN_GPIO = 24, CDONE_GPIO = 40;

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
static StreamCfg cfg;                     // one-shot: cleared after every bitstream

// ---------------------------------------------------------------- output helpers
// ---------------------------------------------------------------- USB output (journal 28: TX_SAFE fix)
// The bug: a burst that ends with a FULL 64-byte packet needs a zero-length packet to end the host's read; that packet
// never arrived, so Linux cdc-acm kept the last 64 bytes (ending with the ready line) in a half-full 128-byte buffer and
// the worker waited forever. TX_SAFE: every line is its own burst (wait until the TX FIFO is empty and the CDC IN
// endpoint idle, <= 200 ms) and a line whose length is a multiple of 64 gets one space before CRLF, so every burst ends
// with a SHORT packet and no zero-length packet is ever needed.
#include "device/usbd_pvt.h"                  // usbd_edpt_busy
static const uint8_t CDC0_EP_IN = 0x82;       // usb_descriptors.c: TUD_CDC_DESCRIPTOR(ITF_NUM_CDC0, ..., EPIN+2, 64)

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

static void cdc_line(const char *s)           // one line = one burst, never ending on a full packet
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

static void cdc_write_all(const char *s) { cdc_line(s); }

// ---------------------------------------------------------------- header line ("H", "S ...")
static char hline[STREAM_HDR_MAX + 8];

static bool try_read_header(void)
{
    uint8_t first;
    if (!tud_cdc_n_peek(0, &first) || (first != 'S' && first != 'H'))
        return false;
    uint n = 0;
    absolute_time_t deadline = make_timeout_time_ms(3000);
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
    if (!eol) {
        memset(&cfg, 0, sizeof(cfg));
        cfg.present = 1;
        cfg.valid = 0;
        snprintf(cfg.err, sizeof(cfg.err), "header line too long or timed out");
    } else {
        stream_parse(hline, &cfg);
    }
    char buf[96];
    snprintf(buf, sizeof(buf), "Stream header %s%s\r\n", cfg.valid ? "accepted" : "rejected: ", cfg.valid ? "" : cfg.err);
    cdc_write_all(buf);
    return true;
}

// ---------------------------------------------------------------- pins
static void pins_release(void)                // S1 (drive only after a verified load): always safe to call
{
    gpio_init(IN_GPIO);                       // SIO input with pull-down
    gpio_set_dir(IN_GPIO, GPIO_IN);
    gpio_pull_down(IN_GPIO);
    gpio_init(CLK_GPIO);                      // FPGA pin 35 is an input (interlock): hold the clock low
    gpio_set_dir(CLK_GPIO, GPIO_OUT);
    gpio_put(CLK_GPIO, 0);
}

// ---------------------------------------------------------------- the stream (pio0)
static uint32_t outw[STREAM_MAX_N / 32];
static uint32_t outm[STREAM_MAX_OUTS][STREAM_MAX_N / 32];     // multi-output samples per pin
static char res[STREAM_MAX_OUTS * (STREAM_MAX_N / 4 + 8) + 256];

// WARNING (journal 25, VarMax replicate, section CORRECTION): contaminated by FPGA activity while a circuit runs (see timed-analog-measurement v3): not a temperature, not
// recorded by bgm.
// RP2350 die temperature (datasheet: T = 27 - (V - 0.706) / 0.001721), averaged over 32 conversions.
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

// GPIOs of every possible FPGA output: SIO inputs, no pulls (the FPGA may drive them; rule S1 applies to outputs too).
static void outputs_as_inputs(void)
{
    for (int j = 0; j < STREAM_MAX_OUTS; j++) {
        gpio_init(SP_GPIO[j]);
        gpio_disable_pulls(SP_GPIO[j]);
        gpio_set_dir(SP_GPIO[j], GPIO_IN);
    }
}

static bool run_stream(void)
{
    const bool multi = cfg.nouts > 0;
    const pio_program_t *prog = multi ? &stream_multi_program : &stream_program;
    const uint nw = (cfg.n + 31) / 32;
    const uint nr = multi ? cfg.n : nw;                  // words to read: one per cycle (multi) or packed bits
    if (!pio_can_add_program(pio0, prog)) return false;
    uint off = pio_add_program(pio0, prog);
    int smi = pio_claim_unused_sm(pio0, false);
    if (smi < 0) { pio_remove_program(pio0, prog, off); return false; }
    uint sm = (uint)smi;
    pio_sm_config c = multi ? stream_multi_program_get_default_config(off) : stream_program_get_default_config(off);
    sm_config_set_out_pins(&c, IN_GPIO, 1);
    sm_config_set_sideset_pins(&c, CLK_GPIO);
    sm_config_set_in_pins(&c, OUT_GPIO);
    sm_config_set_out_shift(&c, true, true, 32);         // shift right, autopull at 32
    sm_config_set_in_shift(&c, true, true, 32);          // shift right, autopush at 32
    sm_config_set_clkdiv(&c, (float)clock_get_hz(clk_sys) / ((multi ? 31.0f : 30.0f) * (float)cfg.hz));
    outputs_as_inputs();                                 // includes OUT_GPIO (20)
    if (multi) memset(outm, 0, sizeof(outm));
    gpio_set_drive_strength(IN_GPIO, GPIO_DRIVE_STRENGTH_2MA);   // S2 (weakest drive)
    gpio_set_slew_rate(IN_GPIO, GPIO_SLEW_RATE_SLOW);
    gpio_put(CLK_GPIO, 0);
    pio_gpio_init(pio0, IN_GPIO);
    pio_gpio_init(pio0, CLK_GPIO);
    pio_sm_set_pins_with_mask(pio0, sm, 0, (1u << IN_GPIO) | (1u << CLK_GPIO));     // both low first
    pio_sm_set_consecutive_pindirs(pio0, sm, IN_GPIO, 1, true);
    pio_sm_set_consecutive_pindirs(pio0, sm, CLK_GPIO, 1, true);
    pio_sm_init(pio0, sm, off, &c);
    pio_sm_clear_fifos(pio0, sm);
    pio_sm_set_enabled(pio0, sm, true);
    uint wi = 0, ri = 0;
    absolute_time_t deadline = make_timeout_time_ms(2000);     // 16384 cycles at 125 kHz = 131 ms
    bool ok = true;
    while (ri < nr) {
        feed();
        while (wi < nw && !pio_sm_is_tx_fifo_full(pio0, sm))
            pio_sm_put(pio0, sm, cfg.words[wi++]);
        while (ri < nr && !pio_sm_is_rx_fifo_empty(pio0, sm)) {
            uint32_t w = pio_sm_get(pio0, sm);
            if (!multi) { outw[ri++] = w; continue; }
            for (uint32_t j = 0; j < cfg.nouts; j++)        // a stall only stretches a clock phase (no extra edge)
                outm[j][ri / 32] |= ((w >> (cfg.gpio[j] - 20)) & 1u) << (ri % 32);
            ri++;
        }
        if (absolute_time_diff_us(get_absolute_time(), deadline) <= 0) { ok = false; break; }
    }
    pio_sm_set_enabled(pio0, sm, false);
    pio_sm_unclaim(pio0, sm);
    pio_remove_program(pio0, prog, off);
    pins_release();                                         // S1 (drive only after a verified load)
    return ok;
}

static void evaluate_and_report(void)
{
    if (!cfg.present) {
        cdc_write_all("pulses: 0 stream: none\r\n");
        return;
    }
#if STREAM_ARMED
    if (!run_stream()) {
        cdc_write_all("pulses: 0 stream: error pio\r\n");
        return;
    }
    float tc = temp_c();
    const uint32_t *first = outw;                        // "out" = pin 27 (or the first listed output)
    if (cfg.nouts) {
        first = outm[0];
        for (uint32_t j = 0; j < cfg.nouts; j++) if (cfg.outs[j] == 27) first = outm[j];
    }
    uint32_t ones = 0;
    for (uint32_t i = 0; i < cfg.n; i++) ones += (first[i / 32] >> (i % 32)) & 1u;
    int k = snprintf(res, sizeof(res), "pulses: %lu stream: ok n=%lu hz=%lu armed=1 temp_c=%.1f out=",
                     (unsigned long)ones, (unsigned long)cfg.n, (unsigned long)cfg.hz, (double)tc);
    stream_hex(first, cfg.n, res + k);
    for (uint32_t j = 0; j < cfg.nouts; j++) {
        k = (int)strlen(res);
        k += snprintf(res + k, sizeof(res) - (size_t)k, " o%u=", (unsigned)cfg.outs[j]);
        stream_hex(outm[j], cfg.n, res + k);
    }
    strcat(res, "\r\n");
    cdc_write_all(res);
#else
    char buf[96];
    snprintf(buf, sizeof(buf), "pulses: 0 stream: ok n=%lu hz=%lu armed=0 out=\r\n", (unsigned long)cfg.n, (unsigned long)cfg.hz);
    cdc_write_all(buf);
#endif
}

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

    pins_release();                 // GPIO 24 input/pull-down, clock pin low (S1, drive only after a verified load)
    outputs_as_inputs();            // every FPGA output pin's GPIO is an input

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
        cdc_line("USB Connected :)\r\n");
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
                    cdc_line("USB Reconnected :)\r\n");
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
                        cdc_line("USB Disconnected :(\r\n");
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
                    cdc_line("Waiting for bitstream transfer\r\n");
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
                    if (try_read_header())
                        break;
                    cdc_line("Bitstream transfer started\r\n");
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
                    cdc_line("Receiving bitstream\r\n");
                    previousState = currentState;
                }
                if (!tud_cdc_connected())
                {
                    previousState = currentState;
                    currentState = USB_DISCONNECTED;
                    blue_status = false;
                    ice_led_blue(blue_status);
                    numReceivedBitstreamBytes = 0;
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
                             (unsigned long)numReceivedBitstreamBytes, (unsigned long)bitstreamSizeLengthBytes);
                    cdc_line(buf);
                    previousState = currentState;
                    currentState = WAIT_FOR_BITSTREAM_TRANSFER;
                    blue_status = false;
                    ice_led_blue(blue_status);
                    bitstreamStartTime = get_absolute_time();
                }
                numBytesAvailable = tud_cdc_n_available(0);
                if (numBytesAvailable > 0)
                {
                    int numToRead = numBytesAvailable;
                    if (numReceivedBitstreamBytes + numBytesAvailable > bitstreamSizeLengthBytes)
                        numToRead = bitstreamSizeLengthBytes - numReceivedBitstreamBytes;
                    uint32_t count = tud_cdc_n_read(0, &bitstream[numReceivedBitstreamBytes], numToRead);
                    numReceivedBitstreamBytes += count;
                }
                if (numReceivedBitstreamBytes >= bitstreamSizeLengthBytes)
                {
                    char buf[64];
                    snprintf(buf, 64, "Received bitstream in %lu us :)\r\n",
                             (unsigned long)absolute_time_diff_us(bitstreamStartTime, get_absolute_time()));
                    cdc_line(buf);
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
                    cdc_line("Flashing FPGA\r\n");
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
                    cdc_line("IDLE\r\n");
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
                    cdc_line("UNKNOWN STATE\r\n");
                    startTime = get_absolute_time();
                }
                break;
            }
        }
    }
    return 0;
}


// ---------------------------------------------------------------- load + evaluate (safety rules S1 drive only after a verified load, S3 firmware interlock)
static FlashTimePacket load_with_clock_stopped(const uint8_t *bs, uint32_t size)
{
    // like benchmarkFlashTime(), but the 48 MHz clock that ice_fpga_init() starts on GPIO 21 is stopped
    // before the bitstream is written: zero start, no clock edge before stream cycle 0 (docs/17)
    FlashTimePacket r;
    auto t1 = get_absolute_time();
    r.initTime = ice_fpga_init(FPGA_DATA, 48) != 0 ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    pins_release();                                     // clock pin -> SIO output low
    t1 = get_absolute_time();
    r.startTime = ice_fpga_start(FPGA_DATA) != 0 ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.openTime = ice_cram_open(FPGA_DATA) != true ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.writeTime = ice_cram_write(bs, size) != 0 ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    t1 = get_absolute_time();
    r.closeTime = ice_cram_close() != true ? -1 : absolute_time_diff_us(t1, get_absolute_time());
    pins_release();                                     // and again, in case the loader touched it
    return r;
}

static void flash_and_evaluate(void)
{
    char buf[160];
    const char *bad = interlock_check(bitstream, bitstreamSizeLengthBytes);
    if (bad) {                                          // S3 (firmware interlock): never load, never drive
        snprintf(buf, sizeof(buf), "pulses: 0 stream: rejected interlock %s\r\n", bad);
        cdc_write_all(buf);
        memset(&cfg, 0, sizeof(cfg));
        return;
    }
    if (cfg.present && !cfg.valid) {                   // invalid parameters: do not run anything
        snprintf(buf, sizeof(buf), "pulses: 0 stream: rejected params %s\r\n", cfg.err);
        cdc_write_all(buf);
        memset(&cfg, 0, sizeof(cfg));
        return;
    }
    pins_release();                                     // S1 (drive only after a verified load): release before (re)loading
    FlashTimePacket ft = load_with_clock_stopped(bitstream, bitstreamSizeLengthBytes);
    feed();
    uint32_t mv = cdone_mv();
    bool cdone = mv > 1000;
    snprintf(buf, sizeof(buf),
             "FPGA Flash times (us): init %lld, start %lld, open %lld, write %lld, close %lld, cdone %lu mV\r\n",
             ft.initTime, ft.startTime, ft.openTime, ft.writeTime, ft.closeTime, (unsigned long)mv);
    cdc_write_all(buf);
    if (!cdone || ft.initTime < 0 || ft.startTime < 0 || ft.openTime < 0 || ft.writeTime < 0 || ft.closeTime < 0) {
        snprintf(buf, sizeof(buf), "pulses: %lu stream: error fpga not configured\r\n", STREAM_DIAG ? 93000000ul + mv : 0ul);
        cdc_write_all(buf);
        memset(&cfg, 0, sizeof(cfg));
        return;
    }
    evaluate_and_report();
    pins_release();                                     // belt and braces
    memset(&cfg, 0, sizeof(cfg));                       // one-shot header
}
