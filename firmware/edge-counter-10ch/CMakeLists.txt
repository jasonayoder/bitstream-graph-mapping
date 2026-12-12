cmake_minimum_required(VERSION 3.13)

include(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk/cmake/preinit_pico_ice_sdk.cmake)

set(PICO_SDK_PATH ${CMAKE_CURRENT_SOURCE_DIR}/../pico-sdk/)
include(pico_sdk_import.cmake)

project(edge_counter_10ch C CXX ASM)
pico_sdk_init()

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk build)

function(add_variant NAME)
    set(T edge_counter_10ch${NAME})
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

# Only the latest variant is built (2026-12-12, WORKLOG item 2). The development variants s0 ... s3e (stages and
# isolation tests, see main.cpp and CHANGELOG.md) are still selectable through the same switches if ever needed.
# Deployed (worker state edge-counter-10ch, formerly pulsecount_v2): edge_counter_10ch = former variant s3f.
add_variant("" STAGE=3 FEAT_LAYOUT=2 FEAT_CHANNELS=10 FEAT_WINDOW_ONESHOT=1 TX_SAFE=1)
