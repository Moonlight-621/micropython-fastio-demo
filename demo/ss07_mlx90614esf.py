'''
demo/ss07_mlx90614esf.py

MLX90614 非接触红外测温传感器 I2C 驱动
默认设备地址: 0x5A 

硬件连接:
  - SDA引脚: GPIO27
  - SCL引脚: GPIO26
'''
from machine import Pin, I2C
import time

class MLX90614:
    # 传感器 I2C 地址
    MLX90614_ADDR = 0x5A

    def __init__(self, i2c):
        """
        初始化 MLX90614 红外测温传感器
        :param i2c: 已经初始化好的 I2C 对象
        """
        self.i2c = i2c

    def read_object(self):
        """
        读取被测物体温度
        :return: 物体温度 (float)
        """
        return self._read_temp(0x07)

    def read_ambient(self):
        """
        读取传感器自身环境温度
        :return: 环境温度 (float)
        """
        return self._read_temp(0x06)

    def _read_temp(self, cmd):
        """
        内部读取温度函数
        """
        data = bytearray(2)
        self.i2c.readfrom_mem_into(self.MLX90614_ADDR, cmd, data)
        
        val = (data[1] << 8) | data[0]
        temp = (val * 0.02) - 273.15
        return round(temp, 2)


# ==================== 主程序 ====================
def main():
    print("=== MLX90614 红外测温传感器 模块化测试 ===")

    I2C_SDA = 27
    I2C_SCL = 26
    i2c = I2C(0, sda=Pin(I2C_SDA), scl=Pin(I2C_SCL), freq=100000)
    
    # 初始化传感器
    mlx90614 = MLX90614(i2c)

    while True:
        # 直接读取
        obj_temp = mlx90614.read_object()    # 物体温度
        amb_temp = mlx90614.read_ambient()    # 环境温度

        print(f"物体温度: {obj_temp} °C  |  环境温度: {amb_temp} °C")
        time.sleep_ms(1000)

if __name__ == "__main__":
    main()
