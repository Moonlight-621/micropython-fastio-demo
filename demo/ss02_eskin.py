"""
demo/ss02_eskin.py

压力传感器模拟量读取
ESP32 MicroPython 模块化驱动

硬件连接:
  - 传感器 AO 输出: GPIO50
  - 量程: 0 ~ 3.3V
  - 精度: 12位 ADC (0~4095)

功能说明:
  - 读取原始ADC值
  - 转换为实际电压
"""
from machine import ADC, Pin

class eskin:
    def __init__(self, gpio=50):
        """
        初始化压力传感器
        :param gpio: ADC引脚，默认GPIO50
        """
        self.adc = ADC(Pin(gpio))
        self.adc.atten(ADC.ATTN_11DB)    # 量程 0-3.3V
        self.adc.width(ADC.WIDTH_12BIT)   # 12位精度 0~4095

    def read_raw(self):
        """读取原始ADC值 (0~4095)"""
        return self.adc.read()

    def read_voltage(self):
        """读取电压值 (0~3.3V)"""
        raw = self.read_raw()
        voltage = raw * 3.3 / 4095
        return round(voltage, 2)

# 测试函数
def test():
    sensor = eskin(gpio=50)
    while True:
        raw = sensor.read_raw()
        volt = sensor.read_voltage()
        print(f"原始值：{raw:4d} | 电压：{volt:.2f} V")
        time.sleep(0.8)

if __name__ == "__main__":
    import time
    test()
