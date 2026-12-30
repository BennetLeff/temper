set(POWER_SRCS "energy_supervisor.c" "fullbridge_adapter.c" "power_service.c" "energy_link.c"
    "burst_scheduler.c" "line_zc.c" "input_limits.c" "blower_aux.c" "n21_signal.c" "n21_binding.c" "tank_freq.c" "rms_shadow.c" "wall_current.c"
    "off_check.c" "relay24.c")
set(POWER_REQUIRES driver esp_timer temper_hal)
# The ESP32 binding is opt-in (Kconfig TEMPER_POWER_HW_BINDING, default n): it has not been
# compiled against ESP-IDF yet, so it must not break the default image.
if(CONFIG_TEMPER_POWER_HW_BINDING)
    list(APPEND POWER_SRCS "n21_hw_esp32.c")
    list(APPEND POWER_REQUIRES esp_adc esp_rom freertos)
endif()
if(CONFIG_TEMPER_BENCH_EDGE)
    list(APPEND POWER_SRCS "edge_shot.c") # the image "bench-edge" only
endif()
# PRIV ../..: firmware/config.h (generated from config.yaml), read by n21_hw_esp32.c only.
idf_component_register(SRCS ${POWER_SRCS} INCLUDE_DIRS "include" PRIV_INCLUDE_DIRS "../.."
                       REQUIRES ${POWER_REQUIRES})
# Linked here and not in REQUIRES: the requirements are worked out before Kconfig is read, so an if() there has no effect.
if(CONFIG_TEMPER_POWER_HW_BINDING)
    target_link_libraries(${COMPONENT_LIB} PRIVATE idf::nvs_flash)
endif()
