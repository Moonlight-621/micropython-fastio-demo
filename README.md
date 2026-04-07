# MicroPython FastIO 教学示例

这个仓库用于配合 `ESP32-S3 + MicroPython + fastio` 做课堂演示。

`fastio` 是一个面向 ESP32 的 MicroPython 用户 C 模块，用来把几个时序敏感的操作直接放到 C 层执行，方便学生对比：

- Python 调用接口
- MicroPython 运行时
- ESP32 底层外设执行

当前方案已经按 `ESP-IDF 6.0 + ESP32_GENERIC_S3` 跑通，并验证了这些功能可用：

- `fastio`
- `Bluetooth`
- `ESPNow`
- `I2S`
- `SSL`
- `PCNT`

## 当前推荐用法

给学生时，推荐把“固件”和“业务代码”分开：

- 固件层：老师预编译好并统一烧录
- 业务代码层：学生只修改 `.py` 文件，再上传到板子

学生日常只需要关心三件事：

1. 烧录固件
2. 上传 Python 代码
3. 打开 REPL 调试

下面文档就按这三件事来写。

## 目录结构

```text
micropython-fastio-demo/
├── README.md
├── Makefile
├── main.py
├── micropython.cmake
├── fastio/
│   ├── __init__.pyi
│   ├── fastio.c
│   ├── fastio.h
│   ├── micropython.cmake
│   └── micropython.mk
└── patches/
    └── micropython-idf6-esp32s3-prebuilt.patch
```

## 环境说明

- 开发板：ESP32-S3
- MicroPython 板级目标：`ESP32_GENERIC_S3`
- ESP-IDF：`6.0`
- 串口示例：`/dev/ttyACM0`

## 一次性准备

先安装学生侧要用的两个工具：

```bash
python3 -m pip install --user esptool mpremote
```

如果安装后命令找不到，可以直接用模块方式执行：

```bash
python3 -m esptool version
~/.local/bin/mpremote --help
```

## 1. 编译与烧录（本地）

项目统一采用本地编译产物，放弃“下载预编译 bin”的流程。下面所有动作都可以通过仓库脚本/Makefile 完成：
  
- 本地 MicroPython 源码目录：`MICROPYTHON_ROOT`（默认 `/tmp/micropython`）
- 板子：`esp32s3`
- 默认芯片目标：`BOARD=ESP32_GENERIC_S3`

### 查串口

Linux 下常见是：

- `/dev/ttyACM0`
- `/dev/ttyUSB0`

可以这样查看：

```bash
find /dev -maxdepth 1 \( -name 'ttyACM*' -o -name 'ttyUSB*' \) | sort
```

### 烧录命令

假设串口是 `/dev/ttyACM0`，推荐直接执行：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make flash PORT=/dev/ttyACM0
```

### 需要整片擦除时

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make erase PORT=/dev/ttyACM0
```

然后再执行 `make flash`。

## 2. Push Python 代码到开发板

这里的 `push` 指的是把学生写的 `.py` 文件上传到板子文件系统，不重新编译固件。

### 上传当前项目的 `main.py`

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-main PORT=/dev/ttyACM0
```

### 常用文件系统命令

查看板子里的文件：

```bash
mpremote connect /dev/ttyACM0 fs ls
```

删除板子上的 `main.py`：

```bash
mpremote connect /dev/ttyACM0 fs rm :main.py
```

从板子读取文件回电脑：

```bash
mpremote connect /dev/ttyACM0 fs cp :main.py ./main_from_board.py
```

## 3. 打开 REPL

REPL 用来做交互调试，适合课堂上直接验证模块是否可用。

```bash
mpremote connect /dev/ttyACM0 repl
```

进入后可以直接测试：

```python
import fastio
import bluetooth
import espnow
import ssl
from machine import I2S
from esp32 import PCNT

print("模块导入成功")
```

退出 REPL：

- 先按 `Ctrl+]`
- 再回到本机终端

## 学生最常用工作流

### 第一次上板

1. 烧录固件
2. 上传 `main.py`
3. 打开 REPL 看运行结果

对应命令：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make build PORT=/dev/ttyACM0 BOARD=ESP32_GENERIC_S3
make flash PORT=/dev/ttyACM0
make upload-main PORT=/dev/ttyACM0
make repl PORT=/dev/ttyACM0
```

### 平时改代码

如果只是改 Python 代码，不需要重新烧录固件：

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make upload-main PORT=/dev/ttyACM0
```

## `fastio` 模块功能

- `fastio.toggle(pin, times)`：快速翻转 GPIO 电平
- `fastio.delay_us(us)`：在 C 层做微秒延时
- `fastio.ultrasonic(trigger_pin, echo_pin)`：读取超声波测距，返回毫米值
- `fastio.pwm_start(pin, freq, duty)`：启动 PWM 输出

## 默认示例引脚

- `GPIO2`：快速翻转测试
- `GPIO4`：PWM 输出
- `GPIO5`：超声波 `TRIG`
- `GPIO18`：超声波 `ECHO`

如果接的是 HC-SR04，要注意：

- `ECHO` 往往是 5V，必须做分压或电平转换
- 不要占用启动相关引脚和 Flash 相关引脚

## Python 调用示例

```python
import fastio

fastio.toggle(2, 1000)
fastio.delay_us(50)
fastio.pwm_start(4, 40000, 512)
distance_mm = fastio.ultrasonic(5, 18)
print(distance_mm)
```

### 常规 GPIO、终端与高吞吐外设说明

`fastio` 只提供时序敏感 API。课堂里常用的普通 GPIO、串口/终端、PCNT、I2S/SPI 等操作建议直接使用 `machine` 或 `esp32` 标准模块：

```python
from machine import Pin, UART, SPI

led = Pin(2, Pin.OUT)
led.value(1)
print("GPIO2 =", led.value())

uart = UART(1, baudrate=115200, tx=17, rx=16)
uart.write("hello\\r\\n")

spi = SPI(2, baudrate=10_000_000, polarity=0, phase=0)
```

高吞吐路径（如 I2S/SPI）底层通常由驱动层走 DMA，这里不在 `fastio` 模块里单独封装。

## 本地标准化工作流（推荐）

本仓库统一用 `Makefile` + 脚本，废弃从远端 fork 下载预编译 bin 的方式。

```bash
cd /home/vickyleu/Developer/Github/micropython-fastio-demo
make help
```

常用命令：

- `make build`：本地编译 fastio 固件
- `make firmware`：提取 `build` 产物到 `firmware/`
- `make flash PORT=/dev/ttyACM0`：刷写板子
- `make erase PORT=/dev/ttyACM0`：整片擦除
- `make upload-main`：上传根目录 `main.py`
- `make upload-script`：上传 `SCRIPT_FILE=xxx.py` 指定文件
- `make pipeline PORT=/dev/ttyACM0`：`build -> flash -> upload-main` 全流程打通
- `make run PORT=/dev/ttyACM0`：`pipeline` + 打开 REPL（用于课堂演示）
- `make repl`：打开 REPL
- `make reset`：复位
- `make ports`：列出可见串口
- `make clean`：清理 MicroPython build
- `make clean-all`：清理 build 与 firmware

脚本命令（直接调用）：

```bash
./scripts/fastio-workflow.sh help
./scripts/fastio-workflow.sh build
./scripts/fastio-workflow.sh flash
./scripts/fastio-workflow.sh pipeline
./scripts/fastio-workflow.sh run
./scripts/fastio-workflow.sh upload main.py
./scripts/fastio-workflow.sh repl
```

参数可覆盖：

```bash
MICROPYTHON_ROOT=/tmp/micropython BOARD=ESP32_GENERIC_S3 PORT=/dev/ttyUSB0 BAUD=460800 make build
```

只保留一个 `main.py` 作为上板入口，教学脚本直接改 `main.py` 即可。
