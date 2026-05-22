# import serial
# import time
# import os
# import json
# import glob

# # ===================== 扫描并列出所有串口 =====================
# def list_serial_ports():
#     ports = glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*')
#     return ports

# # 让用户手动选择串口
# def select_serial_port():
#     ports = list_serial_ports()
#     if not ports:
#         print("❌ 未找到任何串口设备")
#         exit()

#     print("🔍 找到可用串口：")
#     for i, p in enumerate(ports):
#         print(f"  [{i}] {p}")

#     while True:
#         try:
#             idx = int(input("\n请输入要使用的串口号 [0]：") or 0)
#             if 0 <= idx < len(ports):
#                 return ports[idx]
#         except:
#             pass
#         print("❌ 输入无效，请重试")

# # ===================== 选择串口 =====================
# SERIAL_PORT = select_serial_port()
# BAUD_RATE = 115200
# print(f"✅ 已选择串口: {SERIAL_PORT}")
# time.sleep(0.5)

# # 清屏
# def clear():
#     os.system('clear')

# # 标题
# def show_title():
#     print("\033[1;36m")
#     print("==============================================")
#     print("          📟 传感器实时仪表盘                  ")
#     print("==============================================")
#     print("\033[0m")

# # 打开串口
# try:
#     ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
# except:
#     print("❌ 串口打开失败")
#     exit()

# clear()
# show_title()

# # ===================== 主循环 =====================
# while True:
#     try:
#         line = ser.readline().decode('utf-8').strip()
#         if not line or not line.startswith("{"):
#             continue

#         # 解析 JSON
#         d = json.loads(line)

#         tof = d.get("tof_dist", 0)
#         temp = d.get("amb_temp", 0)
#         humi = d.get("humidity", 0)
#         obj = d.get("obj_temp", 0)
#         volt = d.get("voltage", 0)

#         # 刷新显示
#         clear()
#         show_title()

#         print(f"\033[1;32m📏 激光测距 : {tof:4.0f} mm\033[0m")
#         print(f"\033[1;33m🌡 环境温度 : {temp:5.2f} °C\033[0m")
#         print(f"\033[1;34m💧 相对湿度 : {humi:5.2f} %%RH\033[0m")
#         print(f"\033[1;35m🔥 物体温度 : {obj:5.2f} °C\033[0m")
#         print(f"\033[1;36m⚡ 压力电压 : {volt:5.2f} V\033[0m")

#         print("\033[1;37m==================================================")
#         print(f"🕒 更新：{time.strftime('%H:%M:%S')}")

#     except Exception as e:
#         pass


import serial
import json
import time
import glob
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading
import webbrowser

# --------------------- 自动找串口 ---------------------
def get_port():
    ports = glob.glob('/dev/ttyACM*') + glob.glob('/dev/ttyUSB*')
    return ports[0] if ports else None

port = get_port()
if not port:
    print("❌ 未找到串口")
    exit()

print(f"✅ 使用串口: {port}")
ser = serial.Serial(port, 921600, timeout=0.1)

# --------------------- 全局数据 ---------------------
latest_data = {
    "tof_dist": 0,
    "amb_temp": 0,
    "humidity": 0,
    "obj_temp": 0,
    "voltage": 0
}

# --------------------- 串口读取线程 ---------------------
def serial_task():
    global latest_data
    while True:
        try:
            line = ser.readline().decode('utf-8').strip()
            if line and line.startswith("{"):
                d = json.loads(line)
                latest_data = d
                # 实时保存文件
                with open("data.json", "w", encoding="utf-8") as f:
                    json.dump(d, f, ensure_ascii=False)
        except:
            pass
        time.sleep(0.05)

# --------------------- 提供数据接口 ---------------------
class MyHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/data":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(latest_data).encode())
            return
        return super().do_GET()

# --------------------- 启动服务 ---------------------
def start_server():
    server = HTTPServer(('0.0.0.0', 8080), MyHandler)
    print("🌐 网页仪表盘: http://localhost:8080/dashboard.html")
    server.serve_forever()

# --------------------- 启动 ---------------------
if __name__ == "__main__":
    # 串口线程
    t1 = threading.Thread(target=serial_task, daemon=True)
    t1.start()

    # WEB服务线程
    t2 = threading.Thread(target=start_server, daemon=True)
    t2.start()

    # 自动打开浏览器
    webbrowser.open("http://localhost:8080/dashboard.html")

    print("🚀 服务已启动，实时显示数据...")
    while True:
        time.sleep(1)