# import demo.ss04_TOF_URAT as a

# a.main()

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
