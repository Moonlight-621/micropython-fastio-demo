'''
设备地址 0x38 (56)
AHT20 / AHT21 温湿度传感器 I2C 驱动

硬件连接:
  - SDA引脚: GPIO22
  - SCL引脚: GPIO23
'''

from machine import Pin, I2C
import time

# I2C 引脚定义（ESP32 默认常用引脚）
SDA_PIN = 22
SCL_PIN = 23

# 初始化 I2C
i2c = I2C(0, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=100000)

# AHT20 设备地址
AHT20_ADDR = 0x38

# 初始化传感器
def aht20_init():
    time.sleep_ms(40)  # 上电等待稳定
    i2c.writeto(AHT20_ADDR, b'\xBE\x08\x00')  # 初始化命令
    time.sleep_ms(10)

# 读取温湿度数据
def read_aht20():
    # 触发测量
    i2c.writeto(AHT20_ADDR, b'\xAC\x33\x00')
    time.sleep_ms(80)
    
    # 读取 6 字节数据
    data = i2c.readfrom(AHT20_ADDR, 6)
    
    # 计算湿度
    humidity = ((data[1] << 16) | (data[2] << 8) | data[3]) / 1048576 * 100
    
    # 计算温度
    temp = ((data[3] & 0x0F) << 16) | (data[4] << 8) | data[5]
    temp = temp / 1048576 * 200 - 50
    
    return round(temp, 2), round(humidity, 2)

# 主程序
def main():
    aht20_init()
    print("AHT20 温湿度传感器已初始化")
    
    while True:
        temperature, humidity = read_aht20()
        print(f"温度: {temperature}°C   湿度: {humidity}%")
        time.sleep(2)
