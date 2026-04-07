import time

import fastio
from machine import Pin
try:
    from machine import UART
except ImportError:  # 某些固件可能精简掉 UART
    UART = None


# 教学示例接线：
# GPIO2  -> 翻转输出测试
# GPIO4  -> PWM 输出
# GPIO5  -> 超声波 TRIG
# GPIO18 -> 超声波 ECHO（注意先降压到 3.3V）

print("快速翻转 GPIO2 共 1000 次")
fastio.toggle(2, 1000)

print("执行 50 微秒延时")
fastio.delay_us(50)

print("在 GPIO4 启动 PWM：40kHz，占空比约 50%")
fastio.pwm_start(4, 40000, 512)

print("常规 GPIO 操作：GPIO2 置 1/0 5 次")
gpio2 = Pin(2, Pin.OUT, value=0)
for _ in range(5):
    gpio2.on()
    time.sleep_ms(100)
    gpio2.off()
    time.sleep_ms(100)

if UART is not None:
    print("UART 终端通道自检（GPIO17/16）")
    try:
        uart = UART(1, baudrate=115200, tx=17, rx=16)
        uart.write(b"uart ready\r\n")
    except Exception as exc:
        print("UART 初始化失败：", exc)

while True:
    try:
        distance_mm = fastio.ultrasonic(5, 18)
        print("测得距离(毫米) =", distance_mm)
    except OSError as exc:
        print("超声波读取失败，请检查接线：", exc)
    time.sleep(0.2)
