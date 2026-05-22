"""
demo/colors.py

RGB565 标准颜色定义
适用于 ST7735 / ILI9341 等 SPI 显示屏
导入：
    from demo.colors import *
"""

# 基础纯色
BLACK   = 0x0000    # 黑色
BLUE    = 0x001F    # 蓝色
RED     = 0xF800    # 红色
GREEN   = 0x07E0    # 绿色
CYAN    = 0x07FF    # 青色
MAGENTA = 0xF81F    # 品红
YELLOW  = 0xFFE0    # 黄色
WHITE   = 0xFFFF    # 白色

# 扩展常用色
GRAY        = 0x7BEF      # 灰色
DARK_GRAY   = 0x39E7      # 深灰
LIGHT_GRAY  = 0xBDF7      # 浅灰

PINK        = 0xFC1F      # 粉色
ORANGE      = 0xFD20      # 橙色
PURPLE      = 0x801F      # 紫色
BROWN       = 0x9B24      # 棕色

LIGHT_BLUE  = 0x7CFF      # 浅蓝
DARK_BLUE   = 0x0011      # 深蓝
LIGHT_GREEN = 0x7FE0      # 浅绿
DARK_GREEN  = 0x03E0      # 深绿
