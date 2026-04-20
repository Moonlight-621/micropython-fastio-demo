from machine import ADC, Pin
import time

# 初始化ADC引脚（压力传感器 AO 接 GPIO50）
adc = ADC(Pin(50))

# 设置量程 0-3.3V（传感器AO输出不超过3.3V）
adc.atten(ADC.ATTN_11DB)

# 设置精度 12位（0~4095）
adc.width(ADC.WIDTH_12BIT)

# 循环读取
while True:
    # 读取原始值 0~4095
    sensor_value = adc.read()
    
    # 换算成电压 0~3.3V
    voltage = sensor_value * 3.3 / 4095
    
    # 打印
    print("原始值：%4d | 电压：%.2f V" % (sensor_value, voltage))
    
    time.sleep(0.8)