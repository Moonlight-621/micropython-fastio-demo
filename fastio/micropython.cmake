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




# add_library(usermod_fastio INTERFACE)

# target_sources(usermod_fastio INTERFACE
#     ${CMAKE_CURRENT_LIST_DIR}/fastio.c
# )

# target_include_directories(usermod_fastio INTERFACE
#     ${CMAKE_CURRENT_LIST_DIR}
# )

# target_link_libraries(usermod_fastio INTERFACE
#     idf::esp_driver_gpio
#     idf::esp_driver_ledc
#     idf::esp_driver_rmt
#     idf::esp_rom
#     idf::freertos
#     idf::hal
# )

# target_link_libraries(usermod INTERFACE usermod_fastio)


# # set(MICROPYTHON_ROOT "/home/zhangyue/mp/micropython")

# # ==================== FASTIO ====================
# add_library(usermod_fastio INTERFACE)

# target_sources(usermod_fastio INTERFACE
#     ${CMAKE_CURRENT_LIST_DIR}/fastio.c
# )

# target_include_directories(usermod_fastio INTERFACE
#     ${CMAKE_CURRENT_LIST_DIR}
# )

# target_link_libraries(usermod_fastio INTERFACE
#     idf::esp_driver_gpio
#     idf::esp_driver_ledc
#     idf::esp_driver_rmt
#     idf::esp_rom
#     idf::freertos
#     idf::hal
# )

# # ==================== ST7789 ====================
# add_library(usermod_st7789 INTERFACE)

# target_sources(usermod_st7789 INTERFACE
#     ${CMAKE_CURRENT_LIST_DIR}/st7789.c
# )

# target_include_directories(usermod_st7789 INTERFACE
#     ${CMAKE_CURRENT_LIST_DIR}
#     ${MICROPYTHON_ROOT}
# )

# target_compile_definitions(usermod_st7789 INTERFACE
#     MODULE_ST7789_ENABLED=1
# )

# # ==================== LINK ====================
# target_link_libraries(usermod INTERFACE
#     usermod_fastio
#     usermod_st7789
# )
