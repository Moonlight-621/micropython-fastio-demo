# # ─── 测试示例（直接运行） ────────────────────────────────────────────

# def main():
#     print("=== 高德诚舵机控制器 ESP32-P4 ===")

#     # 4 路 UART 独立配置（你随便改引脚）
#     servo1 = GdcServo(uart_num=1, tx=20, rx=21)
#     servo2 = GdcServo(uart_num=2, tx=22, rx=23)
#     servo3 = GdcServo(uart_num=3, tx=12, rx=13)
#     servo4 = GdcServo(uart_num=4, tx=26, rx=27)

#     # 统一使用 ID1（你所有舵机都是 ID1 即可）
#     sid = 1

#     # ========== 初始化：全部锁定 ==========
#     servo1.set_torque(sid, TORQUE_LOCKED)
#     servo2.set_torque(sid, TORQUE_LOCKED)
#     servo3.set_torque(sid, TORQUE_LOCKED)
#     servo4.set_torque(sid, TORQUE_LOCKED)
#     time.sleep_ms(200)

#     # ========== 2 号、3 号：锁定不动 ==========
#     print("\n✅ 2号、3号舵机已锁定，保持不动")

#     # ========== 1 号：40° → 18° 不动 ==========
#     print("\n✅ 1号舵机：40° → 18°")
#     servo1.move_angle(sid, -40, 600)
#     time.sleep_ms(800)
#     servo1.move_angle(sid, -18, 600)
#     time.sleep_ms(800)

#     # ========== 4 号：70° → 0° → 停10秒 → 归位 70° ==========
#     print("\n✅ 4号舵机：70° → 0°")
#     servo4.move_angle(sid, 70, 600)
#     time.sleep_ms(800)
#     servo4.move_angle(sid, 0, 600)
#     time.sleep_ms(800)

#     print("⏰ 4号舵机停留 10 秒...")
#     time.sleep(10)

#     print("🔄 4号舵机归位 70°")
#     servo4.move_angle(sid, 70, 800)
#     time.sleep_ms(1000)

#     # ========== 永久循环：实时显示 4 路角度 ==========
#     print("\n--- 所有动作完成，开始实时监控角度 ---\n")
#     while True:
#         a1 = servo1.read_angle(sid)
#         a2 = servo2.read_angle(sid)
#         a3 = servo3.read_angle(sid)
#         a4 = servo4.read_angle(sid)

#         print(f"📌 1号:{a1:.1f}°  2号:{a2:.1f}°  3号:{a3:.1f}°  4号:{a4:.1f}°")
#         time.sleep_ms(1000)






# ===================================
#     led灯
# ===================================
# import drivers.led as led
# led.main()


# ===================================
#     AHT20
# ===================================

# import drivers.AHT20_test as aht
# aht.main()

# ===================================
#     读取I2C设备地址
# ===================================
# import time
# from machine import I2C, Pin
# # 只打印 10 次就停止，不会卡死串口
# i2c = I2C(0, sda=Pin(22), scl=Pin(23), freq=100000)

# for i in range(30):
#     print(f"Hello World! {i}")
#     time.sleep(2)
#     print("I2C 设备地址：", i2c.scan())
#     time.sleep(1)


# from machine import Pin, I2C
# import time

# i2c = I2C(0, scl=Pin(23), sda=Pin(22), freq=100000)

# while True:
#     devices = i2c.scan()
#     print(devices)
#     time.sleep(2)

# 或者加延时，等待串口连接
# time.sleep(3)
# while True:
#     print("Hello")
#     time.sleep(1)


# ======================================================================================================
#     测试1
# ======================================================================================================




# ======================================================================================================
#     测试2
# ======================================================================================================
# import machine
# import st7789
# import time

# # 你的引脚
# spi = machine.SPI(2, 
#     baudrate=10000000,   # 先降速！20MHz 太高了
#     polarity=1, 
#     phase=1, 
#     sck=machine.Pin(30), 
#     mosi=machine.Pin(29)
# )

# display = st7789.ST7789(
#     spi, 
#     240, 240, 
#     dc=machine.Pin(12, machine.Pin.OUT),
#     reset=machine.Pin(13, machine.Pin.OUT),
# )

# print("开始初始化...")
# display.init()
# print("初始化完成！！！")

# while True:
#     # 测试：全屏红色！
#     print("正在填充红色...")
#     display.fill(st7789.RED)
#     time.sleep(1)
#     print("正在填充绿色...")
#     # 绿色
#     display.fill(st7789.GREEN)
#     time.sleep(1)
#     print("正在填充蓝色...")
#     # 蓝色
#     display.fill(st7789.BLUE)
#     time.sleep(1)

#     print("显示成功！")
#     time.sleep(1)


# ======================================================================================================
#     fastio
# ======================================================================================================
# import time

# import fastio
# from machine import Pin
# try:
#     from machine import UART
# except ImportError:  # 某些固件可能精简掉 UART
#     UART = None
# # 教学示例接线：
# # GPIO2  -> 翻转输出测试
# # GPIO4  -> PWM 输出
# # GPIO5  -> 超声波 TRIG
# # GPIO18 -> 超声波 ECHO（注意先降压到 3.3V）

# print("快速翻转 GPIO2 共 1000 次")
# fastio.toggle(2, 1000)

# print("执行 50 微秒延时")
# fastio.delay_us(50)

# print("在 GPIO4 启动 PWM：40kHz，占空比约 50%")
# fastio.pwm_start(4, 40000, 512)

# print("常规 GPIO 操作：GPIO2 置 1/0 5 次")
# gpio2 = Pin(2, Pin.OUT, value=0)
# for _ in range(5):
#     gpio2.on()
#     time.sleep_ms(100)
#     gpio2.off()
#     time.sleep_ms(100)

# if UART is not None:
#     print("UART 终端通道自检（GPIO17/16）")
#     try:
#         uart = UART(1, baudrate=115200, tx=17, rx=16)
#         uart.write(b"uart ready\r\n")
#     except Exception as exc:
#         print("UART 初始化失败：", exc)

# while True:
#     try:
#         distance_mm = fastio.ultrasonic(5, 18)
#         print("测得距离(毫米) =", distance_mm)
#     except OSError as exc:
#         print("超声波读取失败，请检查接线：", exc)
#     time.sleep(0.2)