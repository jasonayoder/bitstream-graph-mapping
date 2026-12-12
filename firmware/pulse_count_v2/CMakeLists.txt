cmake_minimum_required(VERSION 3.13)

include(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk/cmake/preinit_pico_ice_sdk.cmake)

set(PICO_SDK_PATH ${CMAKE_CURRENT_SOURCE_DIR}/../pico-sdk/)
include(pico_sdk_import.cmake)

project(pulse_count_v2 C CXX ASM)
pico_sdk_init()

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk build)

# one firmware per stage (see main.cpp): pulse_count_v2_s0 .. pulse_count_v2_s3
# one firmware per variant: stages s0..s3 plus isolation variants (see main.cpp)
function(add_variant NAME)
    set(T pulse_count_v2_${NAME})
    add_executable(${T} main.cpp usb_descriptors.c)
    target_compile_definitions(${T} PRIVATE ${ARGN})
    target_link_libraries(${T} pico_ice_sdk pico_ice_usb hardware_pio hardware_watchdog pico_time pico_bootrom)
    target_include_directories(${T} PUBLIC ${CMAKE_CURRENT_LIST_DIR} ${CMAKE_CURRENT_BINARY_DIR})
    pico_generate_pio_header(${T} ${CMAKE_CURRENT_LIST_DIR}/pulse_count.pio)
    pico_generate_pio_header(${T} ${CMAKE_CURRENT_LIST_DIR}/pulse_count_gpio20.pio)
    pico_add_extra_outputs(${T})
    pico_enable_stdio_usb(${T} 1)
    pico_enable_stdio_uart(${T} 0)
endfunction()

add_variant(s0 STAGE=0)
add_variant(s1 STAGE=1)
add_variant(s2 STAGE=2)
add_variant(s3 STAGE=3)
add_variant(s1w STAGE=1 FEAT_HEADER_W=1)
add_variant(s2a STAGE=1 FEAT_CHANNELS=4)
# loader-safe layout (pico-ice-sdk loads the FPGA via PIO on pio1/pio0 at GPIO base 0)
add_variant(s2b STAGE=1 FEAT_LAYOUT=1 FEAT_CHANNELS=8)                    # pio0+pio2, pio1 untouched
add_variant(s2c STAGE=1 FEAT_LAYOUT=1 FEAT_CHANNELS=10)                   # + GPIO 22/27 on pio1 (base 0)
add_variant(s2x STAGE=1 FEAT_LAYOUT=1 FEAT_CHANNELS=5 FEAT_PIO1_BASE=16)  # negative control
# s2c, but report channel k as "pulses" (k = index into the s2c channel table)
foreach(K RANGE 1 9)
    add_variant(s2cr${K} STAGE=1 FEAT_LAYOUT=1 FEAT_CHANNELS=10 FEAT_REPORT_CH=${K})
endforeach()
# layout 2 = measured pin map (GPIO 20, 22-30); s2d reports channel 0, s2dr<k> channel k
add_variant(s2d STAGE=1 FEAT_LAYOUT=2 FEAT_CHANNELS=10)
foreach(K RANGE 1 9)
    add_variant(s2dr${K} STAGE=1 FEAT_LAYOUT=2 FEAT_CHANNELS=10 FEAT_REPORT_CH=${K})
endforeach()
# full v2 candidate: window header + layout 2 (= s3 with the loader-safe, measured pin map)
add_variant(s3d STAGE=3 FEAT_LAYOUT=2 FEAT_CHANNELS=10)
# s3d + one-shot window header (header-less bitstreams always get the 1 s default)
add_variant(s3e STAGE=3 FEAT_LAYOUT=2 FEAT_CHANNELS=10 FEAT_WINDOW_ONESHOT=1)
# s3e + the TX_SAFE USB output fix (journal 28): every line its own burst, no burst ends on a full 64-byte packet
add_variant(s3f STAGE=3 FEAT_LAYOUT=2 FEAT_CHANNELS=10 FEAT_WINDOW_ONESHOT=1 TX_SAFE=1)
