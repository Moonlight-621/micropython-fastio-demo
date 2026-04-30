"""
demo/ac02_led.py

WS2812 RGB LED 独立驱动模块
硬件：WS2812B / 2812 幻彩LED
"""

from machine import Pin
import neopixel
import time

class WS2812:
    def __init__(self, pin=23, led_count=1):
        """
        初始化 WS2812 模块
        :param pin: LED 数据引脚
        :param led_count: LED 灯珠数量
        """
        self.led_count = led_count
        self.np = neopixel.NeoPixel(Pin(pin, Pin.OUT), led_count)

    def hsv_to_rgb(self, hue, sat, val):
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

    def set_color(self, r, g, b):
        """标准 RGB 颜色设置"""
        for i in range(self.led_count):
            self.np[i] = (r, g, b)  # 改这里：直接按 RGB 顺序发送
        self.np.write()

    def off(self):
        self.set_color(0, 0, 0)

    def fade_in_out(self, duration_ms=2000, steps=100):
        # 渐变亮
        for i in range(steps):
            brightness = i / steps
            self.set_color(int(255 * brightness), 0, 0)
            time.sleep_ms(duration_ms // (2 * steps))
        # 渐变暗
        for i in range(steps):
            brightness = 1 - i / steps
            self.set_color(int(255 * brightness), 0, 0)
            time.sleep_ms(duration_ms // (2 * steps))

    def rainbow(self, delay_ms=20):
        hue = 0
        for _ in range(360):
            r, g, b = self.hsv_to_rgb(hue, 100, 60)
            self.set_color(r, g, b)
            hue += 1
            time.sleep_ms(delay_ms)

def main():
    # ==================== 初始化 ====================
    led = WS2812(pin=23, led_count=1)  # 你的引脚是多少就改多少

    print("=== WS2812 模块化测试启动 ===")

    # --------------- 直接使用标准 RGB ---------------
    led.set_color(0, 255, 0)    # 绿色
    time.sleep_ms(600)

    led.set_color(255, 0, 0)    # 红色
    time.sleep_ms(600)

    led.set_color(0, 0, 255)    # 蓝色
    time.sleep_ms(600)

    led.set_color(255, 255, 255)# 白色
    time.sleep_ms(600)

    # 呼吸灯
    print("呼吸灯演示...")
    led.fade_in_out()

    # 彩虹循环
    print("彩虹演示...")
    led.rainbow()

    # 关闭
    led.off()
    print("=== 演示结束 ===")

if __name__ == "__main__":
    main()
