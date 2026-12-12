cmake_minimum_required(VERSION 3.13)

include(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk/cmake/preinit_pico_ice_sdk.cmake)

set(PICO_SDK_PATH ${CMAKE_CURRENT_SOURCE_DIR}/../pico-sdk/)
include(pico_sdk_import.cmake)

project(clocked_digital_stream C CXX ASM)
pico_sdk_init()

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../pico-ice-sdk build)

# t0 = disarmed (stream never run; interlock tests, rule S8), t1 = armed
function(add_variant NAME)
    set(T clocked_digital_stream_${NAME})
    add_executable(${T} main.cpp usb_descriptors.c)
    target_compile_definitions(${T} PRIVATE ${ARGN})
    target_link_libraries(${T} pico_ice_sdk pico_ice_usb hardware_pio hardware_clocks hardware_adc hardware_watchdog pico_time pico_bootrom)
    target_include_directories(${T} PUBLIC ${CMAKE_CURRENT_LIST_DIR} ${CMAKE_CURRENT_BINARY_DIR})
    pico_generate_pio_header(${T} ${CMAKE_CURRENT_LIST_DIR}/stream.pio)
    pico_add_extra_outputs(${T})
    pico_enable_stdio_usb(${T} 1)
    pico_enable_stdio_uart(${T} 0)
endfunction()

add_variant(t0 STREAM_ARMED=0)
add_variant(t1 STREAM_ARMED=1)                   # <- deployed
add_variant(t0d STREAM_ARMED=0 STREAM_DIAG=1)   # disarmed + diagnostic codes
add_variant(t1d STREAM_ARMED=1 STREAM_DIAG=1)   # armed + diagnostic codes
