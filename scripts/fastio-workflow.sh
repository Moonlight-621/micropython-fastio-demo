#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FASTIO_CMAKE="$PROJECT_ROOT/micropython.cmake"
MICROPYTHON_ROOT="${MICROPYTHON_ROOT:-/tmp/micropython}"
BOARD="${BOARD:-ESP32_GENERIC_S3}"
PORT="${PORT:-/dev/ttyACM0}"
BAUD="${BAUD:-460800}"
FLASH_CHIP="${FLASH_CHIP:-esp32s3}"
FLASH_MODE="${FLASH_MODE:-dio}"
FLASH_SIZE="${FLASH_SIZE:-4MB}"
FLASH_FREQ="${FLASH_FREQ:-80m}"
FIRMWARE_DIR="${FIRMWARE_DIR:-$PROJECT_ROOT/firmware}"
SCRIPT_FILE="${SCRIPT_FILE:-$PROJECT_ROOT/main.py}"
BOOTLOADER_OFFSET="0x0"
PARTITION_OFFSET="0x8000"
FIRMWARE_OFFSET="0x10000"

MP_ROOT="$MICROPYTHON_ROOT"
MP_PORTS_DIR="$MP_ROOT/ports/esp32"
BUILD_DIR="$MP_PORTS_DIR/build-$BOARD"

PYTHON="${PYTHON:-python3}"
ESPTOOL="${ESPTOOL:-$PYTHON -m esptool}"

BOOT_SRC_DEFAULT="$BUILD_DIR/bootloader/bootloader.bin"
PART_SRC_DEFAULT="$BUILD_DIR/partition-table/partition-table.bin"
PART_SRC_ALT="$BUILD_DIR/partition_table/partition-table.bin"
FIRMWARE_SRC="$BUILD_DIR/micropython.bin"

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "缺少依赖: $1" >&2
    exit 1
  }
}

check_prereq() {
  need_cmd "$PYTHON"
  if ! "$PYTHON" -m esptool version >/dev/null 2>&1; then
    echo "缺少 esptool，请先执行: python3 -m pip install esptool mpremote" >&2
    exit 1
  fi
  if ! "$PYTHON" -m mpremote --help >/dev/null 2>&1; then
    echo "缺少 mpremote，请先执行: python3 -m pip install esptool mpremote" >&2
    exit 1
  fi
}

require_port() {
  if [ ! -e "$PORT" ]; then
    echo "未检测到串口: $PORT" >&2
    echo "请先插入设备并确认串口（可用 make ports 或 scripts/fastio-workflow.sh ports 查看）" >&2
    exit 1
  fi
}

ensure_micropython() {
  if [ ! -d "$MP_ROOT" ] || [ ! -d "$MP_PORTS_DIR" ]; then
    echo "未找到 MicroPython 工程: $MP_ROOT" >&2
    echo "请先准备本地路径：MICROPYTHON_ROOT=/path/to/micropython" >&2
    exit 1
  fi
}

collect_firmware() {
  mkdir -p "$FIRMWARE_DIR"

  BOOT_SRC="$BOOT_SRC_DEFAULT"
  PART_SRC="$PART_SRC_DEFAULT"
  if [ ! -f "$PART_SRC" ]; then
    PART_SRC="$PART_SRC_ALT"
  fi

  if [ ! -f "$BOOT_SRC" ] || [ ! -f "$PART_SRC" ] || [ ! -f "$FIRMWARE_SRC" ]; then
    echo "编译产物不存在，先执行构建：make build" >&2
    exit 1
  fi

  cp "$BOOT_SRC" "$FIRMWARE_DIR/bootloader.bin"
  cp "$PART_SRC" "$FIRMWARE_DIR/partition-table.bin"
  cp "$FIRMWARE_SRC" "$FIRMWARE_DIR/micropython.bin"
  echo "固件已同步到：$FIRMWARE_DIR"
}

build_firmware() {
  ensure_micropython
  make -C "$MP_PORTS_DIR" BOARD="$BOARD" USER_C_MODULES="$FASTIO_CMAKE"
}

firmware() {
  build_firmware
  collect_firmware
}

flash_board() {
  require_port
  if [ ! -f "$FIRMWARE_DIR/bootloader.bin" ] || [ ! -f "$FIRMWARE_DIR/partition-table.bin" ] || [ ! -f "$FIRMWARE_DIR/micropython.bin" ]; then
    firmware
  fi
  $ESPTOOL --chip "$FLASH_CHIP" -p "$PORT" -b "$BAUD" --before default-reset --after hard-reset \
    write-flash --flash-mode "$FLASH_MODE" --flash-size "$FLASH_SIZE" --flash-freq "$FLASH_FREQ" \
    $BOOTLOADER_OFFSET "$FIRMWARE_DIR/bootloader.bin" \
    $PARTITION_OFFSET "$FIRMWARE_DIR/partition-table.bin" \
    $FIRMWARE_OFFSET "$FIRMWARE_DIR/micropython.bin"
}

erase_board() {
  require_port
  $ESPTOOL --chip "$FLASH_CHIP" -p "$PORT" erase-flash
}

upload_script() {
  require_port
  local script_path="$1"
  if [ ! -f "$script_path" ]; then
    echo "找不到脚本文件：$script_path" >&2
    exit 1
  fi
  "$PYTHON" -m mpremote connect "$PORT" fs cp "$script_path" :main.py
}

repl_board() {
  require_port
  "$PYTHON" -m mpremote connect "$PORT" repl
}

reset_board() {
  require_port
  "$PYTHON" -m mpremote connect "$PORT" reset
}

list_ports() {
  find /dev -maxdepth 1 \( -name 'ttyACM*' -o -name 'ttyUSB*' -o -name 'tty.usb*' -o -name 'tty.usbmodem*' \) | sort
}

clean_build() {
  ensure_micropython
  make -C "$MP_PORTS_DIR" BOARD="$BOARD" clean
}

clean_firmware() {
  rm -rf "$FIRMWARE_DIR"
}

help() {
  echo "fastio 本地工作流脚本"
  echo "使用示例:"
  echo "  PORT=/dev/ttyACM0 BOARD=ESP32_GENERIC_S3 MICROPYTHON_ROOT=/tmp/micropython $0 build"
  echo "  $0 build"
  echo "  $0 firmware"
  echo "  $0 flash"
  echo "  $0 upload main.py"
  echo "  $0 pipeline"
  echo "  $0 run"
  echo "  $0 repl"
  echo "  $0 reset"
  echo "  $0 ports"
}

case "${1:-}" in
  help|-h|--help)
    help
    ;;
  check)
    check_prereq
    ;;
  build)
    check_prereq
    build_firmware
    ;;
  firmware)
    check_prereq
    firmware
    ;;
  flash)
    check_prereq
    flash_board
    ;;
  pipeline)
    check_prereq
    build_firmware
    collect_firmware
    flash_board
    upload_script "$SCRIPT_FILE"
    ;;
  erase)
    check_prereq
    erase_board
    ;;
  upload)
    check_prereq
    upload_script "${2:-$SCRIPT_FILE}"
    ;;
  repl)
    check_prereq
    repl_board
    ;;
  reset)
    check_prereq
    reset_board
    ;;
  run)
    check_prereq
    build_firmware
    collect_firmware
    flash_board
    upload_script "$SCRIPT_FILE"
    repl_board
    ;;
  ports)
    list_ports
    ;;
  clean)
    clean_build
    ;;
  clean-firmware)
    clean_firmware
    ;;
  clean-all)
    clean_build
    clean_firmware
    ;;
  *)
    echo "参数错误：$1" >&2
    help
    exit 1
    ;;
esac
