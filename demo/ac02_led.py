
"""
WS2812B RGB LED 测试 (XL-3528RGBW-2812B)
ESP32 MicroPython 版本

硬件连接:
  - LED 数据引脚: GPIO20
  - 数量: 1 颗 (可级联)
  - 数据顺序: GRB (WS2812B 标准)

"""

from machine import Pin
import neopixel
import time

# LED 配置
LED_PIN = 20
LED_COUNT = 1

# 初始化 NeoPixel 对象 (默认顺序 GRB)
np = neopixel.NeoPixel(Pin(LED_PIN), LED_COUNT)

def hsv_to_rgb(hue, sat, val):
    """
    HSV 转 RGB (hue: 0-359, sat: 0-100, val: 0-100)
    返回 (r, g, b) 0-255
    """
    h = hue % 360
    s = sat / 100.0
    v = val / 100.0
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c
    if h < 60:
        r, g, b = c, x, 0
    elif h < 120:
        r, g, b = x, c, 0
    elif h < 180:
        r, g, b = 0, c, x
    elif h < 240:
        r, g, b = 0, x, c
    elif h < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x
    return (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))

def set_color(r, g, b):
    """设置所有 LED 为指定颜色 (GRB 顺序)"""
    for i in range(LED_COUNT):
        np[i] = (g, r, b)   # NeoPixel 默认顺序 GRB，但构造函数可指定顺序，此处显式 GRB
    np.write()

def fade_in_out(duration_ms=2000, steps=100):
    """红色呼吸灯效果 (渐变再渐暗)"""
    for i in range(steps):
        brightness = i / steps
        r = int(255 * brightness)
        set_color(r, 0, 0)
        time.sleep_ms(duration_ms // (2 * steps))
    for i in range(steps):
        brightness = 1 - i / steps
        r = int(255 * brightness)
        set_color(r, 0, 0)
        time.sleep_ms(duration_ms // (2 * steps))

def rainbow_cycle(delay_ms=20):
    """无限彩虹循环"""
    hue = 0
    while True:
        r, g, b = hsv_to_rgb(hue, 100, 50)   # 50% 亮度
        set_color(r, g, b)
        hue = (hue + 1) % 360
        time.sleep_ms(delay_ms)

def main():
    print("\n========================================")
    print("   WS2812B RGB LED 测试")
    print("   XL-3528RGBW-2812B")
    print("========================================\n")
    print(f" LED_control: GPIO{LED_PIN}")
    print(f" LED数量: {LED_COUNT}\n")

    # 测试 1: 基础颜色循环
    print(">>> 测试 1: 基础颜色 (红→绿→蓝→白→关)")
    colors = [(255,0,0,"红"), (0,255,0,"绿"), (0,0,255,"蓝"), (255,255,255,"白"), (0,0,0,"关")]
    for r,g,b,name in colors:
        print(f"  {name} (R={r},G={g},B={b})")
        set_color(r,g,b)
        time.sleep_ms(1000)

    # 测试 2: 呼吸灯
    print("\n>>> 测试 2: 呼吸灯 (红色渐变)")
    fade_in_out(duration_ms=2000, steps=100)

    # 测试 3: 彩虹循环
    print("\n>>> 测试 3: HSV 彩虹循环 (无限循环)")
    print("   按 Ctrl+C 退出\n")
    try:
        rainbow_cycle(delay_ms=20)
    except KeyboardInterrupt:
        print("\n用户中断，关闭 LED")
        set_color(0,0,0)
        np.deinit()   # 释放资源
