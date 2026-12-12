#!/usr/bin/env bash
# Build the firmware builder image bmc-pico-fw-builder from firmware/Dockerfile (Ubuntu + gcc-arm-none-eabi +
# pico-ice-sdk at the commit iCEFARM uses), i.e. the same compiler and SDK as iCEFARM's own firmware. It also builds
# upstream-pulse-count and edge-counter-10ch inside the image and copies them to firmware/out/builder/ — the first is
# the reproducibility check against iCEFARM's deployed binary. Our firmwares are then built with
# firmware/<family>/build.sh, which use this image without changing it. Does not touch the running iCEFARM containers.
set -euo pipefail
cd "$(dirname "$0")"
docker build -t bmc-pico-fw-builder .
mkdir -p out/builder
cid=$(docker create bmc-pico-fw-builder)
for f in pulse_count_orig/build/bitstream_over_usb.uf2 pulse_count_orig/build/bitstream_over_usb.elf \
         pulse_count_v2/build/edge_counter_10ch.uf2 pulse_count_v2/build/edge_counter_10ch.elf; do
  docker cp "$cid:/usr/local/firmware/$f" out/builder/ || true
done
docker rm "$cid" >/dev/null
ls -l out/builder
