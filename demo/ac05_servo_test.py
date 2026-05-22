'''
demo/ac05_servo_test.py

高德诚舵机控制工具 - MicroPython for ESP32-P4
硬件接线：
    ESP32-P4 UART1 TX -> 舵机总线 RX
    ESP32-P4 UART1 RX -> 舵机总线 TX
    共地！舵机单独供电！
#     servo1 = GdcServo(uart_num=1, tx=4, rx=3)
#     servo2 = GdcServo(uart_num=2, tx=2, rx=1)
#     servo3 = GdcServo(uart_num=3, tx=5, rx=8)
#     servo4 = GdcServo(uart_num=4, tx=7, rx=6)
'''

import machine
import time
import struct

# 全局调试开关
DEBUG = False

# ─── 高德诚协议常量 ──────────────────────────────────────────────────
HEADER_HOST  = 0xAB   # 主机 → 舵机
HEADER_SLAVE = 0xAC   # 舵机 → 主机
BROADCAST_ID = 0xFE
SUPER_ID     = 0xFD

# 命令码
CMD_QUICK_QUERY     = 0x02  # 快速查询（探测在线）
CMD_DEVICE_ID       = 0x10  # 设备 ID（读/写）
CMD_BAUDRATE        = 0x11  # 波特率
CMD_ANGLE_LIMIT     = 0x14  # 角度限制
CMD_TORQUE_SWITCH   = 0x40  # 扭矩开关
CMD_MOVE_ANGLE_TIME = 0x41  # 转动（时间模式）
CMD_CURRENT_POS     = 0x51  # 当前位置
CMD_SAVE_PARAMS     = 0x2E  # 保存参数

TORQUE_FREE      = 0  # 自由可转动
TORQUE_DAMPING   = 1  # 阻尼
TORQUE_LOCKED    = 3  # 锁死（掰不动！）

DEFAULT_BAUDRATE = 115200
DEFAULT_TIMEOUT  = 150  # ms

# ─── 协议实现 ────────────────────────────────────────────────────────
def calc_checksum(frame: bytes) -> int:
    """双重字节累加和校验"""
    cks1 = 0xAB
    cks2 = 0xAC
    for b in frame:
        cks1 = (cks1 + b) & 0xFF
        cks2 = (cks2 + cks1) & 0xFF
    return (cks1 + cks2) & 0xFF

def build_frame(servo_id: int, cmd: int, data: bytes = b'') -> bytes:
    """构建主机→舵机帧"""
    length = 5 + len(data)
    frame = bytes([HEADER_HOST, servo_id, length, cmd]) + data
    chk = calc_checksum(frame)
    return frame + bytes([chk])

def parse_response(data: bytes, expected_id: int) -> bytes | None:
    """解析舵机响应"""
    if len(data) < 5:
        return None
    if data[0] != HEADER_SLAVE:
        return None
    if data[1] != expected_id:
        return None
    payload_len = data[2] - 5
    if payload_len < 0:
        return None
    return data[4:4 + payload_len]

class GdcServo:
    """ESP32 舵机控制类"""
    SCAN_TIMEOUT  = 30   # ms
    CMD_TIMEOUT   = 150  # ms

    def __init__(self, uart_num, tx, rx, baud=DEFAULT_BAUDRATE):
        self.uart = machine.UART(
            uart_num,
            baudrate=baud,
            tx=tx,
            rx=rx,
            bits=8,
            parity=None,
            stop=1,
            timeout=self.SCAN_TIMEOUT
        )
        time.sleep_ms(50)
        self.uart.read()  # 清空缓存

    def _send_recv(self, frame: bytes, timeout_ms: int) -> bytes:
        """发送并接收数据"""
        self.uart.read()  # 清空缓冲区
        self.uart.write(frame)
        time.sleep_ms(3)
        raw = self.uart.read(64)
        
        if DEBUG and raw:
            print(f"[DBG] RAW: {raw.hex()}")
        
        return self._strip_echo(raw if raw else b'')

    @staticmethod
    def _strip_echo(data: bytes) -> bytes:
        """剥离回显"""
        if not data:
            return b''
        if data[0] == HEADER_SLAVE:
            return data
        idx = data.find(bytes([HEADER_SLAVE]))
        return data[idx:] if idx > 0 else data

    def ping(self, servo_id: int) -> bool:
        """探测舵机是否在线"""
        frame = build_frame(servo_id, CMD_QUICK_QUERY)
        resp = self._send_recv(frame, self.SCAN_TIMEOUT)
        return len(resp) >= 5 and resp[0] == HEADER_SLAVE and resp[1] == servo_id

    def scan(self, start=1, end=20) -> list:
        """扫描在线舵机"""
        found = []
        print(f"扫描 {start}-{end} ...")
        for sid in range(start, end+1):
            if self.ping(sid):
                found.append(sid)
                print(f"找到 ID: {sid}")
            time.sleep_ms(5)
        print(f"扫描完成，找到 {len(found)} 个舵机")
        return found

    def read_angle(self, servo_id: int) -> float | None:
        """读取当前角度"""
        frame = build_frame(servo_id, CMD_CURRENT_POS)
        resp = self._send_recv(frame, self.CMD_TIMEOUT)
        if len(resp) >= 7 and resp[1] == servo_id:
            angle_tenth = struct.unpack('<h', resp[4:6])[0]
            return angle_tenth / 10.0
        return None

    def read_angle_limits(self, servo_id: int) -> tuple | None:
        """读取角度限位"""
        frame = build_frame(servo_id, CMD_ANGLE_LIMIT)
        resp = self._send_recv(frame, self.CMD_TIMEOUT)
        if len(resp) >= 13:
            ccw = struct.unpack('<i', resp[4:8])[0] / 10.0
            cw = struct.unpack('<i', resp[8:12])[0] / 10.0
            return (ccw, cw)
        return None

    def set_id(self, current_id: int, new_id: int) -> bool:
        """修改舵机ID"""
        if not 1 <= new_id <= 250:
            print("ID 必须 1-250")
            return False
        data = struct.pack('<H', new_id)
        frame = build_frame(current_id, CMD_DEVICE_ID, data)
        self._send_recv(frame, self.CMD_TIMEOUT)
        time.sleep_ms(100)
        return self.ping(new_id)
    
    def set_torque(self, servo_id: int, state: int):
        """设置扭矩模式"""
        frame = build_frame(servo_id, CMD_TORQUE_SWITCH, bytes([state]))
        self._send_recv(frame, self.CMD_TIMEOUT)


    def move_angle(self, servo_id: int, angle: float, time_ms=500):
        """转动到指定角度"""
        angle = max(-135.0, min(135.0, angle))
        angle_tenth = int(round(angle * 10))
        data = struct.pack('<hH', angle_tenth, time_ms)
        frame = build_frame(servo_id, CMD_MOVE_ANGLE_TIME, data)
        self._send_recv(frame, self.CMD_TIMEOUT)

    def save_params(self):
        """保存参数到舵机Flash"""
        data = bytes([0xF1, 0xF2, 0xF3, 0xF4])
        frame = build_frame(SUPER_ID, CMD_SAVE_PARAMS, data)
        self._send_recv(frame, self.CMD_TIMEOUT)
        time.sleep_ms(200)

"""
    简单的抓取动作
"""

def main():
    print("=== 高德诚舵机控制器 ESP32-P4 ===")

    # 4 路 UART 独立配置（你随便改引脚）
    servo1 = GdcServo(uart_num=1, tx=4, rx=3)
    servo2 = GdcServo(uart_num=2, tx=2, rx=1)
    servo3 = GdcServo(uart_num=3, tx=5, rx=8)
    servo4 = GdcServo(uart_num=4, tx=7, rx=6)

    # 统一使用 ID1（你所有舵机都是 ID1 即可）
    sid = 1

    servo1.set_torque(sid, TORQUE_DAMPING)
    servo2.set_torque(sid, TORQUE_DAMPING)
    servo3.set_torque(sid, TORQUE_DAMPING)
    servo4.set_torque(sid, TORQUE_DAMPING)
    time.sleep_ms(200)

    # ========== 初始化：全部锁定 ==========
    servo1.set_torque(sid, TORQUE_LOCKED)
    servo2.move_angle(sid,-102.4,500)
    servo2.set_torque(sid, TORQUE_LOCKED)
    servo3.set_torque(sid, TORQUE_LOCKED)
    servo4.set_torque(sid, TORQUE_LOCKED)
    time.sleep_ms(200)

    # ========== 2 号、3 号：锁定不动 ==========
    print("\n✅ 2号、3号舵机已锁定，保持不动")
    
    # ========== 1 号：40° → 18° 不动 ==========
    print("\n✅ 1号舵机：40° → 18°")
    servo1.move_angle(sid, -40, 600)
    time.sleep_ms(800)
    servo1.move_angle(sid, -15, 600)
    time.sleep_ms(800)

    # ========== 4 号：70° → 0° → 停10秒 → 归位 70° ==========
    print("\n✅ 4号舵机：69° → 0°")
    servo4.move_angle(sid, 69, 800)
    time.sleep_ms(800)
    servo4.move_angle(sid, -10, 1600)
    time.sleep_ms(800)

    print("⏰ 4号舵机停留 10 秒...")
    time.sleep(10)

    print("🔄 4号舵机归位 69°")
    servo4.move_angle(sid, 69, 1500)
    time.sleep_ms(1000)

    # ========== 实时显示 4 路角度 ==========
    print("\n--- 所有动作完成，开始实时监控角度 ---\n")
    while True:
        a1 = servo1.read_angle(sid)
        a2 = servo2.read_angle(sid)
        a3 = servo3.read_angle(sid)
        a4 = servo4.read_angle(sid)

        print(f"📌 1号:{a1:.1f}°  2号:{a2:.1f}°  3号:{a3:.1f}°  4号:{a4:.1f}°")
        time.sleep_ms(800)

# ==================================================================================
        # 转动
# # ==================================================================================
# def main():
#     print("=== 高德诚舵机控制器 ESP32-P4 ===")
    
#     # 初始化舵机控制
#     servo1 = GdcServo(uart_num=1, tx=4, rx=3)
#     servo2 = GdcServo(uart_num=2, tx=2, rx=1)
#     servo3 = GdcServo(uart_num=3, tx=5, rx=8)
#     servo4 = GdcServo(uart_num=4, tx=7, rx=6)

#     # 1. 扫描舵机
#     found = servo1.scan(1, 20)
#     if found:
#         print("在线舵机ID:", found)
#         sid = found[0]  # 使用第一个在线舵机
#     else:
#         print("未找到舵机，继续扫描...")
#         time.sleep_ms(500)

#     servo1.set_torque(sid, TORQUE_LOCKED)
    
#     time.sleep_ms(500)
#     while True:
#         # ========== 舵机 0° ↔ 90° 来回转动 ==========
#         # 锁定扭矩
#         try:
#             # 转到 90度
#             # print(f"ID {sid} → 69°")
#             # servo1.move_angle(sid, 69, 1000)
#             # time.sleep_ms(5000)  # 等待到位

#             # 转到 0度
#             print(f"ID {sid} → 20°")
#             servo1.move_angle(sid, 0, 1000)
#             time.sleep_ms(5000)  # 等待到位

#         except Exception as e:
#             print("通信异常:", e)
#             time.sleep_ms(500)


    # print(f"ID {sid} → 20°")
    # servo3.move_angle(sid, -50, 1000)
    # time.sleep_ms(5000)  # 等待到位

    #         # 转到 0度
    # print(f"ID {sid} → -20°")
    # servo3.move_angle(sid, -10, 1000)
    # time.sleep_ms(5000)  # 等待到位


# ==================================================================================
    # 查看角度
    # 初始
    # 📌 舵机[1]角度：1.8 °
    # 📌 舵机[2]角度：-102.4 °
    # 📌 舵机[3]角度：-55.4 °
    # 📌 舵机[4]角度：69.1 °
# ==================================================================================
# def main():
#     print("=== 高德诚舵机控制器 ESP32-P4 ===")
    
#     # 想改就直接改数字！
#     servo1 = GdcServo(uart_num=1, tx=4, rx=3)
#     servo2 = GdcServo(uart_num=2, tx=2, rx=1)
#     servo3 = GdcServo(uart_num=3, tx=5, rx=8)
#     servo4 = GdcServo(uart_num=4, tx=7, rx=6)

#     time.sleep_ms(2000)

#     # 1. 循环扫描在线舵机
#     found1 = servo1.scan(1, 20)
#     found2 = servo2.scan(1, 20)
#     found3 = servo3.scan(1, 20)
#     found4 = servo4.scan(1, 20)

#     # if not found:
#     #     print("未找到舵机，继续扫描...")
#     #     time.sleep_ms(500)
#     #     continue

#     # 2. 打印在线ID
#     print("在线舵机ID1:", found1)
#     print("在线舵机ID2:", found2)
#     print("在线舵机ID3:", found3)
#     print("在线舵机ID4:", found4)

#     sid1 = found1[0]  # 使用第一个在线舵机
#     sid2 = found2[0]  # 使用第一个在线舵机
#     sid3 = found3[0]  # 使用第一个在线舵机
#     sid4 = found4[0]  # 使用第一个在线舵机


#     # 3. 锁定舵机
    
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

#     # 4. 循环实时读取当前角度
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

        # print("======================================================

        # print("===================  NEW  ============================")

        # print("在设置为0度")
        # servo4.move_angle(sid4,-90,500)
        # time.sleep_ms(1000) 

        # angle2 = servo4.read_angle(sid4)  # 读取角度
        # if angle2 is not None:
        #     print(f"📌 舵机[4]角度：{angle:.1f} °")


"""
    设置舵机的id

"""
# def main():

#     servo1 = GdcServo(uart_num=1, tx=4, rx=3)
#     servo2 = GdcServo(uart_num=2, tx=2, rx=1)
#     servo3 = GdcServo(uart_num=3, tx=5, rx=8)
#     servo4 = GdcServo(uart_num=4, tx=7, rx=6)

#     servo3.set_id(2,1)
    
#     found = servo3.scan(1, 20)
#     time.sleep_ms(1500)

#     servo3.save_params()


#     while True:
#         if found:
#             print("在线舵机ID:", found)
#             time.sleep_ms(1500)

#         else:
#             print("未找到舵机，继续扫描...")
#             time.sleep_ms(500)


# 运行
if __name__ == "__main__":
    main()
