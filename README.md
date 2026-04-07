# MicroPython FastIO 流程教程

## 默认约定

- 仓库目录：`/home/vickyleu/Developer/Github/micropython-fastio-demo`
- MicroPython fork：`https://github.com/vickyleu/micropython.git`
- 分支：`course/idf6-esp32s3`
- 本地源码目录：`/tmp/micropython`
- 开发板目标：`ESP32_GENERIC_S3`
- ESP-IDF：`/home/vickyleu/.espressif/esp-idf/v6.0`
- 默认串口：`/dev/ttyACM0`
- 唯一上板入口：`main.py`

## 先装工具

```bash
/usr/bin/python3 -m pip install --user esptool mpremote
```

## 1. 准备环境

脚本会自动做这些事：

- 如果 `/tmp/micropython` 不存在，自动 clone 你的 fork
- 自动使用分支 `course/idf6-esp32s3`
- 自动加载 `ESP-IDF 6.0`
- build 前自动执行 `submodules`

先执行一次：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make prepare
```

如果你的 MicroPython 或 IDF 不在默认位置，用环境变量覆盖：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
MICROPYTHON_ROOT=/your/micropython \
IDF_PATH=/your/esp-idf/v6.0 \
make prepare
```

## 2. 编译固件

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make build
```

如果要显式指定路径：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
MICROPYTHON_ROOT=/tmp/micropython \
IDF_PATH=/home/vickyleu/.espressif/esp-idf/v6.0 \
BOARD=ESP32_GENERIC_S3 \
make build
```

## 3. 提取固件到 `firmware/`

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make firmware
```

生成后目录里有：

- `firmware/bootloader.bin`
- `firmware/partition-table.bin`
- `firmware/micropython.bin`

## 4. 查串口

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make ports
```

常见结果：

- `/dev/ttyACM0`
- `/dev/ttyUSB0`

## 5. 烧录固件

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make flash PORT=/dev/ttyACM0
```

如果要先整片擦除：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make erase PORT=/dev/ttyACM0
make flash PORT=/dev/ttyACM0
```

## 6. 上传 `main.py`

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-main PORT=/dev/ttyACM0
```

上传其他脚本：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-script PORT=/dev/ttyACM0 SCRIPT_FILE=foo.py
```

## 7. 打开 REPL

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make repl PORT=/dev/ttyACM0
```

退出 REPL：

- `Ctrl+]`

## 8. 一键全流程

编译 + 烧录 + 上传：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make pipeline PORT=/dev/ttyACM0
```

编译 + 烧录 + 上传 + 进入 REPL：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make run PORT=/dev/ttyACM0
```

## 9. 日常使用

第一次上板：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make pipeline PORT=/dev/ttyACM0
```

平时只改 Python：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-main PORT=/dev/ttyACM0
```

需要串口调试：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make repl PORT=/dev/ttyACM0
```

## 10. 直接用脚本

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

## 11. 常用变量

```bash
MICROPYTHON_ROOT=/tmp/micropython
MICROPYTHON_REPO=https://github.com/vickyleu/micropython.git
MICROPYTHON_BRANCH=course/idf6-esp32s3
IDF_PATH=/home/vickyleu/.espressif/esp-idf/v6.0
BOARD=ESP32_GENERIC_S3
PORT=/dev/ttyACM0
HOST_PYTHON=/usr/bin/python3
```

## 12. 常见问题

### `idf.py: command not found`

`make prepare` 或 `make build` 会自动加载 `IDF_PATH`，先确认这个目录存在。

### `MICROPYTHON_ROOT` 不存在

脚本会自动 clone；如果路径被别的文件占用了，先清掉那个路径。

### `mpremote` 或 `esptool` 缺失

执行：

```bash
/usr/bin/python3 -m pip install --user esptool mpremote
```

### 找不到串口

执行：

```bash
make ports
```
