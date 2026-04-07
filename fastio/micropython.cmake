add_library(usermod_fastio INTERFACE)

target_sources(usermod_fastio INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}/fastio.c
)

target_include_directories(usermod_fastio INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
)

target_link_libraries(usermod_fastio INTERFACE
    idf::esp_driver_gpio
    idf::esp_driver_ledc
    idf::esp_driver_rmt
    idf::esp_rom
    idf::freertos
    idf::hal
)

target_link_libraries(usermod INTERFACE usermod_fastio)
