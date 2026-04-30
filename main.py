# import demo.ss04_TOF_URAT as a

# a.main()


"""
多传感器集成主程序
无冲突 | 不崩溃 | 稳定运行 | 带看门狗
包含：
- AHT20 温湿度
- MLX90614 红外测温
- TOF 激光测距
- 压力传感器
- WS2812 RGB彩灯
- 看门狗
"""
from machine import Pin, I2C, UART, ADC, WDT
import time

# ==================== 导入所有模块 ====================
from demo.ss05_aht20 import AHT20
from demo.ss07_mlx90614esf import MLX90614
from demo.ss04_TOF_URAT import TOF_Sense
from demo.ss02_eskin import eskin
from demo.ac02_led import WS2812
from demo.colors import *

# ==================== 硬件统一配置 ====================

# I2C 0 → MLX90614红外
I2C0_SDA = 27
I2C0_SCL = 26

# I2C 1 → AHT20
I2C1_SDA = 10
I2C1_SCL = 9

# TOF 串口 UART1
TOF_TX = 12
TOF_RX = 13

# 压力传感器
ESKIN_PIN = 50

# RGB彩灯
LED_PIN = 23

# ==================== 全局初始化（只运行一次） ====================
print("=== 系统初始化中 ===")

# 初始化 I2C
i2c0 = I2C(0, sda=Pin(I2C0_SDA), scl=Pin(I2C0_SCL), freq=100000)
i2c1 = I2C(1, sda=Pin(I2C1_SDA), scl=Pin(I2C1_SCL), freq=100000)

# 初始化传感器
mlx90614 = MLX90614(i2c0)
tof      = TOF_Sense(921600, TOF_TX, TOF_RX)
eskin_s  = eskin(ESKIN_PIN)
led      = WS2812(LED_PIN, 1)
aht      = AHT20(i2c1)
led.off()
wdt = WDT(timeout=5000)

print("=== 初始化完成 ===")

# ==================== 主循环（稳定、不卡、不冲突） ====================
def main():
    led.set_color(0, 0, 255)    # 蓝色
    time.sleep_ms(800)
    led.off()

    while True:
        wdt.feed()

        # --------------------- 【关键】TOF 必须快速轮询 ---------------------
        try:
            # 连续读3次，保证不丢帧（传感器主动发，必须快读）
            for _ in range(3):
                tof.TOF_Active_Decoding()
                time.sleep_ms(5)
        except Exception as e:
            print(f"[TOF] 读取异常: {e}")

        wdt.feed()

        # --------------------- MLX90614 红外 ---------------------
        try:
            obj_temp = mlx90614.read_object()
            amb_temp = mlx90614.read_ambient()
            print(f"[MLX90614] 物体:{obj_temp}°C  环境:{amb_temp}°C")
        except:
            print("[MLX90614] 读取失败")

        wdt.feed()
        time.sleep_ms(100)

        # --------------------- 压力传感器 ---------------------
        try:
            raw = eskin_s.read_raw()
            volt = eskin_s.read_voltage()
            print(f"[ESKIN] 原始:{raw}  电压:{volt}V")
        except:
            print("[ESKIN] 读取失败")

        wdt.feed()
        time.sleep_ms(100)

        # --------------------- 温湿度传感器 ---------------------
        try:
            temp, humi = aht.read()
            print(f"[AHT20] 温度: {temp} °C   湿度: {humi} %RH")
            print("-" * 30)

        except:
            print("[AHT20] 读取失败")

        wdt.feed()
        time.sleep_ms(100)

        # --------------------- RGB ---------------------
        led.set_color(0, 255, 0)
        time.sleep_ms(100)
        led.off()

        print("-" * 50)

# ==================== 启动 ====================
if __name__ == "__main__":
    main()


"""
扫描i2c设备
"""
# import time
# from machine import I2C, Pin
# # 只打印 10 次就停止，不会卡死串口
# i2c = I2C(0, scl=Pin(9),sda=Pin(10),freq=100000)

# for i in range(30):
#     print(f"Hello World! {i}")
#     time.sleep(2)
#     print("I2C 设备地址：", i2c.scan())
#     time.sleep(1)

"""
测试舵机
"""
# import time
# from demo.ac05_servo_test import GdcServo,TORQUE_LOCKED
# def main():
#     time.sleep_ms(2000)
#     print("=== 高德诚舵机控制器 ESP32-P4 ===")
    
#     # # 想改就直接改数字！
#     servo1 = GdcServo(uart_num=1, tx=4, rx=3)
#     servo2 = GdcServo(uart_num=2, tx=2, rx=1)
#     servo3 = GdcServo(uart_num=3, tx=5, rx=8)
#     servo4 = GdcServo(uart_num=4, tx=7, rx=6)

#     time.sleep_ms(2000)

#     # # 1. 循环扫描在线舵机
#     found1 = servo1.scan(1, 20)
#     found2 = servo2.scan(1, 20)
#     found3 = servo3.scan(1, 20)
#     found4 = servo4.scan(1, 20)

#     # # 2. 打印在线ID
#     print("在线舵机ID1:", found1)
#     print("在线舵机ID2:", found2)
#     print("在线舵机ID3:", found3)
#     print("在线舵机ID4:", found4)

#     sid1 = found1[0]  # 使用第一个在线舵机
#     sid2 = found2[0]  # 使用第一个在线舵机
#     sid3 = found3[0]  # 使用第一个在线舵机
#     sid4 = found4[0]  # 使用第一个在线舵机


#     # # 3. 锁定舵机
    
#     print("锁定舵机:", sid1)
#     servo1.set_torque(sid1, TORQUE_LOCKED)
#     time.sleep_ms(100)

#     print("锁定舵机:", sid2)
#     servo2.set_torque(sid2, TORQUE_LOCKED)
#     time.sleep_ms(100)

#     print("锁定舵机:", sid3)
#     servo3.set_torque(sid3, TORQUE_LOCKED)
#     time.sleep_ms(100)

#     print("锁定舵机:", sid4)
#     servo4.set_torque(sid4, TORQUE_LOCKED)
#     time.sleep_ms(100)

#     # # 4. 循环实时读取当前角度
#     print(f"--- 开始实时读取 ID 角度 ---\n")
#     while True:
#         angle = servo1.read_angle(sid1)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[1]角度：{angle:.1f} °")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000)  

#         angle = servo2.read_angle(sid2)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[2]角度：{angle:.1f} °")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000)  

#         angle = servo3.read_angle(sid3)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[3]角度：{angle:.1f} °")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000)  

#         angle = servo4.read_angle(sid4)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[4]角度：{angle:.1f} °")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000) 

# if __name__ == "__main__":
#     main()
