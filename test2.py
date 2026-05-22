# import demo.ss07_mlx90614esf as a

# a.main()
"""
极简 ZW101 指纹模块 通电/通信 检测代码
接线：
TX 模块 → GPIO49 (MCU RX)
RX 模块 → GPIO48 (MCU TX)
V_SENSOR → 必须接 3.3V 电源脚！！！
"""
# from machine import UART, Pin
# import time

# # 配置串口
# uart = UART(1, baudrate=57600, tx=Pin(49), rx=Pin(48), timeout=1000)

# # 官方标准握手指令 0x35
# FP_HANDSHAKE = b'\xEF\x01\xFF\xFF\xFF\xFF\x01\x00\x03\x35\x00\x39'

# def fp_is_power_on():
#     time.sleep_ms(200)  # 等待模组初始化
#     # 先清空缓冲区
#     uart.read()
#     # 主动发送握手指令
#     uart.write(FP_HANDSHAKE)
#     resp = uart.read(20)
#     if not resp:
#         return False
#     # 校验包头+确认码00
#     if resp.startswith(b'\xef\x01') and len(resp)>=10 and resp[9]==0x00:
#         return True
#     return False

# while True:
#     if fp_is_power_on():
#         print("✅ 指纹模组通电就绪，通信正常")
#     else:
#         print("❌ 模组未上电/接线异常/V_SENSOR无3.3V")
#     time.sleep(1)



"""
# ZW101 指纹模块 MicroPython 驱动
# - 无 TOUCH_OUT 依赖，纯串口通信
# - 用户命令通过 USB REPL 输入（input）
# - 接线：
#     模块 VCC  -> 5V（或 3.3V，依模块而定）
#     模块 GND  -> GND
#     模块 TX   -> MCU_RX (GPIO49)
#     模块 RX   -> MCU_TX (GPIO48)
#     V_SENSOR  -> GPIO47 (软件输出 3.3V 供电)
# """

# from machine import UART, Pin
# import time
# import sys

# # ===================== 配置区 =====================
# # 指纹模块串口（根据实际接线修改）
# FP_TX_PIN = 49       # 接模块 RX
# FP_RX_PIN = 48       # 接模块 TX
# BAUD_RATE = 57600

# # V_SENSOR 供电控制引脚
# # VSENSOR_PIN = 50     # V_SENSOR 接 GPIO47

# # 调试开关（打印收发十六进制数据）
# DEBUG = True
# # =================================================

# # 协议常量
# HEADER_HIGH = 0xEF
# HEADER_LOW = 0x01
# DEVICE_ADDRESS = 0xFFFFFFFF

# # 指令码
# CMD_GET_IMAGE = 0x01
# CMD_GEN_CHAR = 0x02
# CMD_MATCH = 0x03
# CMD_SEARCH = 0x04
# CMD_REG_MODEL = 0x05
# CMD_STORE_CHAR = 0x06
# CMD_CLEAR_LIB = 0x0D
# CMD_READ_SYSPARA = 0x0F

# # ===================== 初始化 V_SENSOR 供电 =====================
# # 把 GPIO47 设置为输出模式，并输出高电平（3.3V）给 V_SENSOR 供电
# # vsensor = Pin(VSENSOR_PIN, Pin.OUT)
# # vsensor.value(1)  # 高电平 = 供电
# # time.sleep_ms(50) # 等待模块上电稳定

# # 初始化串口（与指纹模块通信）
# uart = UART(1,baudrate=BAUD_RATE, tx=Pin(FP_TX_PIN), rx=Pin(FP_RX_PIN),
#             timeout=500, timeout_char=10)

# # ===================== 工具函数 =====================
# def hex_dump(data, prefix=""):
#     if DEBUG:
#         print(prefix, end="")
#         for b in data:
#             print(f"{b:02X} ", end="")
#         print()

# def send_cmd_base(cmd, params=None):
#     """发送任意长度参数的命令包，自动计算校验和"""
#     if params is None:
#         params = []
#     length = 1 + len(params)          # 指令码 + 参数个数
#     checksum = 1 + length + cmd + sum(params)

#     pkg = bytearray([
#         HEADER_HIGH,
#         HEADER_LOW,
#         (DEVICE_ADDRESS >> 24) & 0xFF,
#         (DEVICE_ADDRESS >> 16) & 0xFF,
#         (DEVICE_ADDRESS >> 8) & 0xFF,
#         DEVICE_ADDRESS & 0xFF,
#         0x01,                          # 命令包标识
#         (length >> 8) & 0xFF,
#         length & 0xFF,
#         cmd
#     ])
#     pkg.extend(params)
#     pkg.append((checksum >> 8) & 0xFF)
#     pkg.append(checksum & 0xFF)

#     hex_dump(pkg, "TX: ")
#     uart.write(pkg)

# def receive_response(timeout_ms=500):
#     """接收响应，返回 (成功标志, 数据字节数组)"""
#     start = time.ticks_ms()
#     resp = bytearray()
#     while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
#         if uart.any():
#             resp += uart.read(1)
#     hex_dump(resp, "RX: ")

#     # 检查最小长度、包头、确认码
#     if len(resp) >= 12 and resp[0] == HEADER_HIGH and resp[1] == HEADER_LOW and resp[9] == 0x00:
#         return True, resp
#     return False, resp

# def wait_finger_and_get_image(buffer_id=1):
#     """
#     主动轮询获取图像并生成特征（不使用TOUCH_OUT）
#     返回是否成功
#     """
#     print("请按压手指...")
#     # 循环获取图像，直到成功
#     while True:
#         send_cmd_base(CMD_GET_IMAGE)
#         ok, _ = receive_response()
#         if ok:
#             break
#         else:
#             print("未检测到手指，请再次按压...")
#             time.sleep(1)
#     # 生成特征
#     send_cmd_base(CMD_GEN_CHAR, [buffer_id])
#     ok, _ = receive_response()
#     if not ok:
#         print("生成特征失败")
#         return False
#     return True

# # ===================== 核心功能函数 =====================
# def read_fp_info():
#     """读取模块参数并打印"""
#     print("ZW101 FPM info:")
#     send_cmd_base(CMD_READ_SYSPARA)
#     ok, resp = receive_response(2000)
#     if ok and len(resp) >= 28:
#         reg_cnt = (resp[10] << 8) | resp[11]
#         temp_size = (resp[12] << 8) | resp[13]
#         lib_size = (resp[14] << 8) | resp[15]
#         level = (resp[16] << 8) | resp[17]
#         addr = (resp[18] << 24) | (resp[19] << 16) | (resp[20] << 8) | resp[21]
#         pack_code = (resp[22] << 8) | resp[23]
#         baud_code = (resp[24] << 8) | resp[25]

#         pack_map = {0:32, 1:64, 2:128, 3:256}
#         pack_size = pack_map.get(pack_code, 32)

#         print(f"已注册数量：{reg_cnt}")
#         print(f"模板大小：0x{temp_size:04X}")
#         print(f"库容量：{lib_size}")
#         print(f"安全等级：{level}")
#         print(f"设备地址：0x{addr:08X}")
#         print(f"数据包大小：{pack_size}")
#         print(f"波特率：{baud_code * 9600}")
#         return True
#     else:
#         print("读取参数失败")
#         return False

# def register_fp():
#     """注册指纹（需要连续按压3次）"""
#     print("\n开始注册指纹，请按提示按压手指...")
#     buffer_id = 1
#     while buffer_id <= 3:
#         print(f"===== 第 {buffer_id} 次采集 =====")
#         if not wait_finger_and_get_image(buffer_id):
#             print("本次采集失败，请重试")
#             continue
#         print(f"第 {buffer_id} 次采集成功")
#         buffer_id += 1
#         time.sleep(0.5)  # 给用户抬起手指的时间

#     print("正在合并特征...")
#     send_cmd_base(CMD_REG_MODEL)
#     ok, _ = receive_response()
#     if not ok:
#         print("合并特征失败")
#         return False

#     print("正在存储模板...")
#     # Buffer 1, 存储到 ID 0
#     send_cmd_base(CMD_STORE_CHAR, [1, 0x00, 0x00])
#     ok, _ = receive_response()
#     if ok:
#         print("✅ 指纹注册成功！")
#         return True
#     else:
#         print("存储失败")
#         return False

# def search_fp():
#     """搜索指纹"""
#     print("\n开始搜索指纹...")
#     if not wait_finger_and_get_image(1):
#         return False

#     # 搜索整个指纹库（假设库容量最多100，从第0页开始搜索100页）
#     # 参数：[BufferID=1, StartPage_H=0, StartPage_L=0, Count_H=0, Count_L=100]
#     send_cmd_base(CMD_SEARCH, [1, 0x00, 0x00, 0x00, 0x64])
#     ok, resp = receive_response()
#     if ok and len(resp) >= 16:
#         page_id = (resp[10] << 8) | resp[11]
#         score = (resp[12] << 8) | resp[13]
#         print(f"✅ 匹配成功！ID: {page_id}, 得分: {score}")
#         return True
#     elif ok:
#         print("✅ 匹配成功（未获取到ID）")
#         return True
#     else:
#         print("❌ 未匹配到指纹")
#         return False

# def clear_fp_lib():
#     """清空指纹库"""
#     print("正在清空指纹库...")
#     send_cmd_base(CMD_CLEAR_LIB)
#     ok, _ = receive_response()
#     if ok:
#         print("✅ 清空成功")
#         return True
#     else:
#         print("清空失败")
#         return False

# # ===================== 主程序 =====================
# def main():
#     print("ZW101 指纹模块启动（无TOUCH_OUT + GPIO47供电）")
#     # 读取模块信息
#     if not read_fp_info():
#         print("警告：读取模块信息失败，请检查接线和供电")

#     # 命令菜单
#     print("\n" + "-"*40)
#     print("命令输入（通过 USB REPL）：")
#     print("  1  -> 注册指纹")
#     print("  2  -> 搜索指纹")
#     print("  3  -> 清空指纹库")
#     print("-"*40)

#     while True:
#         try:
#             cmd = input("\n请输入命令: ").strip()
#         except (KeyboardInterrupt, EOFError):
#             print("\n退出程序")
#             break

#         if cmd == "1":
#             register_fp()
#         elif cmd == "2":
#             search_fp()
#         elif cmd == "3":
#             clear_fp_lib()
#         elif cmd == "":
#             continue
#         else:
#             print(f"未知命令: {cmd}")

# if __name__ == "__main__":
#     main()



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
# from machine import Pin, I2C, UART, ADC, WDT
# import time

# # ==================== 导入所有模块 ====================
# from demo.ss05_aht20 import AHT20
# from demo.ss07_mlx90614esf import MLX90614
# from demo.ss04_TOF_URAT import TOF_Sense
# from demo.ss02_eskin import eskin
# from demo.ac02_led import WS2812
# from demo.colors import *

# # ==================== 硬件统一配置 ====================

# # I2C 0 → MLX90614红外
# I2C0_SDA = 27
# I2C0_SCL = 26

# # I2C 1 → AHT20
# I2C1_SDA = 10
# I2C1_SCL = 9

# # TOF 串口 UART1
# TOF_TX = 12
# TOF_RX = 13

# # 压力传感器
# ESKIN_PIN = 50

# # RGB彩灯
# LED_PIN = 23

# # ==================== 全局初始化（只运行一次） ====================
# print("=== 系统初始化中 ===")

# # 初始化 I2C
# i2c0 = I2C(0, sda=Pin(I2C0_SDA), scl=Pin(I2C0_SCL), freq=100000)
# i2c1 = I2C(1, sda=Pin(I2C1_SDA), scl=Pin(I2C1_SCL), freq=100000)

# # 初始化传感器
# mlx90614 = MLX90614(i2c0)
# tof      = TOF_Sense(921600, TOF_TX, TOF_RX)
# eskin_s  = eskin(ESKIN_PIN)
# led      = WS2812(LED_PIN, 1)
# aht      = AHT20(i2c1)
# led.off()
# wdt = WDT(timeout=5000)

# print("=== 初始化完成 ===")

# # ==================== 主循环（稳定、不卡、不冲突） ====================
# def main():
#     led.set_color(0, 0, 255)    # 蓝色
#     time.sleep_ms(800)
#     led.off()

#     while True:
#         wdt.feed()

#         # --------------------- 【关键】TOF 必须快速轮询 ---------------------
#         try:
#             # 连续读3次，保证不丢帧（传感器主动发，必须快读）
#             for _ in range(3):
#                 tof.TOF_Active_Decoding()
#                 time.sleep_ms(5)
#         except Exception as e:
#             print(f"[TOF] 读取异常: {e}")

#         wdt.feed()

#         # --------------------- MLX90614 红外 ---------------------
#         try:
#             obj_temp = mlx90614.read_object()
#             amb_temp = mlx90614.read_ambient()
#             print(f"[MLX90614] 物体:{obj_temp}°C  环境:{amb_temp}°C")
#         except:
#             print("[MLX90614] 读取失败")

#         wdt.feed()
#         time.sleep_ms(100)

#         # --------------------- 压力传感器 ---------------------
#         try:
#             raw = eskin_s.read_raw()
#             volt = eskin_s.read_voltage()
#             print(f"[ESKIN] 原始:{raw}  电压:{volt}V")
#         except:
#             print("[ESKIN] 读取失败")

#         wdt.feed()
#         time.sleep_ms(100)

#         # --------------------- 温湿度传感器 ---------------------
#         try:
#             temp, humi = aht.read()
#             print(f"[AHT20] 温度: {temp} °C   湿度: {humi} %RH")
#             print("-" * 30)

#         except:
#             print("[AHT20] 读取失败")

#         wdt.feed()
#         time.sleep_ms(100)

#         # --------------------- RGB ---------------------
#         led.set_color(0, 255, 0)
#         time.sleep_ms(100)
#         led.off()

#         print("-" * 50)

# # ==================== 启动 ====================
# if __name__ == "__main__":
#     main()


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
    测试舵机动作
"""
# import time
# from demo.ac05_servo_test import GdcServo, TORQUE_LOCKED, TORQUE_DAMPING

# def main():
#     print("=== 高德诚舵机控制器 ESP32-P4 ===")

#     # 4 路 UART 独立配置（和你原来完全一样）
#     servo1 = GdcServo(uart_num=1, tx=4, rx=3)
#     servo2 = GdcServo(uart_num=2, tx=2, rx=1)
#     servo3 = GdcServo(uart_num=3, tx=5, rx=8)
#     servo4 = GdcServo(uart_num=4, tx=7, rx=6)

#     sid = 1  # 你所有舵机都是 ID1

#     # 阻尼 → 锁定（标准流程）
#     servo1.set_torque(sid, TORQUE_DAMPING)
#     servo2.set_torque(sid, TORQUE_DAMPING)
#     servo3.set_torque(sid, TORQUE_DAMPING)
#     servo4.set_torque(sid, TORQUE_DAMPING)
#     time.sleep_ms(300)

#     # ========== 初始化 ==========
#     servo1.set_torque(sid, TORQUE_LOCKED)
#     servo2.move_angle(sid, -102.4, 2000)  # 时间放大 = 慢速
#     time.sleep_ms(2000)
#     servo2.set_torque(sid, TORQUE_LOCKED)
#     servo3.set_torque(sid, TORQUE_LOCKED)
#     servo4.set_torque(sid, TORQUE_LOCKED)
#     time.sleep_ms(500)

#     print("\n✅ 2号、3号舵机已锁定")

#     # ========== 1号舵机 慢速动作 ==========
#     print("\n✅ 1号舵机：-40° → -15°（超丝滑）")
#     servo1.move_angle(sid, -40, 2000)   # 2000ms = 很慢很柔
#     time.sleep_ms(2000)
#     servo1.move_angle(sid, -15, 1500)
#     time.sleep_ms(1500)

#     # ========== 4号舵机 慢速动作 ==========
#     print("\n✅ 4号舵机：69° → -10°（丝滑）")
#     servo4.move_angle(sid, 69, 2000)
#     time.sleep_ms(2000)
#     servo4.move_angle(sid, -10, 2500)
#     time.sleep_ms(2500)

#     print("⏰ 停留 10 秒")
#     time.sleep(10)

#     print("🔄 4号归位 69°")
#     servo4.move_angle(sid, 69, 2000)
#     time.sleep_ms(2000)

#     # ========== 实时显示角度 ==========
#     print("\n--- 动作完成，实时角度监控 ---")
#     while True:
#         a1 = servo1.read_angle(sid)
#         a2 = servo2.read_angle(sid)
#         a3 = servo3.read_angle(sid)
#         a4 = servo4.read_angle(sid)

#         print(f"📌 1:{a1:5.1f}°  2:{a2:5.1f}°  3:{a3:5.1f}°  4:{a4:5.1f}°")
#         time.sleep_ms(500)


"""
读取舵机角度
    初始：
        📌 舵机[1]角度： 1.5°
        📌 舵机[2]角度： 11.4°
        📌 舵机[3]角度：-55.3°
        📌 舵机[4]角度： 66.6°
    运动范围：
        夹爪： 1.5°～ -82.8°（爪子张开最大）
        手腕： 89.4°（往左转）～ -71.8°（往右转）
        小臂： -102.4°（最大往上抬高）～ 71.6°（大臂到-50°～-62.0°，小臂往下转最大到71.6°）
        大臂： 66.6°～ -62.0°（往上抬）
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
#             print(f"📌 舵机[1]角度：{angle:.1f}°")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000)  

#         angle = servo2.read_angle(sid2)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[2]角度：{angle:.1f}°")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000)  

#         angle = servo3.read_angle(sid3)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[3]角度：{angle:.1f}°")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000)  

#         angle = servo4.read_angle(sid4)  # 读取角度
#         if angle is not None:
#             print(f"📌 舵机[4]角度：{angle:.1f}°")
#         else:
#             print("⚠️  读取角度失败")
#         time.sleep_ms(1000) 

#         print("==================================")

"""
    复杂动作展示
"""
import time
from demo.ac05_servo_test import GdcServo, TORQUE_LOCKED, TORQUE_DAMPING

def main():
    print("=== 4轴机械臂 运动模拟 ===")
    # 引脚定义
    servo1 = GdcServo(uart_num=1, tx=4, rx=3)  # 夹爪
    servo2 = GdcServo(uart_num=2, tx=2, rx=1)  # 手腕
    servo3 = GdcServo(uart_num=3, tx=5, rx=8)  # 小臂
    servo4 = GdcServo(uart_num=4, tx=7, rx=6)  # 大臂
    sid = 1

    # 初始化阻尼顺滑启动
    servo1.set_torque(sid, TORQUE_DAMPING)
    servo2.set_torque(sid, TORQUE_DAMPING)
    servo3.set_torque(sid, TORQUE_DAMPING)
    servo4.set_torque(sid, TORQUE_DAMPING)
    time.sleep_ms(400)

    # 锁定扭矩固定姿态
    servo1.set_torque(sid, TORQUE_LOCKED)
    servo2.set_torque(sid, TORQUE_LOCKED)
    servo3.set_torque(sid, TORQUE_LOCKED)
    servo4.set_torque(sid, TORQUE_LOCKED)
    time.sleep_ms(300)

    print("初始待机姿态就绪\n")
    # ====================== 动作流程 ======================
    # 动作1：大臂小幅抬升，预留下沉空间
    print("1.大臂缓慢抬升")
    servo4.move_angle(sid, -35, 1800)
    time.sleep_ms(1800)

    # 动作2：小臂向下下压（贴近物料，核心下压动作）
    print("2.小臂下压靠近物料")
    servo3.move_angle(sid, 45, 2000)
    time.sleep_ms(2000)

    # 动作3：手腕向右旋转对位抓取位置
    print("3.手腕右转对准物料")
    servo2.move_angle(sid, -40, 1200)
    time.sleep_ms(1200)

    # 动作4：夹爪缓慢张开准备抓取
    print("4.夹爪张开")
    servo1.move_angle(sid, -75, 1000)
    time.sleep_ms(1000)

    # 动作5：小臂再次微调下压，贴合物料
    print("5.小臂微调下沉贴合")
    servo3.move_angle(sid, 60, 1500)
    time.sleep_ms(1500)

    # 动作6：夹爪闭合夹紧物料
    print("6.夹爪闭合抓取")
    servo1.move_angle(sid, 8, 1200)
    time.sleep_ms(1200)

    # 动作7：小臂向上抬升，带起物料
    print("7.小臂抬升提起物料")
    servo3.move_angle(sid, -20, 2200)
    time.sleep_ms(2200)

    # 动作8：大臂继续抬高，抬高整体高度
    print("8.大臂抬高悬空")
    servo4.move_angle(sid, -55, 2000)
    time.sleep_ms(2000)

    # 动作9：手腕向左旋转，移动物料至放置区
    print("9.手腕左转平移物料")
    servo2.move_angle(sid, 60, 1600)
    time.sleep_ms(1600)

    # 动作10：小臂缓慢下放，准备放置
    print("10.小臂下放准备放置")
    servo3.move_angle(sid, 35, 1800)
    time.sleep_ms(1800)

    # 动作11：大臂回落降低高度
    print("11.大臂回落定位")
    servo4.move_angle(sid, -20, 1500)
    time.sleep_ms(1500)

    # 动作12：夹爪张开松开放下物料
    print("12.夹爪松开放置物料")
    servo1.move_angle(sid, -70, 1000)
    time.sleep_ms(1000)

    # 动作13：全轴平稳回归初始待机位置
    print("13.机械臂回归初始姿态")
    servo1.move_angle(sid, 4, 1000)
    time.sleep_ms(1000)
    servo2.move_angle(sid, 0, 1500)
    time.sleep_ms(1500)
    servo3.move_angle(sid, -55.3, 2000)
    time.sleep_ms(2001)
    servo4.move_angle(sid, 66.6, 3000)
    time.sleep_ms(3000)

    print("\n✅ 完整抓取放置动作执行完毕")
    # 实时角度监测
    while True:
        a1 = servo1.read_angle(sid) or 0
        a2 = servo2.read_angle(sid) or 0
        a3 = servo3.read_angle(sid) or 0
        a4 = servo4.read_angle(sid) or 0
        print(f"夹爪:{a1:5.1f}° 手腕:{a2:5.1f}° 小臂:{a3:5.1f}° 大臂:{a4:5.1f}°")
        time.sleep_ms(500)

if __name__ == "__main__":
    main()

