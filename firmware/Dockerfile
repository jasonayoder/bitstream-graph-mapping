# Reproduces iCEFARM's "firmware-builder" stage (iCEFARM/docker/Dockerfile) so firmware built here
# uses the same compiler and SDK as the firmware deployed on the iCEFARM worker.
# Builds (as part of the image, to check reproducibility): upstream-pulse-count and edge-counter-10ch (kept under
# their original names inside the image). Our firmwares are built from it by firmware/<family>/build.sh.
FROM ubuntu:noble-20251013
RUN apt-get update && apt-get install -y make cmake gcc-arm-none-eabi git python3 build-essential \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /usr/local/firmware
RUN git clone https://github.com/tinyvision-ai-inc/pico-ice-sdk.git
WORKDIR /usr/local/firmware/pico-ice-sdk
RUN git checkout e5f71da8db916e88b8dc6835d7e2853b0abb35ca
RUN git submodule update --init lib/tinyuf2
RUN git submodule update --init lib/pico-sdk
WORKDIR /usr/local/firmware/pico-ice-sdk/lib/pico-sdk
RUN git submodule update --init lib/tinyusb
WORKDIR /usr/local/firmware
RUN ln -s /usr/local/firmware/pico-ice-sdk/lib/pico-sdk pico-sdk
COPY upstream-pulse-count /usr/local/firmware/pulse_count_orig
COPY edge-counter-10ch /usr/local/firmware/pulse_count_v2
WORKDIR /usr/local/firmware/pulse_count_orig/build
RUN cmake -DPICO_BOARD=pico2_ice .. && make -j8
WORKDIR /usr/local/firmware/pulse_count_v2/build
RUN cmake -DPICO_BOARD=pico2_ice .. && make -j8
