#ifndef MICROPY_INCLUDED_FASTIO_FASTIO_H
#define MICROPY_INCLUDED_FASTIO_FASTIO_H

#include <stdint.h>

// 对外暴露的 PWM 占空比统一按 10 bit 量程处理，便于教学演示。
#define FASTIO_PWM_DUTY_MAX          (1023)
// RMT 统一按 1 MHz 计数，方便把计数值直接理解为微秒。
#define FASTIO_RMT_RESOLUTION_HZ     (1000000)
#define FASTIO_RMT_MEM_SYMBOLS       (64)
#define FASTIO_ULTRASONIC_TIMEOUT_US (30000)
#define FASTIO_ULTRASONIC_WAIT_MS    (60)

#endif // MICROPY_INCLUDED_FASTIO_FASTIO_H，头文件保护结束
