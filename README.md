# MicroPython FastIO 流程教程

## 默认目标

- 默认板子：`ESP32_GENERIC_P4`
- 默认芯片：`esp32p4`
- 默认 Flash：`16MB`
- 默认 bootloader offset：`0x2000`
- 默认串口：`/dev/ttyACM0`
- 默认本地 MicroPython：`/tmp/micropython`
- 默认 fork：`https://github.com/vickyleu/micropython.git`
- 默认分支：`course/idf6-esp32s3`
- 默认 IDF：`/home/vickyleu/.espressif/esp-idf/v6.0`
- 上板入口：`main.py`


MICROPYTHON_ROOT=/home/zhangyue/mp/micropython \
IDF_PATH=/home/zhangyue/.espressif/esp-idf/v6.0 \
make prepare

## 1. 安装工具

```bash
/usr/bin/python3 -m pip install --user esptool mpremote
```

## 2. 准备环境

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make prepare
```

## 3. 编译 P4

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make build
```

## 4. 提取固件

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make firmware
```

生成文件：

- `firmware/bootloader.bin`
- `firmware/partition-table.bin`
- `firmware/micropython.bin`

## 5. 查串口

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make ports
```

## 6. 烧录 P4

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make flash PORT=/dev/ttyACM0
```

整片擦除：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make erase PORT=/dev/ttyACM0
make flash PORT=/dev/ttyACM0
```

## 7. 上传 `main.py`

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-main PORT=/dev/ttyACM0
```

上传其他脚本：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-script PORT=/dev/ttyACM0 SCRIPT_FILE=foo.py

#其他上传方法
mpremote cp led.py :led.py
mpremote cp demo/ac05_servo_test.py :demo/ac05_servo_test.py
mpremote cp demo/ss04_TOF_URAT.py :demo/ss04_TOF_URAT.py
mpremote cp demo/ss05_aht20.py :demo/ss05_aht20.py

mpremote cp main.py :main.py

#添加目录
mpremote mkdir :demo

#查看文件
import os
os.listdir('demo')

#删除文件
mpremote rm demo/st7789.py
```

## 8. 打开 REPL

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make repl PORT=/dev/ttyACM0
```

退出：`Ctrl+]`

## 9. 一键全流程

P4：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make pipeline PORT=/dev/ttyACM0
```

P4 + REPL：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make run PORT=/dev/ttyACM0
```

## 10. S3 兼容入口

编译 S3：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make build-s3
```

全流程 S3：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make pipeline-s3 PORT=/dev/ttyACM0
```

直接覆盖变量：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB make build
```

## 11. 直接用脚本

P4：

```bash
./scripts/fastio-workflow.sh prepare
./scripts/fastio-workflow.sh build
./scripts/fastio-workflow.sh firmware
./scripts/fastio-workflow.sh flash
./scripts/fastio-workflow.sh upload main.py
./scripts/fastio-workflow.sh repl
./scripts/fastio-workflow.sh pipeline
./scripts/fastio-workflow.sh run
```

S3：

```bash
BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB ./scripts/fastio-workflow.sh build
```

## 12. 常用变量

```bash
MICROPYTHON_ROOT=/tmp/micropython
MICROPYTHON_REPO=https://github.com/vickyleu/micropython.git
MICROPYTHON_BRANCH=course/idf6-esp32s3
IDF_PATH=/home/vickyleu/.espressif/esp-idf/v6.0
BOARD=ESP32_GENERIC_P4
FLASH_CHIP=esp32p4
FLASH_SIZE=16MB
PORT=/dev/ttyACM0
HOST_PYTHON=/usr/bin/python3
```

## 13. 当前已验证

- `make build` 默认已按 `ESP32_GENERIC_P4` 编译成功
- 产物：`/tmp/micropython/ports/esp32/build-ESP32_GENERIC_P4/micropython.bin`
- P4 当前编译后的真实烧录参数：
  - `--chip esp32p4`
  - `--flash-size 16MB`
  - `0x2000 bootloader.bin`
  - `0x8000 partition-table.bin`
  - `0x10000 micropython.bin`

## 14. 常见问题

`idf.py: command not found`

```bash
make prepare
```

`MICROPYTHON_ROOT` 不存在：脚本会自动 clone。

`mpremote` 或 `esptool` 缺失：

```bash
/usr/bin/python3 -m pip install --user esptool mpremote
```

找不到串口：

```bash
make ports
```
