"""
第一版 v1.0

"""
# import time
# import json
# from demo.ac05_servo_test import GdcServo, TORQUE_LOCKED, TORQUE_DAMPING

# time.sleep(3)
# # ==================== 配置 ====================
# SID = 1
# RECORD_MS = 70          # 录制采样间隔
# SMOOTH_LEVEL = 7        # 平滑等级（越高越丝滑）
# DEFAULT_MOVE_TIME = 450 # 统一顺滑运动时间
# TRACK_FILE = "arm_track.json"

# # 舵机
# servo1 = GdcServo(uart_num=1, tx=4, rx=3)
# servo2 = GdcServo(uart_num=2, tx=2, rx=1)
# servo3 = GdcServo(uart_num=3, tx=5, rx=8)
# servo4 = GdcServo(uart_num=4, tx=7, rx=6)
# servos = [servo1, servo2, servo3, servo4]

# track = []

# # ==================== 模式 ====================
# def set_damp():
#     for s in servos:
#         s.set_torque(SID, TORQUE_DAMPING)
#     time.sleep_ms(300)
#     print("✅ 拖拽模式，可手动掰动")

# def set_lock():
#     for s in servos:
#         s.set_torque(SID, TORQUE_LOCKED)
#     time.sleep_ms(300)
#     print("✅ 已锁定")

# # ==================== 读取角度 ====================
# def read_angles():
#     a1 = servo1.read_angle(SID) or 0
#     a2 = servo2.read_angle(SID) or 0
#     a3 = servo3.read_angle(SID) or 0
#     a4 = servo4.read_angle(SID) or 0
#     return round(a1,1), round(a2,1), round(a3,1), round(a4,1)

# # ==================== 录制 ====================
# def record():
#     global track
#     track = []
#     print("\n==== 开始录制（Ctrl+C 停止）====")
#     t0 = time.ticks_ms()
#     try:
#         while True:
#             a1,a2,a3,a4 = read_angles()
#             t = time.ticks_diff(time.ticks_ms(), t0)
#             track.append((t, a1,a2,a3,a4))
#             print(f"录制中 | 角度:{a1:5.1f} {a2:5.1f} {a3:5.1f} {a4:5.1f}", end="\r")
#             time.sleep_ms(RECORD_MS)
#     except KeyboardInterrupt:
#         print(f"\n✅ 录制完成：{len(track)} 帧")
#         with open(TRACK_FILE, "w") as f:
#             json.dump(track, f)
#         print("✅ 轨迹已保存")

# # ==================== ✅ 丝滑回放（终极版） ====================
# def play_smooth():
#     try:
#         with open(TRACK_FILE, "r") as f:
#             track = json.load(f)
#     except:
#         print("❌ 未找到轨迹文件")
#         return

#     print(f"\n==== 丝滑回放中 =====")
#     set_lock()
#     time.sleep_ms(300)

#     # 关键：每隔几帧取一个点，大幅减少指令，彻底不卡
#     key_frames = track[::SMOOTH_LEVEL]

#     for idx, (t, a1,a2,a3,a4) in enumerate(key_frames):
#         # 四轴同步运动，统一给足运动时间
#         servo1.move_angle(SID, a1, DEFAULT_MOVE_TIME)
#         servo2.move_angle(SID, a2, DEFAULT_MOVE_TIME)
#         servo3.move_angle(SID, a3, DEFAULT_MOVE_TIME)
#         servo4.move_angle(SID, a4, DEFAULT_MOVE_TIME)
        
#         time.sleep_ms(DEFAULT_MOVE_TIME + 50)  # 等舵机完全到位
#         print(f"回放 {idx+1}/{len(key_frames)}", end="\r")

#     print("\n✅ 回放完成！超级丝滑！")

# # ==================== 菜单 ====================
# def menu():
#     while True:
#         print("\n===== 机械臂 丝滑示教系统 =====")
#         print("1 - 进入拖拽模式")
#         print("2 - 开始录制动作")
#         print("3 - 丝滑回放动作 ✨")
#         print("4 - 锁定机械臂")
#         print("0 - 退出")
#         cmd = input(">>> 选择：")
#         if cmd == "1": set_damp()
#         elif cmd == "2": record()
#         elif cmd == "3": play_smooth()
#         elif cmd == "4": set_lock()
#         elif cmd == "0":
#             set_lock()
#             print("👋 退出")
#             break

# if __name__ == "__main__":
#     menu()






"""
多传感器集成主程序
串口规范输出 供上位机可视化
"""
from machine import Pin, I2C, UART, ADC, WDT
import time
import json

# 导入模块
from demo.ss05_aht20 import AHT20
from demo.ss07_mlx90614esf import MLX90614
from demo.ss04_TOF_URAT import TOF_Sense
from demo.ss02_eskin import eskin
from demo.ac02_led import WS2812
from demo.colors import *

# 硬件配置
I2C0_SDA = 27
I2C0_SCL = 26

I2C1_SDA = 21
I2C1_SCL = 20

TOF_TX = 12
TOF_RX = 13

ESKIN_PIN = 50
LED_PIN = 23

# 初始化
print("=== 系统初始化 ===")
i2c0 = I2C(0, sda=Pin(I2C0_SDA), scl=Pin(I2C0_SCL), freq=100000)
i2c1 = I2C(1, sda=Pin(I2C1_SDA), scl=Pin(I2C1_SCL), freq=100000)

mlx90614 = MLX90614(i2c0)
tof = TOF_Sense(921600, TOF_TX, TOF_RX)
eskin_s = eskin(ESKIN_PIN)
led = WS2812(LED_PIN, 1)
aht = AHT20(i2c1)
led.off()
wdt = WDT(timeout=5000)
print("=== 初始化完成 ===")

def main():
    led.set_color(0, 0, 255)
    time.sleep_ms(800)
    led.off()

    while True:
        wdt.feed()
        # 读取TOF
        tof_valid = tof.TOF_Active_Decoding()
        dist = tof.TOF_distance if tof_valid else 0

        # 读取红外温度
        try:
            obj_temp = mlx90614.read_object()
        except:
            obj_temp = 0

        # 读取压力电压
        try:
            volt = eskin_s.read_voltage()
        except:
            volt = 0

        # 读取温湿度
        try:
            temp, humi = aht.read()
        except:
            temp, humi = 0, 0

        # JSON格式串口输出
        data = {
            "tof_dist": dist,
            "amb_temp": temp,
            "humidity": humi,
            "obj_temp": obj_temp,
            "voltage": volt
        }
        print(json.dumps(data))

        # 彩灯提示
        led.set_color(0, 255, 0)
        time.sleep_ms(40)
        led.off()
        time.sleep_ms(100)

if __name__ == "__main__":
    main()

