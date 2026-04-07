#include "fastio.h"

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include "py/obj.h"
#include "py/mperrno.h"
#include "py/runtime.h"

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "driver/rmt_common.h"
#include "driver/rmt_encoder.h"
#include "driver/rmt_rx.h"
#include "driver/rmt_tx.h"
#include "esp_idf_version.h"
#include "esp_attr.h"
#include "esp_check.h"
#include "esp_err.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal/gpio_ll.h"
#include "soc/soc.h"
#include "soc/gpio_periph.h"

// 超声波测距上下文，保存已创建好的 RMT 通道和最近一次接收结果。
typedef struct {
    bool configured;
    gpio_num_t trigger_pin;
    gpio_num_t echo_pin;
    rmt_channel_handle_t tx_chan;
    rmt_channel_handle_t rx_chan;
    rmt_encoder_handle_t copy_encoder;
    rmt_symbol_word_t trigger_symbol;
    rmt_symbol_word_t rx_symbols[FASTIO_RMT_MEM_SYMBOLS];
    TaskHandle_t waiter;
    size_t rx_num_symbols;
} fastio_ultrasonic_ctx_t;

// PWM 上下文，避免每次启动 PWM 都重新选择通道号。
typedef struct {
    bool configured;
    gpio_num_t pin;
    ledc_timer_t timer;
    ledc_channel_t channel;
    ledc_mode_t speed_mode;
    ledc_timer_bit_t duty_resolution;
    uint32_t freq_hz;
} fastio_pwm_ctx_t;

static fastio_ultrasonic_ctx_t fastio_ultra = {
    .trigger_pin = GPIO_NUM_NC,
    .echo_pin = GPIO_NUM_NC,
};

static fastio_pwm_ctx_t fastio_pwm = {
    .pin = GPIO_NUM_NC,
    .timer = LEDC_TIMER_0,
    .channel = LEDC_CHANNEL_0,
    .speed_mode = LEDC_LOW_SPEED_MODE,
    .duty_resolution = LEDC_TIMER_10_BIT,
};

// 统一把 ESP-IDF 错误转换成 MicroPython 的 OSError，便于 Python 层调试。
static void fastio_raise_esp_err(esp_err_t err, const char *what) {
    mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("%s: %s"), what, esp_err_to_name(err));
}

static inline gpio_num_t fastio_get_gpio_out(mp_obj_t pin_obj) {
    mp_int_t pin = mp_obj_get_int(pin_obj);
    if (!GPIO_IS_VALID_OUTPUT_GPIO(pin)) {
        mp_raise_ValueError(MP_ERROR_TEXT("pin is not a valid output GPIO"));
    }
    return (gpio_num_t)pin;
}

static inline gpio_num_t fastio_get_gpio_in(mp_obj_t pin_obj) {
    mp_int_t pin = mp_obj_get_int(pin_obj);
    if (!GPIO_IS_VALID_GPIO(pin)) {
        mp_raise_ValueError(MP_ERROR_TEXT("pin is not a valid GPIO"));
    }
    return (gpio_num_t)pin;
}

static void fastio_config_output_gpio(gpio_num_t pin) {
    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << pin,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    esp_err_t err = gpio_config(&cfg);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "gpio_config");
    }
}

static void fastio_config_input_gpio(gpio_num_t pin) {
    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << pin,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    esp_err_t err = gpio_config(&cfg);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "gpio_config");
    }
}

static bool IRAM_ATTR fastio_rmt_rx_done_cb(rmt_channel_handle_t rx_chan, const rmt_rx_done_event_data_t *edata, void *user_ctx) {
    (void)rx_chan;
    fastio_ultrasonic_ctx_t *ctx = (fastio_ultrasonic_ctx_t *)user_ctx;
    BaseType_t high_task_wakeup = pdFALSE;
    ctx->rx_num_symbols = edata->num_symbols;
    vTaskNotifyGiveFromISR(ctx->waiter, &high_task_wakeup);
    return high_task_wakeup == pdTRUE;
}

// 释放超声波相关外设资源，方便切换引脚时重新初始化。
static void fastio_ultrasonic_deinit(fastio_ultrasonic_ctx_t *ctx) {
    if (ctx->rx_chan) {
        rmt_disable(ctx->rx_chan);
        rmt_del_channel(ctx->rx_chan);
        ctx->rx_chan = NULL;
    }
    if (ctx->tx_chan) {
        rmt_disable(ctx->tx_chan);
        rmt_del_channel(ctx->tx_chan);
        ctx->tx_chan = NULL;
    }
    if (ctx->copy_encoder) {
        rmt_del_encoder(ctx->copy_encoder);
        ctx->copy_encoder = NULL;
    }
    ctx->configured = false;
    ctx->trigger_pin = GPIO_NUM_NC;
    ctx->echo_pin = GPIO_NUM_NC;
    ctx->rx_num_symbols = 0;
    ctx->waiter = NULL;
}

// 为超声波模块准备一发一收两路 RMT 通道。
static void fastio_ultrasonic_init(fastio_ultrasonic_ctx_t *ctx, gpio_num_t trigger_pin, gpio_num_t echo_pin) {
    if (ctx->configured && ctx->trigger_pin == trigger_pin && ctx->echo_pin == echo_pin) {
        return;
    }

    fastio_ultrasonic_deinit(ctx);

    fastio_config_output_gpio(trigger_pin);
    fastio_config_input_gpio(echo_pin);

    rmt_tx_channel_config_t tx_cfg = {
        .gpio_num = trigger_pin,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = FASTIO_RMT_RESOLUTION_HZ,
        .mem_block_symbols = FASTIO_RMT_MEM_SYMBOLS,
        .trans_queue_depth = 1,
        .intr_priority = 0,
        .flags.invert_out = 0,
        .flags.with_dma = 0,
        .flags.allow_pd = 0,
        .flags.init_level = 0,
    };
    esp_err_t err = rmt_new_tx_channel(&tx_cfg, &ctx->tx_chan);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "rmt_new_tx_channel");
    }

    rmt_copy_encoder_config_t copy_cfg = {};
    err = rmt_new_copy_encoder(&copy_cfg, &ctx->copy_encoder);
    if (err != ESP_OK) {
        fastio_ultrasonic_deinit(ctx);
        fastio_raise_esp_err(err, "rmt_new_copy_encoder");
    }

    rmt_rx_channel_config_t rx_cfg = {
        .gpio_num = echo_pin,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = FASTIO_RMT_RESOLUTION_HZ,
        .mem_block_symbols = FASTIO_RMT_MEM_SYMBOLS,
        .intr_priority = 0,
        .flags.invert_in = 0,
        .flags.with_dma = 0,
        .flags.allow_pd = 0,
    };
    err = rmt_new_rx_channel(&rx_cfg, &ctx->rx_chan);
    if (err != ESP_OK) {
        fastio_ultrasonic_deinit(ctx);
        fastio_raise_esp_err(err, "rmt_new_rx_channel");
    }

    rmt_rx_event_callbacks_t callbacks = {
        .on_recv_done = fastio_rmt_rx_done_cb,
    };
    err = rmt_rx_register_event_callbacks(ctx->rx_chan, &callbacks, ctx);
    if (err != ESP_OK) {
        fastio_ultrasonic_deinit(ctx);
        fastio_raise_esp_err(err, "rmt_rx_register_event_callbacks");
    }

    err = rmt_enable(ctx->tx_chan);
    if (err != ESP_OK) {
        fastio_ultrasonic_deinit(ctx);
        fastio_raise_esp_err(err, "rmt_enable(tx)");
    }

    err = rmt_enable(ctx->rx_chan);
    if (err != ESP_OK) {
        fastio_ultrasonic_deinit(ctx);
        fastio_raise_esp_err(err, "rmt_enable(rx)");
    }

    ctx->trigger_symbol.level0 = 1;
    ctx->trigger_symbol.duration0 = 10;
    ctx->trigger_symbol.level1 = 0;
    ctx->trigger_symbol.duration1 = 2;
    ctx->trigger_pin = trigger_pin;
    ctx->echo_pin = echo_pin;
    ctx->configured = true;
}

// 从 RMT 捕获结果中找出最长的高电平脉宽，作为回波宽度。
static uint32_t fastio_extract_echo_us(const rmt_symbol_word_t *symbols, size_t count) {
    uint32_t pulse_us = 0;

    for (size_t i = 0; i < count; ++i) {
        if (symbols[i].level0 == 1 && symbols[i].duration0 > pulse_us) {
            pulse_us = symbols[i].duration0;
        }
        if (symbols[i].level1 == 1 && symbols[i].duration1 > pulse_us) {
            pulse_us = symbols[i].duration1;
        }
    }

    return pulse_us;
}

// 直接在 C 层做引脚翻转，尽量减少 Python 循环带来的额外开销。
static mp_obj_t fastio_toggle(mp_obj_t pin_obj, mp_obj_t times_obj) {
    gpio_num_t pin = fastio_get_gpio_out(pin_obj);
    mp_int_t times = mp_obj_get_int(times_obj);
    if (times < 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("times must be >= 0"));
    }

    fastio_config_output_gpio(pin);
    gpio_ll_set_level(&GPIO, pin, 0);

    for (mp_int_t i = 0; i < times; ++i) {
        gpio_ll_set_level(&GPIO, pin, 1);
        gpio_ll_set_level(&GPIO, pin, 0);
    }

    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(fastio_toggle_obj, fastio_toggle);

// 使用 ROM 延时函数提供较稳定的微秒级延时。
static mp_obj_t fastio_delay_us(mp_obj_t us_obj) {
    mp_int_t us = mp_obj_get_int(us_obj);
    if (us < 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("us must be >= 0"));
    }

    esp_rom_delay_us((uint32_t)us);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(fastio_delay_us_obj, fastio_delay_us);

// 发送超声波触发脉冲并测量回波，最终返回毫米值。
static mp_obj_t fastio_ultrasonic(mp_obj_t trigger_pin_obj, mp_obj_t echo_pin_obj) {
    gpio_num_t trigger_pin = fastio_get_gpio_out(trigger_pin_obj);
    gpio_num_t echo_pin = fastio_get_gpio_in(echo_pin_obj);
    if (trigger_pin == echo_pin) {
        mp_raise_ValueError(MP_ERROR_TEXT("trigger and echo pins must differ"));
    }

    fastio_ultrasonic_init(&fastio_ultra, trigger_pin, echo_pin);

    fastio_ultra.waiter = xTaskGetCurrentTaskHandle();
    fastio_ultra.rx_num_symbols = 0;
    memset(fastio_ultra.rx_symbols, 0, sizeof(fastio_ultra.rx_symbols));
    xTaskNotifyStateClear(NULL);

    rmt_receive_config_t recv_cfg = {
        .signal_range_min_ns = 1000,
        .signal_range_max_ns = FASTIO_ULTRASONIC_TIMEOUT_US * 1000,
        .flags.en_partial_rx = 0,
    };

    esp_err_t err = rmt_receive(fastio_ultra.rx_chan, fastio_ultra.rx_symbols, sizeof(fastio_ultra.rx_symbols), &recv_cfg);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "rmt_receive");
    }

    rmt_transmit_config_t tx_cfg = {
        .loop_count = 0,
        .flags.eot_level = 0,
        .flags.queue_nonblocking = 0,
    };

    err = rmt_transmit(fastio_ultra.tx_chan, fastio_ultra.copy_encoder, &fastio_ultra.trigger_symbol, sizeof(fastio_ultra.trigger_symbol), &tx_cfg);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "rmt_transmit");
    }

    err = rmt_tx_wait_all_done(fastio_ultra.tx_chan, 20);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "rmt_tx_wait_all_done");
    }

    if (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(FASTIO_ULTRASONIC_WAIT_MS)) == 0) {
        rmt_disable(fastio_ultra.rx_chan);
        rmt_enable(fastio_ultra.rx_chan);
        mp_raise_OSError(MP_ETIMEDOUT);
    }

    uint32_t echo_us = fastio_extract_echo_us(fastio_ultra.rx_symbols, fastio_ultra.rx_num_symbols);
    if (echo_us == 0) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("no echo pulse captured"));
    }

    uint32_t distance_mm = (echo_us * 343 + 1000) / 2000;
    return mp_obj_new_int_from_uint(distance_mm);
}
static MP_DEFINE_CONST_FUN_OBJ_2(fastio_ultrasonic_obj, fastio_ultrasonic);

// 启动 LEDC PWM，向 Python 层暴露一个简单的频率和占空比接口。
static mp_obj_t fastio_pwm_start(mp_obj_t pin_obj, mp_obj_t freq_obj, mp_obj_t duty_obj) {
    gpio_num_t pin = fastio_get_gpio_out(pin_obj);
    mp_int_t freq = mp_obj_get_int(freq_obj);
    mp_int_t duty = mp_obj_get_int(duty_obj);
    if (freq <= 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("freq must be > 0"));
    }
    if (duty < 0 || duty > FASTIO_PWM_DUTY_MAX) {
        mp_raise_ValueError(MP_ERROR_TEXT("duty must be 0..1023"));
    }

    uint32_t resolution = ledc_find_suitable_duty_resolution(APB_CLK_FREQ, (uint32_t)freq);
    if (resolution == 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("unsupported PWM frequency"));
    }

    ledc_timer_config_t timer_cfg = {
        .speed_mode = fastio_pwm.speed_mode,
        .duty_resolution = (ledc_timer_bit_t)resolution,
        .timer_num = fastio_pwm.timer,
        .freq_hz = (uint32_t)freq,
        .clk_cfg = LEDC_AUTO_CLK,
        .deconfigure = false,
    };
    esp_err_t err = ledc_timer_config(&timer_cfg);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "ledc_timer_config");
    }

    uint32_t duty_max = (1U << resolution) - 1U;
    uint32_t hw_duty = ((uint32_t)duty * duty_max) / FASTIO_PWM_DUTY_MAX;

    ledc_channel_config_t channel_cfg = {
        .gpio_num = pin,
        .speed_mode = fastio_pwm.speed_mode,
        .channel = fastio_pwm.channel,
        .intr_type = LEDC_INTR_DISABLE,
        .timer_sel = fastio_pwm.timer,
        .duty = hw_duty,
        .hpoint = 0,
        .sleep_mode = LEDC_SLEEP_MODE_NO_ALIVE_NO_PD,
        .flags.output_invert = 0,
    };
    err = ledc_channel_config(&channel_cfg);
    if (err != ESP_OK) {
        fastio_raise_esp_err(err, "ledc_channel_config");
    }

    fastio_pwm.configured = true;
    fastio_pwm.pin = pin;
    fastio_pwm.duty_resolution = (ledc_timer_bit_t)resolution;
    fastio_pwm.freq_hz = (uint32_t)freq;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(fastio_pwm_start_obj, fastio_pwm_start);

// 把可调用函数注册为 MicroPython 模块成员。
static const mp_rom_map_elem_t fastio_module_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_fastio) },
    { MP_ROM_QSTR(MP_QSTR_toggle), MP_ROM_PTR(&fastio_toggle_obj) },
    { MP_ROM_QSTR(MP_QSTR_delay_us), MP_ROM_PTR(&fastio_delay_us_obj) },
    { MP_ROM_QSTR(MP_QSTR_ultrasonic), MP_ROM_PTR(&fastio_ultrasonic_obj) },
    { MP_ROM_QSTR(MP_QSTR_pwm_start), MP_ROM_PTR(&fastio_pwm_start_obj) },
};
static MP_DEFINE_CONST_DICT(fastio_module_globals, fastio_module_globals_table);

const mp_obj_module_t fastio_user_cmodule = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&fastio_module_globals,
};

MP_REGISTER_MODULE(MP_QSTR_fastio, fastio_user_cmodule);
