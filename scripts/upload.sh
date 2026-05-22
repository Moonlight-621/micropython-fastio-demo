#!/usr/bin/env bash

echo "=============================="
echo "  🔍 自动检测串口..."
echo "=============================="

# 自动找第一个可用串口
PORT=$(ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null | head -n 1)

if [ -z "$PORT" ]; then
    echo "❌ 未找到串口设备"
    exit 1
fi

echo "✅ 自动选择串口: $PORT"
echo ""

echo "=============================="
echo "  📤 自动上传文件"
echo "=============================="

# 创建目录
mpremote connect "$PORT" mkdir :demo 2>/dev/null
echo "📁 demo 文件夹已确认"

# 上传 main.py
echo "🚀 上传 main.py ..."
mpremote connect "$PORT" cp main.py :

# 上传 demo 目录
echo "📂 上传 demo 文件夹..."
mpremote connect "$PORT" cp -r demo/ :

echo ""
echo "=============================="
echo "  ✅ 上传完成！"
echo "=============================="
