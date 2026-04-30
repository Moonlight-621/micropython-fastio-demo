#!/usr/bin/env bash

echo "=============================="
echo "  \：创建demo + 上传文件"
echo "=============================="

# 尝试创建 demo，已存在则忽略
mpremote mkdir :demo 2>/dev/null

echo "开发板 demo 文件夹已确认"

# 上传 main
echo "正在上传 main.py ..."
mpremote cp main.py :

# 上传 demo 全部
echo "正在上传 demo 文件夹..."
mpremote cp -r demo/ :

echo ""
echo "=============================="
echo "  上传完成！"
echo "=============================="
