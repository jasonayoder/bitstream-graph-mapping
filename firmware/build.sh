#!/usr/bin/env bash
# Build firmware in a private image (does not touch the running iCEFARM containers) and copy
# the .uf2/.elf files to firmware/out/.
set -euo pipefail
cd "$(dirname "$0")"
docker build -t bmc-pico-fw-builder .
mkdir -p out
cid=$(docker create bmc-pico-fw-builder)
for f in pulse_count_orig/build/bitstream_over_usb.uf2 pulse_count_orig/build/bitstream_over_usb.elf \
         pulse_count_v2/build/pulse_count_v2_s0.uf2 pulse_count_v2/build/pulse_count_v2_s1.uf2 \
         pulse_count_v2/build/pulse_count_v2_s2.uf2 pulse_count_v2/build/pulse_count_v2_s3.uf2 \
         pulse_count_v2/build/pulse_count_v2_s1w.uf2 pulse_count_v2/build/pulse_count_v2_s2a.uf2 \
         pulse_count_v2/build/pulse_count_v2_s2b.uf2 pulse_count_v2/build/pulse_count_v2_s2c.uf2 \
         pulse_count_v2/build/pulse_count_v2_s2x.uf2 pulse_count_v2/build/pulse_count_v2_s2c.elf \
         $(for k in 1 2 3 4 5 6 7 8 9; do echo pulse_count_v2/build/pulse_count_v2_s2cr$k.uf2 pulse_count_v2/build/pulse_count_v2_s2dr$k.uf2; done) pulse_count_v2/build/pulse_count_v2_s2d.uf2 pulse_count_v2/build/pulse_count_v2_s3d.uf2 pulse_count_v2/build/pulse_count_v2_s3d.elf \
         pulse_count_v2/build/pulse_count_v2_s3e.uf2 pulse_count_v2/build/pulse_count_v2_s3e.elf \
         pulse_count_v2/build/pulse_count_v2_s0.elf pulse_count_v2/build/pulse_count_v2_s3.elf; do
  docker cp "$cid:/usr/local/firmware/$f" out/ || true
done
docker rm "$cid" >/dev/null
ls -l out
