'''
demo/ss05_aht20.py

设备地址 0x38 
AHT20 / AHT21 温湿度传感器 I2C 驱动

硬件连接:
  - SDA引脚: GPIO10
  - SCL引脚: GPIO9
'''
from machine import Pin, I2C
import time

class AHT20:
    AHT20_ADDR = 0x38

    def __init__(self, i2c):
        self.i2c = i2c
        self._init_sensor()

    def _init_sensor(self):
        time.sleep_ms(40)
        self.i2c.writeto(self.AHT20_ADDR, b'\xBE\x08\x00')
        time.sleep_ms(10)

    def read(self):
        # 触发测量
        self.i2c.writeto(self.AHT20_ADDR, b'\xAC\x33\x00')
        time.sleep_ms(80)

        # 读取 6 字节
        data = self.i2c.readfrom(self.AHT20_ADDR, 6)

        # ======================
        # 正确解析（官方标准）
        # ======================
        # 湿度 20位
        humidity = (data[1] << 12) | (data[2] << 4) | (data[3] >> 4)
        humidity = humidity / 1048576 * 100

        # 温度 20位
        temp = ((data[3] & 0x0F) << 16) | (data[4] << 8) | data[5]
        temp = temp / 1048576 * 200 - 50

        return round(temp, 2), round(humidity, 2)


# ==================== 测试 ====================
def main():
    # i2c = I2C(1, sda=Pin(10), scl=Pin(9), freq=100000)
    i2c = I2C(1,sda=Pin(21), scl=Pin(20), freq=100000)

    aht20 = AHT20(i2c)

    while True:
        temp, humi = aht20.read()
        print(f"[AHT20] 温度:{temp}°C  湿度:{humi}%RH")
        time.sleep_ms(1000)

if __name__ == "__main__":
    main()
