"""
demo/ac04_st7789.py

ST7789 TFT电子屏幕 测试 
ESP32 MicroPython 版本

硬件连接:
   - TFT_DC    # Data/Command 控制引脚
   - TFT_RST   # Reset 引脚 
   - TFT_MOSI  # SPI MOSI 接屏幕的 sda
   - TFT_SCLK  # SPI SCK 接 scl
   - TFT_CS    # Chip Select (片选) ，硬件没有，传 -1

"""
from machine import Pin
import time

# ==================== ST7789 命令定义（与C++ 完全一致） ====================
# 空操作指令
ST7789_NOP     = 0x00
# 软件复位指令
ST7789_SWRESET = 0x01
# 读取显示ID
ST7789_RDDID   = 0x04
# 读取显示状态
ST7789_RDDST   = 0x09

# 进入睡眠模式
ST7789_SLPIN   = 0x10
# 退出睡眠模式
ST7789_SLPOUT  = 0x11
# 部分显示模式开启
ST7789_PTLON   = 0x12
# 正常显示模式开启
ST7789_NORON   = 0x13

# 关闭显示反转
ST7789_INVOFF  = 0x20
# 开启显示反转
ST7789_INVON   = 0x21
# 关闭显示
ST7789_DISPOFF = 0x28
# 开启显示
ST7789_DISPON  = 0x29
# 设置列地址
ST7789_CASET   = 0x2A
# 设置行地址
ST7789_RASET   = 0x2B
# 写入显存数据
ST7789_RAMWR   = 0x2C
# 读取显存数据
ST7789_RAMRD   = 0x2E

# 设置部分显示区域
ST7789_PTLAR   = 0x30
# 设置颜色模式
ST7789_COLMOD  = 0x3A
# 设置内存数据访问控制（方向/颜色顺序）
ST7789_MADCTL  = 0x36

# MADCTL寄存器控制位：行地址上下翻转
ST7789_MADCTL_MY  = 0x80
# 列地址左右翻转
ST7789_MADCTL_MX  = 0x40
# 行/列地址交换
ST7789_MADCTL_MV  = 0x20
# 垂直刷新顺序
ST7789_MADCTL_ML  = 0x10
# RGB颜色顺序
ST7789_MADCTL_RGB = 0x00

# 读取ID寄存器
ST7789_RDID1   = 0xDA
ST7789_RDID2   = 0xDB
ST7789_RDID3   = 0xDC
ST7789_RDID4   = 0xDD

# ==================== 屏幕参数 ====================
# 屏幕宽度240
ST7789_TFTWIDTH_240  = 240
# 屏幕高度240
ST7789_TFTHEIGHT_240 = 240
# X轴起始偏移
ST7789_240x240_XSTART = 0
# Y轴起始偏移
ST7789_240x240_YSTART = 0
# 命令延时标志位
ST_CMD_DELAY   = 0x80

# ==================== 颜色定义（RGB565格式） ====================
BLACK   = 0x0000    # 黑色
BLUE    = 0x001F    # 蓝色
RED     = 0xF800    # 红色
GREEN   = 0x07E0    # 绿色
CYAN    = 0x07FF    # 青色
MAGENTA = 0xF81F    # 品红
YELLOW  = 0xFFE0    # 黄色
WHITE   = 0xFFFF    # 白色

# ==================== 驱动类（100% 对齐 C++） ====================
class ST7789:
    # 构造函数：仅保存引脚编号，不执行硬件初始化
    def __init__(self, dc, rst, sid, sclk, cs=-1):
        self._dc_pin = dc      # 命令/数据选择引脚
        self._rst_pin = rst    # 复位引脚
        self._sid_pin = sid    # SPI数据引脚
        self._sclk_pin = sclk  # SPI时钟引脚
        self._cs_pin = cs      # 片选引脚（可选）

        # 硬件Pin对象，初始化时赋值
        self.dc = None
        self.rst = None
        self.sid = None
        self.sclk = None
        self.cs = None

        # 显示偏移与尺寸参数
        self._ystart = 0       # Y轴起始偏移
        self._xstart = 0       # X轴起始偏移
        self._colstart = 0     # 列起始偏移
        self._rowstart = 0     # 行起始偏移
        self.width = ST7789_TFTWIDTH_240   # 屏幕宽度
        self.height = ST7789_TFTHEIGHT_240 # 屏幕高度
        self.rotation = 2      # 默认旋转方向

    # ==================== 软件SPI 单字节写入（模拟时序） ====================
    def spiwrite(self, c):
        # 逐位发送数据，时钟先低后高，高位先行
        for _ in range(8):
            self.sclk.value(0)  # 时钟拉低
            # 判断当前位是否为1，设置数据引脚电平
            if c & 0x80:
                self.sid.value(1)
            else:
                self.sid.value(0)
            self.sclk.value(1)  # 时钟拉高，数据锁存
            c <<= 1             # 数据左移一位

    # ==================== CS / DC 引脚电平控制 ====================
    def cs_high(self):
        # 片选拉高：取消选中屏幕
        if self._cs_pin != -1:
            self.cs.value(1)

    def cs_low(self):
        # 片选拉低：选中屏幕
        if self._cs_pin != -1:
            self.cs.value(0)

    def dc_high(self):
        # DC拉高：后续传输数据
        self.dc.value(1)

    def dc_low(self):
        # DC拉低：后续传输命令
        self.dc.value(0)

    # ==================== 写命令 / 写数据（标准时序） ====================
    def writecommand(self, c):
        self.dc_low()     # DC低：命令模式
        self.cs_low()     # 选中屏幕
        self.spiwrite(c)  # 写入命令字节
        self.cs_high()    # 取消选中

    def writedata(self, d):
        self.dc_high()    # DC高：数据模式
        self.cs_low()     # 选中屏幕
        self.spiwrite(d)  # 写入数据字节
        self.cs_high()    # 取消选中

    # ==================== 【核心】通用初始化函数 ====================
    def common_init(self, cmd_list):
        # 1. 初始化显示偏移参数
        self._ystart = 0
        self._xstart = 0
        self._colstart = 0
        self._rowstart = 0

        # 2. 初始化DC引脚，默认高电平
        self.dc = Pin(self._dc_pin, Pin.OUT)
        self.dc_high()

        # 3. 初始化CS引脚（如果有定义）
        if self._cs_pin != -1:
            self.cs = Pin(self._cs_pin, Pin.OUT)

        # ==================== 软件 SPI 引脚初始化 ====================
        self.sclk = Pin(self._sclk_pin, Pin.OUT)
        self.sid = Pin(self._sid_pin, Pin.OUT)
        self.sclk.value(0)  # 时钟默认低电平
        self.sid.value(0)   # 数据默认低电平

        # ==================== 复位前拉低CS，选中屏幕 ====================
        self.cs_low()

        # ==================== 硬件复位时序（标准延时） ====================
        if self._rst_pin != -1:
            self.rst = Pin(self._rst_pin, Pin.OUT)
            self.rst.value(1)  # 复位引脚拉高
            time.sleep_ms(50)   # 延时稳定
            self.rst.value(0)  # 拉低复位
            time.sleep_ms(50)   # 保持复位
            self.rst.value(1)  # 释放复位
            time.sleep_ms(50)   # 等待芯片启动

        # ==================== 执行初始化命令序列 ====================
        if cmd_list is not None:
            self.display_init(cmd_list)

    # ==================== 解析并执行初始化命令列表 ====================
    def display_init(self, cmd_list):
        idx = 0  # 命令列表索引

        # 初始化SPI时序电平（必须添加，保证通信正常）
        self.dc_high()
        self.sclk.value(1)

        # 读取命令总数
        num_commands = cmd_list[idx]
        idx += 1

        # 循环执行所有命令
        while num_commands > 0:
            cmd = cmd_list[idx]  # 读取命令
            idx += 1
            self.writecommand(cmd)  # 发送命令

            num_args = cmd_list[idx]  # 读取参数个数+延时标志
            idx += 1
            ms = num_args & ST_CMD_DELAY  # 提取延时标志
            num_args &= ~ST_CMD_DELAY     # 提取纯参数个数

            # 循环写入所有参数
            while num_args > 0:
                data = cmd_list[idx]
                idx += 1
                self.writedata(data)
                num_args -= 1

            # 如果需要延时，执行延时
            if ms:
                delay_ms = cmd_list[idx]
                idx += 1
                if delay_ms == 255:
                    delay_ms = 500  # 255代表500ms延时
                time.sleep_ms(delay_ms)

            num_commands -= 1

    # ==================== 屏幕主初始化（对外调用） ====================
    def init(self):
        # 240x240分辨率初始化命令序列
        cmd_240x240 = [
            9,  # 共9条初始化命令
            ST7789_SWRESET, ST_CMD_DELAY, 150,  # 软件复位，延时150ms
            ST7789_SLPOUT, ST_CMD_DELAY, 255,   # 退出睡眠，延时500ms
            ST7789_COLMOD, 1 | ST_CMD_DELAY, 0x55, 10,  # 设置16位色模式，延时10ms
            ST7789_MADCTL, 1, 0x00,  # 设置显示方向
            # 设置列地址范围
            ST7789_CASET, 4,
            0x00, ST7789_240x240_XSTART,
            (240 + ST7789_240x240_XSTART) >> 8,
            (240 + ST7789_240x240_XSTART) & 0xFF,
            # 设置行地址范围
            ST7789_RASET, 4,
            0x00, ST7789_240x240_YSTART,
            (240 + ST7789_240x240_YSTART) >> 8,
            (240 + ST7789_240x240_YSTART) & 0xFF,
            ST7789_INVON, ST_CMD_DELAY, 10,  # 开启反转，延时10ms
            ST7789_NORON, ST_CMD_DELAY, 10,  # 开启正常显示，延时10ms
            ST7789_DISPON, ST_CMD_DELAY, 255 # 开启屏幕显示，延时500ms
        ]

        # 先执行基础硬件初始化
        self.common_init(None)

        # 设置屏幕尺寸与偏移
        self._colstart = ST7789_240x240_XSTART
        self._rowstart = ST7789_240x240_YSTART
        self.width = 240
        self.height = 240

        # 执行初始化命令
        self.display_init(cmd_240x240)
        self.set_rotation(2)  # 设置默认旋转方向

    # ==================== 设置显示坐标窗口（绘图核心） ====================
    def set_addr_window(self, x0, y0, x1, y1):
        # 计算带偏移的坐标
        x_start = x0 + self._xstart
        x_end = x1 + self._xstart
        y_start = y0 + self._ystart
        y_end = y1 + self._ystart

        # 设置列地址
        self.writecommand(ST7789_CASET)
        self.writedata(x_start >> 8)
        self.writedata(x_start & 0xFF)
        self.writedata(x_end >> 8)
        self.writedata(x_end & 0xFF)

        # 设置行地址
        self.writecommand(ST7789_RASET)
        self.writedata(y_start >> 8)
        self.writedata(y_start & 0xFF)
        self.writedata(y_end >> 8)
        self.writedata(y_end & 0xFF)

        # 进入显存写入模式
        self.writecommand(ST7789_RAMWR)

    # ==================== 设置屏幕旋转方向 ====================
    def set_rotation(self, r):
        self.writecommand(ST7789_MADCTL)
        self.rotation = r % 4  # 取模保证0-3范围
        # 0度：正常方向
        if self.rotation == 0:
            self.writedata(ST7789_MADCTL_MX | ST7789_MADCTL_MY | ST7789_MADCTL_RGB)
            self._xstart = self._colstart
            self._ystart = self._rowstart
        # 90度旋转
        elif self.rotation == 1:
            self.writedata(ST7789_MADCTL_MY | ST7789_MADCTL_MV | ST7789_MADCTL_RGB)
            self._ystart = self._colstart
            self._xstart = self._rowstart
        # 180度旋转
        elif self.rotation == 2:
            self.writedata(ST7789_MADCTL_RGB)
            self._xstart = self._colstart
            self._ystart = self._rowstart
        # 270度旋转
        elif self.rotation == 3:
            self.writedata(ST7789_MADCTL_MX | ST7789_MADCTL_MV | ST7789_MADCTL_RGB)
            self._ystart = self._colstart
            self._xstart = self._rowstart

    # ==================== 绘图函数 ====================
    # 写入单个像素颜色（16位）
    def push_color(self, color):
        self.dc_high()
        self.cs_low()
        self.spiwrite(color >> 8)    # 写入高8位
        self.spiwrite(color & 0xFF)  # 写入低8位
        self.cs_high()

    # 画单个像素点
    def draw_pixel(self, x, y, color):
        # 坐标越界直接返回
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return
        self.set_addr_window(x, y, x + 1, y + 1)
        self.push_color(color)

    # 快速画竖直线
    def draw_fast_vline(self, x, y, h, color):
        if x >= self.width or y >= self.height:
            return
        # 防止超出屏幕
        if y + h - 1 >= self.height:
            h = self.height - y
        self.set_addr_window(x, y, x, y + h - 1)
        hi = color >> 8
        lo = color & 0xFF
        self.dc_high()
        self.cs_low()
        # 循环写入像素
        for _ in range(h):
            self.spiwrite(hi)
            self.spiwrite(lo)
        self.cs_high()

    # 快速画水平线
    def draw_fast_hline(self, x, y, w, color):
        if x >= self.width or y >= self.height:
            return
        # 防止超出屏幕
        if x + w - 1 >= self.width:
            w = self.width - x
        self.set_addr_window(x, y, x + w - 1, y)
        hi = color >> 8
        lo = color & 0xFF
        self.dc_high()
        self.cs_low()
        # 循环写入像素
        for _ in range(w):
            self.spiwrite(hi)
            self.spiwrite(lo)
        self.cs_high()

    # 填充矩形
    def fill_rect(self, x, y, w, h, color):
        if x >= self.width or y >= self.height:
            return
        # 边界限制
        if x + w - 1 >= self.width:
            w = self.width - x
        if y + h - 1 >= self.height:
            h = self.height - y
        self.set_addr_window(x, y, x + w - 1, y + h - 1)
        hi = color >> 8
        lo = color & 0xFF
        self.dc_high()
        self.cs_low()
        # 双重循环填充所有像素
        for _ in range(h):
            for __ in range(w):
                self.spiwrite(hi)
                self.spiwrite(lo)
        self.cs_high()

    # 全屏填充
    def fill_screen(self, color):
        self.fill_rect(0, 0, self.width, self.height, color)

    # 设置显示反转
    def invert_display(self, i):
        if i:
            self.writecommand(ST7789_INVON)
        else:
            self.writecommand(ST7789_INVOFF)

    # 静态方法：RGB888转RGB565颜色格式
    @staticmethod
    def color565(r, g, b):
        return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)



def main():
# ==================== 1. 定义引脚 (请根据你的接线修改这里) ====================
    # 假设接线 (ESP32 示例):
    TFT_DC    = 23  # Data/Command 控制引脚
    TFT_RST   = 22  # Reset 引脚 (可以接 -1 如果是硬连接)
    TFT_MOSI  = 21  # SPI MOSI (接屏幕的 SID 或 DIN)
    TFT_SCLK  = 20  # SPI SCK
    TFT_CS    = -1   # Chip Select (片选)

    print("初始化屏幕...")
    
    # ==================== 2. 创建屏幕实例 ====================
    # 参数顺序: dc, rst, sid, sclk, cs
    # 如果没有 CS 引脚，可以传 -1
    tft = ST7789(TFT_DC, TFT_RST, TFT_MOSI, TFT_SCLK, TFT_CS)
    
    # ==================== 3. 初始化屏幕 ====================
    tft.init()
    print("屏幕初始化完成")
    
    # ==================== 4. 开机测试动画 ====================
    # 1. 延时一下，看初始化是否卡死
    time.sleep(0.5)
    
    # 2. 测试 1: 全屏红色 (保持 1秒)
    print("测试：红色")
    tft.fill_screen(RED)
    time.sleep(1)
    
    # 3. 测试 2: 全屏绿色 (保持 1秒)
    print("测试：绿色")
    tft.fill_screen(GREEN)
    time.sleep(1)
    
    # 4. 测试 3: 全屏蓝色 (保持 1秒)
    print("测试：蓝色")
    tft.fill_screen(BLUE)
    time.sleep(1)

    
    # 5. 测试 4: 画矩形和线条
    print("测试：几何图形")
    tft.fill_screen(BLACK)
    
    # 画一个黄色的边框
    tft.draw_fast_hline(0, 0, 240, YELLOW)          # 顶部
    tft.draw_fast_hline(0, 239, 240, YELLOW)        # 底部
    tft.draw_fast_vline(0, 0, 240, YELLOW)          # 左侧
    tft.draw_fast_vline(239, 0, 240, YELLOW)        # 右侧
    
    # 画一个红色的十字
    tft.draw_fast_hline(120, 0, 240, RED)           # 水平中线
    tft.draw_fast_vline(0, 120, 240, RED)           # 垂直中线
    
    time.sleep(2)
    
    # 7. 最终状态：显示白色，准备进入主循环
    tft.fill_screen(WHITE)


# 运行
# if __name__ == "__main__":
#     main()
