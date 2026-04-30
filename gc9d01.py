from machine import Pin, SPI
import time

# 屏幕尺寸
WIDTH = 160
HEIGHT = 160

# ==================== GC9D01 初始化命令序列（已全部转成 bytes！） ====================
GC9D01_INIT_SEQUENCE = [
    [0xFE, b"", None],
    [0xEF, b"", None],
    [0x80, b"\xFF", None],
    [0x81, b"\xFF", None],
    [0x82, b"\xFF", None],
    [0x83, b"\xFF", None],
    [0x84, b"\xFF", None],
    [0x85, b"\xFF", None],
    [0x86, b"\xFF", None],
    [0x87, b"\xFF", None],
    [0x88, b"\xFF", None],
    [0x89, b"\xFF", None],
    [0x8A, b"\xFF", None],
    [0x8B, b"\xFF", None],
    [0x8C, b"\xFF", None],
    [0x8D, b"\xFF", None],
    [0x8E, b"\xFF", None],
    [0x8F, b"\xFF", None],
    [0x3A, b"\x55", None],
    [0xEC, b"\x01", None],
    [0x74, b"\x02\x0E\x00\x00\x00\x00\x00", None],
    [0x98, b"\x3E", None],
    [0x99, b"\x3E", None],
    [0xB5, b"\x0D\x0D", None],
    [0x60, b"\x38\x0F\x79\x67", None],
    [0x61, b"\x38\x11\x79\x67", None],
    [0x64, b"\x38\x17\x71\x5F\x79\x67", None],
    [0x65, b"\x38\x13\x71\x5B\x79\x67", None],
    [0x6A, b"\x00\x00", None],
    [0x6C, b"\x22\x02\x22\x02\x22\x22\x50", None],
    [0x6E, b"\x03\x03\x01\x01\x00\x00\x0F\x0F\x0D\x0D\x0B\x0B\x09\x09\x00\x00\x00\x00\x0A\x0A\x0C\x0C\x0E\x0E\x10\x10\x00\x00\x02\x02\x04\x04", None],
    [0xBF, b"\x01", None],
    [0xF9, b"\x40", None],
    [0x9B, b"\x3B", None],
    [0x93, b"\x33\x7F\x00", None],
    [0x7E, b"\x30", None],
    [0x70, b"\x0D\x02\x08\x0D\x02\x08", None],
    [0x71, b"\x0D\x02\x08", None],
    [0x91, b"\x0E\x09", None],
    [0xC3, b"\x18", None],
    [0xC4, b"\x18", None],
    [0xC9, b"\x3C", None],
    [0xF0, b"\x13\x15\x04\x05\x01\x38", None],
    [0xF2, b"\x13\x15\x04\x05\x01\x34", None],
    [0xF1, b"\x4B\xB8\x7B\x34\x35\xEF", None],
    [0xF3, b"\x47\xB4\x72\x34\x35\xDA", None],
    [0x36, b"\x00", None],
    [0xB4, b"\x00\x00", None],
    [0x34, b"", None],
    [0x11, b"", 120],
    [0x21, b"", None],
    [0x29, b"", None],
]

class Gc9d01:
    def __init__(self, spi, cs_pin_num, dc_pin_num):
        self._spi = spi
        self._cs = Pin(cs_pin_num, Pin.OUT, value=1)
        self._dc = Pin(dc_pin_num, Pin.OUT, value=1)
        self.buffer = bytearray(WIDTH * HEIGHT * 2)

    def cs_high(self):
        self._cs.value(1)

    def cs_low(self):
        self._cs.value(0)

    def dc_high(self):
        self._dc.value(1)

    def dc_low(self):
        self._dc.value(0)

    def send_cmd_data(self, cmd, data):
        try:
            self.cs_low()
            self.dc_low()
            self._spi.write(bytes([cmd]))
            if data and len(data) > 0:
                self.dc_high()
                self._spi.write(data)

        except Exception as e:
            self.cs_high()
            raise RuntimeError(f"LCD SPI 发送失败: {e}")

        finally:
            self.cs_high()

    def cmd(self, c):
        self.send_cmd_data(c, b"")

    def data(self, d):
        if not d:
            return
        try:
            self.cs_low()
            self.dc_high()
            self._spi.write(d)
        finally:
            self.cs_high()

    def run_command_sequence(self, sequence):
        for cmd_info in sequence:
            cmd = cmd_info[0]
            data = cmd_info[1]
            delay_ms = cmd_info[2] if len(cmd_info) > 2 else None
            self.send_cmd_data(cmd, data)
            if delay_ms:
                time.sleep_ms(delay_ms)

    def init(self):
        self.cmd(0x01)
        time.sleep_ms(150)
        self.run_command_sequence(GC9D01_INIT_SEQUENCE)
        time.sleep_ms(200)

    def set_window(self, x0, y0, x1, y1):
        self.send_cmd_data(0x2A, bytes([(x0>>8)&0xFF, x0&0xFF, (x1>>8)&0xFF, x1&0xFF]))
        self.send_cmd_data(0x2B, bytes([(y0>>8)&0xFF, y0&0xFF, (y1>>8)&0xFF, y1&0xFF]))
        self.send_cmd_data(0x2C, b"")

    # def fill_screen(self, color):
    #     hi = (color >> 8) & 0xFF
    #     lo = color & 0xFF
    #     row_bytes = WIDTH * 2
    #     for i in range(0, row_bytes, 2):
    #         self.buffer[i] = hi
    #         self.buffer[i+1] = lo
        
    #     # 片选拉低
    #     self.cs_low()

    #     self.set_window(0, 0, WIDTH-1, HEIGHT-1)
    #     self.dc_high()
    #     for _ in range(HEIGHT):
    #         self._spi.write(self.buffer[:row_bytes])
    #     self.cs_high()
    def fill_screen(self, color):
        # 1. 拆分 RGB565 颜色高低字节（和 Rust 完全一致）
        hi = (color >> 8) & 0xFF
        lo = color & 0xFF

        # 2. 计算一行字节数
        row_bytes = WIDTH * 2

        # 3. 填充行缓冲
        for i in range(0, row_bytes, 2):
            self.buffer[i] = hi
            self.buffer[i + 1] = lo

        # 4. CS 拉低（开始传输）
        self.cs_low()

        try:
            # ================================
            # 【命令 0x2A = 设置列地址】完全对应 Rust
            # ================================
            self.dc_low()  # 命令模式
            self._spi.write(b'\x2A')

            self.dc_high() # 数据模式
            self._spi.write(b'\x00\x00')  # 起始列 0
            self._spi.write(bytes([(WIDTH - 1) >> 8, (WIDTH - 1) & 0xFF]))  # 结束列

            # ================================
            # 【命令 0x2B = 设置行地址】完全对应 Rust
            # ================================
            self.dc_low()
            self._spi.write(b'\x2B')

            self.dc_high()
            self._spi.write(b'\x00\x00')  # 起始行 0
            self._spi.write(bytes([(HEIGHT - 1) >> 8, (HEIGHT - 1) & 0xFF]))  # 结束行

            # ================================
            # 【命令 0x2C = 写入像素数据】完全对应 Rust
            # ================================
            self.dc_low()
            self._spi.write(b'\x2C')

            # ================================
            # 逐行发送数据（Rust 原版逻辑）
            # ================================
            self.dc_high()
            for _ in range(HEIGHT):
                self._spi.write(self.buffer[:row_bytes])

        finally:
            # 无论如何必须拉高 CS
            self.cs_high()

    def fill_rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return

        # 完全对应 Rust 的坐标裁剪逻辑
        x0 = max(0, min(x, WIDTH - 1))
        y0 = max(0, min(y, HEIGHT - 1))
        x1 = max(0, min(x + w - 1, WIDTH - 1))
        y1 = max(0, min(y + h - 1, HEIGHT - 1))

        # 区域无效直接返回
        if x0 > x1 or y0 > y1:
            return

        self.set_window(x0, y0, x1, y1)

        hi = (color >> 8) & 0xFF
        lo = color & 0xFF
        row_bytes = (x1 - x0 + 1) * 2

        # 填充行缓冲
        for i in range(0, row_bytes, 2):
            self.buffer[i] = hi
            self.buffer[i + 1] = lo

        self.dc_high()

        for _ in range(y1 - y0 + 1):
            self._spi.write(self.buffer[:row_bytes])


    def width(self):
        return WIDTH

    def height(self):
        return HEIGHT

# ==================== MAIN ====================
def main():
    time.sleep(1)
    print("开启 右眼 背光 GPIO6 ...")
    # bl_R = Pin(6, Pin.OUT, value=1)
    print("开启 左眼 背光 GPIO7 ...")
    bl_L = Pin(7, Pin.OUT, value=1)
    time.sleep_ms(100)

    SPI_SCK_PIN = 9
    SPI_MOSI_PIN = 8
    LCD_CS_PIN_L = 15
    LCD_CS_PIN_R = 16
    LCD_DC_PIN = 1

    spi = SPI(
        1,
        baudrate=10_000_000,
        polarity=0,
        phase=0,
        sck=Pin(SPI_SCK_PIN),
        mosi=Pin(SPI_MOSI_PIN),
    )

    print("正在初始化屏幕...")
    lcd1 = Gc9d01(spi, LCD_CS_PIN_L, LCD_DC_PIN)
    lcd2 = Gc9d01(spi, LCD_CS_PIN_R, LCD_DC_PIN)

    lcd1.init()
    lcd2.init()

    print("屏幕填充颜色...")
    lcd1.fill_screen(0x001F)
    lcd2.fill_screen(0x001F)
    time.sleep_ms(500)

    lcd1.fill_screen(0xF800)
    lcd2.fill_screen(0xF800)
    time.sleep_ms(500)

    lcd1.fill_screen(0x07E0)
    lcd2.fill_screen(0x07E0)
    time.sleep_ms(500)

    lcd1.fill_screen(0xFFFF)
    lcd2.fill_screen(0xFFFF)

    print("屏幕初始化完成！")

if __name__ == "__main__":
    main()

    # ==================== 3. 初始化串口（与 P4 通讯） ====================
    # uart = UART(1, baudrate=115200, tx=Pin(UART_TX_PIN), rx=Pin(UART_RX_PIN))

    # print("串口已启动，波特率 115200")
    # print("等待 P4 数据...")

    # # ==================== 4. 主循环：串口通讯 + 屏幕控制 ====================
    # while True:
    #     # 如果收到 P4 发来的数据
    #     if uart.any():
    #         data = uart.read().decode().strip()
    #         print("收到 P4 数据：", data)

    #         # 根据指令改屏幕颜色
    #         if "red" in data:
    #             lcd.fill_screen(0xF800)
    #             uart.write("S3: 已变红色\n")

    #         elif "green" in data:
    #             lcd.fill_screen(0x07E0)
    #             uart.write("S3: 已变绿色\n")

    #         elif "blue" in data:
    #             lcd.fill_screen(0x001F)
    #             uart.write("S3: 已变蓝色\n")

    #         elif "white" in data:
    #             lcd.fill_screen(0xFFFF)
    #             uart.write("S3: 已变白色\n")

    #     time.sleep_ms(10)
