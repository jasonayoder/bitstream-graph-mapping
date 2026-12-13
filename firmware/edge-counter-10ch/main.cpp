/*
 * MIT License
 *
 * Copyright (c) 2023 tinyVision.ai
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */

/*
 * edge-counter-10ch — RP2350 firmware that counts rising edges on 10 FPGA output pins at once, in one hardware-timed
 * window (default 1 s, or set per bitstream with a "W<us>" line). Formerly "pulse_count_v2" (history: CHANGELOG.md).
 *
 * How it connects: the iCEFARM worker flashes it for the `edge-counter-10ch` state (formerly `pulsecount_v2`); a
 * client sends a bitstream (104090 bytes, optionally preceded by "W<us>\n"); the firmware loads it, counts edges on
 * GPIO 20, 22, 23, ..., 30 (= FPGA pins 27, 20, 19, 26, 23, 21, 18, 9, 11, 25; map in journal 03, IO template and span routing) and prints
 * "pulses: N window_us: W ch: 20=N 22=N ...". Used by the legacy research runs and kept as a reference design for
 * multi-output measurements; bgm itself counts frequency with timed-analog-measurement. Built variant: STAGE=3,
 * FEAT_LAYOUT=2, FEAT_CHANNELS=10, FEAT_WINDOW_ONESHOT=1, TX_SAFE=1 (see CMakeLists.txt).
 *
 * Development history (the switches below still exist): a staged, drop-in variant of iCEFARM's pulse_count firmware,
 * built with -DSTAGE=0..3 so changes could be tried on hardware one at a time.
 *
 * ALL STAGES - remote-recovery safety net
 *   - The hardware watchdog is enabled at the top of main() (WATCHDOG_MS) and fed in every loop.
 *   - If the firmware hangs or panics, the watchdog resets the chip. On the next start, main()
 *     sees watchdog_enable_caused_reboot() and immediately reboots into the RP2350 ROM USB
 *     bootloader (it does NOT run this firmware again). The board then appears as the UF2 drive
 *     that iCEFARM's FlashState already knows how to flash, so it can be recovered remotely.
 *   - Recovery test hook: if the host sends the line "H\n" instead of a bitstream, the firmware
 *     stops feeding the watchdog on purpose. Bitstreams begin with 0xFF, so this cannot happen
 *     by accident. Used once to prove recovery works before trusting later stages.
 *   - USB setup, bitstream protocol (exactly 104090 bytes), status lines and LEDs are unchanged.
 *
 * STAGE 0  original measurement code (to_ms_since_boot()+1000 window, GPIO 20 only) + safety net.
 *          Output identical to the deployed firmware.
 * STAGE 1  hardware-timed window: counter started, hardware alarm stops it; the measured window is
 *          reported ("pulses: N window_us: W").
 * STAGE 2  + counts 10 GPIOs in the same window ("... ch: 20=N 22=N ...").
 * STAGE 3  + optional "W<us>\n" line before a bitstream sets the window (1 ms - 10 s).
 * In every stage the result line starts with "pulses: N" (N = GPIO 20 = FPGA pin 27), so
 * iCEFARM's existing pulsecount parser keeps working.
 */

#ifndef STAGE
#define STAGE 3
#endif
// Independent feature flags (default from STAGE; variants override them on the command line):
//   FEAT_HEADER_W  accept the "W<us>" window header         (stage 3)
//   FEAT_CHANNELS  1 = GPIO 20 only, 4 = one PIO block, 10 = three PIO blocks
#ifndef FEAT_HEADER_W
#define FEAT_HEADER_W (STAGE >= 3)
#endif
#ifndef FEAT_CHANNELS
#define FEAT_CHANNELS (STAGE >= 2 ? 10 : 1)
#endif
//   FEAT_LAYOUT    0 = original layout (channel i -> PIO i/4, every used PIO at GPIO base 16)
//                  1 = loader-safe layout: pico-ice-sdk loads the FPGA through a PIO state machine
//                      on pio1 (else pio0) at GPIO base 0 (pins 4/6), so pio1 keeps base 0 and >= 1
//                      free SM. Channels: 8 = pio0+pio2 only; 10 = + GPIO 22/27 on pio1 SM0-1.
//                  2 = like 1, but the 10 GPIOs really wired to the shared FPGA pins (20, 22-30)
//   FEAT_PIO1_BASE GPIO base for pio1 in layout 1 (default 0; 16 = negative control, loader breaks)
#ifndef FEAT_LAYOUT
#define FEAT_LAYOUT 0
#endif
#ifndef FEAT_PIO1_BASE
#define FEAT_PIO1_BASE 0
#endif
//   FEAT_REPORT_CH channel index whose count is reported as "pulses: N" (default 0 = GPIO 20). Route A only
//                  sees that number, so one build per channel reads every pin without changing iCEFARM.
//   FEAT_WINDOW_ONESHOT  1 = a W header applies to one bitstream, then the window returns to 1 s.
//                  0 (s3, s3d) = the window stays at the last W value (found 2026-11-26: a header-less
//                  bitstream after "W10000" was counted for 10 ms).
#ifndef FEAT_WINDOW_ONESHOT
#define FEAT_WINDOW_ONESHOT 0
#endif
#ifndef FEAT_REPORT_CH
#define FEAT_REPORT_CH 0
#endif

#include <stdio.h>
#include <stdlib.h>
#include "pico/stdlib.h"
#include "pico/stdio.h"
#include "pico/bootrom.h"
#include "hardware/pio.h"
#include "hardware/sync.h"
#include "hardware/watchdog.h"
#include "boards.h"
#include "ice_cram.h"
#include "ice_fpga.h"
#include "ice_led.h"

#if STAGE == 0
#include "pulse_count_gpio20.pio.h"
#else
#include "pulse_count.pio.h"
#endif

static const unsigned long bitstreamSizeLengthBytes = 104090;
uint8_t bitstream[bitstreamSizeLengthBytes] = {};

long long watchdogTimout_us = 2'000'000; // 2 seconds (bitstream receive timeout, not the HW watchdog)
uint32_t numReceivedBitstreamBytes = 0;

#include "ice_usb.h"
#include "leds_helpers.hpp"

#ifndef FPGA_DATA
#define FPGA_DATA pico2_fpga
#endif

static const uint32_t WATCHDOG_MS = 3000;
static inline void feed(void) { watchdog_update(); }

#ifndef TX_SAFE
#define TX_SAFE 0                             // 1 = the USB output fix of journal 28 (variant s3f); 0 = original behaviour
#endif
#if TX_SAFE
#include <string.h>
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
static inline void cdc_status(const char *s) { cdc_line(s); }
#else
static inline void cdc_status(const char *s) { tud_cdc_n_write_str(0, s); tud_cdc_n_write_flush(0); }
#endif

// ---------------------------------------------------------------- header lines ("H", "W<us>")
static const uint32_t DEFAULT_WINDOW_US = 1'000'000;
static const uint32_t MIN_WINDOW_US = 1'000;
static const uint32_t MAX_WINDOW_US = 10'000'000;
static uint32_t window_us = DEFAULT_WINDOW_US;

// Returns true if a header line was consumed (the caller keeps waiting for the bitstream).
static bool try_read_header(void)
{
    uint8_t first;
    if (!tud_cdc_n_peek(0, &first) || (first != 'W' && first != 'H'))
        return false;
    char line[24];
    uint n = 0;
    absolute_time_t deadline = make_timeout_time_ms(500);
    while (n < sizeof(line) - 1 && absolute_time_diff_us(get_absolute_time(), deadline) > 0) {
        feed();
        tud_task();
        if (tud_cdc_n_available(0) <= 0)
            continue;
        uint8_t c;
        tud_cdc_n_read(0, &c, 1);
        if (c == '\n')
            break;
        line[n++] = (char)c;
    }
    line[n] = 0;
    char buf[64];
    if (line[0] == 'H') {
        cdc_status("Recovery test: hanging without feeding the watchdog\r\n");
        absolute_time_t t = make_timeout_time_ms(200);
        while (absolute_time_diff_us(get_absolute_time(), t) > 0)
            tud_task();                 // let the message go out
        while (true)
            tight_loop_contents();      // watchdog fires -> reboot -> USB bootloader
    }
#if FEAT_HEADER_W
    unsigned long v = strtoul(line + 1, NULL, 10);
    if (v >= MIN_WINDOW_US && v <= MAX_WINDOW_US) {
        window_us = (uint32_t)v;
        snprintf(buf, sizeof(buf), "Window set to %lu us\r\n", (unsigned long)window_us);
    } else {
        snprintf(buf, sizeof(buf), "Window rejected: %s\r\n", line);
    }
#else
    snprintf(buf, sizeof(buf), "Window header ignored (stage %d)\r\n", STAGE);
#endif
    cdc_status(buf);
    return true;
}

// ---------------------------------------------------------------- measurement
#if STAGE == 0
// Original iCEFARM code path, unchanged apart from feeding the watchdog.
static PIO pio0_used;
static uint sm0_used;
static void channels_init(void)
{
    gpio_init(20);
    gpio_disable_pulls(20);
    gpio_put(20, false);
    gpio_set_dir(20, GPIO_IN);
    uint offset;
    pio_claim_free_sm_and_add_program(&count_pulses_gpio20_program, &pio0_used, &sm0_used, &offset);
    pio_sm_config config = count_pulses_gpio20_program_get_default_config(offset);
    pio_sm_init(pio0_used, sm0_used, offset, &config);
    pio_sm_set_enabled(pio0_used, sm0_used, true);
}
static int format_result(char *res, size_t len)
{
    pio_sm_exec(pio0_used, sm0_used, pio_encode_set(pio_x, 0));
    int time = to_ms_since_boot(get_absolute_time());
    time += 1000;
    while (to_ms_since_boot(get_absolute_time()) < time) {
        feed();
        tud_task();
    }
    pio_sm_exec(pio0_used, sm0_used, pio_encode_mov(pio_isr, pio_x));
    pio_sm_exec(pio0_used, sm0_used, pio_encode_push(false, false));
    uint32_t pulse_count = UINT32_MAX - pio_sm_get_blocking(pio0_used, sm0_used) + 1;
    return snprintf(res, len, "pulses: %d\r\n", pulse_count);
}
#else
#if FEAT_LAYOUT == 1 || FEAT_LAYOUT == 2
// Channel 0 must stay GPIO 20 (pio0 SM0). pio1 is shared with the FPGA loader: base 0, <= 2 SMs used.
struct ChanDef { uint pin; uint pio; };
#if FEAT_LAYOUT == 2
// Layout 2 = the GPIOs actually wired to the 10 shared FPGA pins. Measured 2026-11-26 with the
// discovery design: 20-27 22-20 23-19 25-23 26-21 27-18 28-9; pinout diagram: 24-26 29-11 30-25.
// pio0/pio2 keep base 16 (as tested in s2c; covers 16..47), pio1 keeps base 0 for the loader.
#if FEAT_CHANNELS == 10
static const ChanDef CHAN_DEFS[] = {{20,0},{23,0},{25,0},{26,0},{28,2},{24,2},{29,2},{30,2},{22,1},{27,1}};
#else
#error "layout 2 supports FEAT_CHANNELS 10"
#endif
#elif FEAT_CHANNELS == 8
static const ChanDef CHAN_DEFS[] = {{20,0},{23,0},{25,0},{26,0},{28,2},{36,2},{37,2},{38,2}};
#elif FEAT_CHANNELS == 10
static const ChanDef CHAN_DEFS[] = {{20,0},{23,0},{25,0},{26,0},{28,2},{36,2},{37,2},{38,2},{22,1},{27,1}};
#elif FEAT_CHANNELS == 5
static const ChanDef CHAN_DEFS[] = {{20,0},{23,0},{25,0},{26,0},{22,1}};
#else
#error "layout 1 supports FEAT_CHANNELS 5, 8, 10"
#endif
static const uint NUM_CHANNELS = sizeof(CHAN_DEFS) / sizeof(CHAN_DEFS[0]);
static_assert(FEAT_REPORT_CH < NUM_CHANNELS, "FEAT_REPORT_CH out of range");
static uint CHANNEL_PINS[NUM_CHANNELS];
static const uint PIO_GPIO_BASE[3] = {16, FEAT_PIO1_BASE, 16};

struct Channel { PIO pio; uint sm; uint offset; };
static Channel channels[NUM_CHANNELS];
static PIO const PIOS[3] = {pio0, pio1, pio2};
static uint32_t pio_masks[3] = {0, 0, 0};

static void channels_init(void)
{
    uint offsets[3] = {0, 0, 0};
    bool used[3] = {false, false, false};
    uint next_sm[3] = {0, 0, 0};
    for (uint i = 0; i < NUM_CHANNELS; i++)
        used[CHAN_DEFS[i].pio] = true;
    for (uint p = 0; p < 3; p++) {
        if (!used[p]) continue;
        pio_set_gpio_base(PIOS[p], PIO_GPIO_BASE[p]);
        offsets[p] = pio_add_program(PIOS[p], &count_pulses_program);
    }
    for (uint i = 0; i < NUM_CHANNELS; i++) {
        uint pin = CHAN_DEFS[i].pin, p = CHAN_DEFS[i].pio, sm = next_sm[p]++;
        CHANNEL_PINS[i] = pin;
        gpio_init(pin);
        gpio_disable_pulls(pin);
        gpio_set_dir(pin, GPIO_IN);
        channels[i] = {PIOS[p], sm, offsets[p]};
        pio_sm_claim(PIOS[p], sm);
        pio_sm_config c = count_pulses_program_get_default_config(offsets[p]);
        sm_config_set_in_pins(&c, pin);
        pio_sm_init(PIOS[p], sm, offsets[p], &c);   // leaves the SM disabled
        pio_masks[p] |= 1u << sm;
    }
}
#else
#if FEAT_CHANNELS == 10
// RP2350 GPIOs wired to FPGA pins (schematic text; 20<->ICE_27 and 21->ICE_35 clock confirmed on
// hardware). GPIO 21 (FPGA clock) and the FPGA SPI/reset/done pins (4,5,6,7,31,40) are never
// touched. Channel 0 must stay GPIO 20.
static const uint CHANNEL_PINS[] = {20, 22, 23, 25, 26, 27, 28, 36, 37, 38};
#elif FEAT_CHANNELS == 4
static const uint CHANNEL_PINS[] = {20, 23, 25, 26};      // one PIO block, GPIO 22 left alone
#else
static const uint CHANNEL_PINS[] = {20};
#endif
static const uint NUM_CHANNELS = sizeof(CHANNEL_PINS) / sizeof(CHANNEL_PINS[0]);
static const uint GPIO_BASE = 16;          // PIO window 16..47 covers all channel pins

struct Channel { PIO pio; uint sm; uint offset; };
static Channel channels[sizeof(CHANNEL_PINS) / sizeof(CHANNEL_PINS[0])];
static PIO const PIOS[3] = {pio0, pio1, pio2};
static uint32_t pio_masks[3] = {0, 0, 0};

static void channels_init(void)
{
    uint offsets[3] = {0, 0, 0};
    uint npio = (NUM_CHANNELS + 3) / 4;
    for (uint p = 0; p < npio; p++) {
        pio_set_gpio_base(PIOS[p], GPIO_BASE);
        offsets[p] = pio_add_program(PIOS[p], &count_pulses_program);
    }
    for (uint i = 0; i < NUM_CHANNELS; i++) {
        uint pin = CHANNEL_PINS[i];
        gpio_init(pin);
        gpio_disable_pulls(pin);
        gpio_set_dir(pin, GPIO_IN);
        uint p = i / 4, sm = i % 4;
        channels[i] = {PIOS[p], sm, offsets[p]};
        pio_sm_claim(PIOS[p], sm);
        pio_sm_config c = count_pulses_program_get_default_config(offsets[p]);
        sm_config_set_in_pins(&c, pin);
        pio_sm_init(PIOS[p], sm, offsets[p], &c);   // leaves the SM disabled
        pio_masks[p] |= 1u << sm;
    }
}

#endif

static void counters_stop(void)
{
    for (uint p = 0; p < 3; p++)
        if (pio_masks[p])
            pio_set_sm_mask_enabled(PIOS[p], pio_masks[p], false);
}

static void counters_reset(void)
{
    counters_stop();
    for (uint i = 0; i < NUM_CHANNELS; i++) {
        Channel &ch = channels[i];
        pio_sm_clear_fifos(ch.pio, ch.sm);
        pio_sm_restart(ch.pio, ch.sm);
        pio_sm_exec(ch.pio, ch.sm, pio_encode_set(pio_x, 0));
        pio_sm_exec(ch.pio, ch.sm, pio_encode_jmp(ch.offset));
    }
}

static volatile bool window_done = false;
static volatile uint64_t window_stop_us = 0;

static int64_t window_alarm_cb(alarm_id_t id, void *user_data)
{
    counters_stop();
    window_stop_us = time_us_64();
    window_done = true;
    return 0;
}

static uint64_t measure(uint32_t counts[])
{
    counters_reset();
    window_done = false;
    uint32_t irq = save_and_disable_interrupts();
    pio_enable_sm_multi_mask_in_sync(pio1, pio_masks[0], pio_masks[1], pio_masks[2]);
    uint64_t start_us = time_us_64();
    restore_interrupts(irq);
    add_alarm_at(from_us_since_boot(start_us + window_us), window_alarm_cb, NULL, true);
    while (!window_done) {
        feed();
        tud_task();
    }
    for (uint i = 0; i < NUM_CHANNELS; i++) {
        Channel &ch = channels[i];
        pio_sm_exec(ch.pio, ch.sm, pio_encode_mov(pio_isr, pio_x));
        pio_sm_exec(ch.pio, ch.sm, pio_encode_push(false, false));
        counts[i] = UINT32_MAX - pio_sm_get_blocking(ch.pio, ch.sm) + 1;
    }
    return window_stop_us - start_us;
}

static int format_result(char *res, size_t len)
{
    uint32_t counts[sizeof(CHANNEL_PINS) / sizeof(CHANNEL_PINS[0])];
    uint64_t measured_us = measure(counts);
#if FEAT_WINDOW_ONESHOT
    window_us = DEFAULT_WINDOW_US;     // a "W<us>" header applies to the next bitstream only
#endif
    int n = snprintf(res, len, "pulses: %lu window_us: %llu", (unsigned long)counts[FEAT_REPORT_CH],
                     (unsigned long long)measured_us);
#if FEAT_CHANNELS > 1
    n += snprintf(res + n, len - n, " ch:");
    for (uint i = 0; i < NUM_CHANNELS && n < (int)len - 16; i++)
        n += snprintf(res + n, len - n, " %u=%lu", CHANNEL_PINS[i], (unsigned long)counts[i]);
#endif
    n += snprintf(res + n, len - n, "\r\n");
    return n;
}
#endif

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

    channels_init();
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
#if TX_SAFE
                        cdc_line("USB Disconnected :(\r\n");
#else
                        tud_cdc_n_write_str(0, "USB Disconnected :(\r\n");
#endif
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
                    if (try_read_header())
                        break;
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
                    cdc_status("Receiving bitstream\r\n");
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
                    cdc_status(buf);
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
                {
                    FlashTimePacket ft = benchmarkFlashTime(bitstream, bitstreamSizeLengthBytes);
                    feed();
                    char buf[128];
                    snprintf(buf, sizeof(buf),
                             "FPGA Flash times (us): init %lld, start %lld, open %lld, write %lld, close %lld\r\n",
                             ft.initTime, ft.startTime, ft.openTime, ft.writeTime, ft.closeTime);
                    cdc_status(buf);
                    char res[320];
                    format_result(res, sizeof(res));
                    cdc_status(res);
                }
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
