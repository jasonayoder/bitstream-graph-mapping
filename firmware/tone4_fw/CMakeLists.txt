cmake_minimum_required(VERSION 3.13)

include(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk/cmake/preinit_pico_ice_sdk.cmake)

set(PICO_SDK_PATH ${CMAKE_CURRENT_SOURCE_DIR}/../pico-sdk/)
include(pico_sdk_import.cmake)

project(tone4_fw C CXX ASM)
pico_sdk_init()

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk build)

# t0 = disarmed (GPIO 24 never driven; interlock tests, rule S8), t1 = armed
function(add_variant NAME)
    set(T tone4_${NAME})
    add_executable(${T} main.cpp usb_descriptors.c)
    target_compile_definitions(${T} PRIVATE ${ARGN})
    target_link_libraries(${T} pico_ice_sdk pico_ice_usb hardware_pio hardware_pwm hardware_clocks hardware_adc hardware_dma hardware_watchdog pico_time pico_bootrom)
    target_include_directories(${T} PUBLIC ${CMAKE_CURRENT_LIST_DIR} ${CMAKE_CURRENT_BINARY_DIR})
    pico_generate_pio_header(${T} ${CMAKE_CURRENT_LIST_DIR}/tone.pio)
    pico_add_extra_outputs(${T})
    pico_enable_stdio_usb(${T} 1)
    pico_enable_stdio_uart(${T} 0)
endfunction()

# tone4 = tone3 + the TX_SAFE USB output fix (journal 28); deployed: tone4_t1d (armed + diagnostic codes, like tone3_t1d)
add_variant(t0 TONE_ARMED=0 TX_SAFE=1)                  # disarmed (GPIO 24 never driven; interlock tests, rule S8)
add_variant(t1 TONE_ARMED=1 TX_SAFE=1)                  # armed
add_variant(t0d TONE_ARMED=0 TONE_DIAG=1 TX_SAFE=1)     # disarmed + diagnostic codes
add_variant(t1d TONE_ARMED=1 TONE_DIAG=1 TX_SAFE=1)     # armed + diagnostic codes  <- deployed as tone4.uf2
# hang-study variants (journal 28), kept for the record
add_variant(x3_t1d TONE_ARMED=1 TONE_DIAG=1 TX_SAFE=0)                      # = tone3_t1d behaviour (the bug)
add_variant(b_t1d TONE_ARMED=1 TONE_DIAG=1 TX_SAFE=0 READY_BLOCKING=1)      # blocking ready line (H7): still hangs
add_variant(r_t1d TONE_ARMED=1 TONE_DIAG=1 TX_SAFE=0 FPGA_OFF_AFTER_EVAL=1) # FPGA in reset before reporting (H4): still hangs
