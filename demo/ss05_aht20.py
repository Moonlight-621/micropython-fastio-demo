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
    # 传感器 I2C 地址
    AHT20_ADDR = 0x38

    def __init__(self, i2c):
        """
        初始化 AHT20 传感器
        :param i2c: 已经初始化好的 I2C 对象
        """
        self.i2c = i2c
        self._init_sensor()

    def _init_sensor(self):
        """内部初始化函数"""
        time.sleep_ms(40)
        # 发送 AHT20 初始化命令
        self.i2c.writeto(self.AHT20_ADDR, b'\xBE\x08\x00')
        time.sleep_ms(10)

    def read(self):
        """
        读取温度 + 湿度
        :return: (温度: float, 湿度: float)
        """
        # 触发测量
        self.i2c.writeto(self.AHT20_ADDR, b'\xAC\x33\x00')
        time.sleep_ms(80)

        # 读取 6 字节原始数据
        data = self.i2c.readfrom(self.AHT20_ADDR, 6)

        # 计算湿度
        humidity = ((data[1] << 16) | (data[2] << 8) | data[3]) / 1048576 * 100

        # 计算温度
        temp = ((data[3] & 0x0F) << 16) | (data[4] << 8) | data[5]
        temp = temp / 1048576 * 200 - 50

        # 返回保留 2 位小数的值
        return round(temp, 2), round(humidity, 2)


# ==================== 主程序 ====================
def main():
    print("=== AHT20 温湿度传感器 模块化测试 ===")

    I2C_SDA = 10
    I2C_SCL = 9
    i2c = I2C(1, sda=Pin(I2C_SDA), scl=Pin(I2C_SCL), freq=100000)
    # ==================== 传感器初始化 ====================
    aht20 = AHT20(i2c)

    while True:
        # 直接读取
        temp, humi = aht20.read()

        print(f"温度: {temp} °C")
        print(f"湿度: {humi} %RH")
        print("-" * 30)

        time.sleep_ms(1000)

if __name__ == "__main__":
    main()