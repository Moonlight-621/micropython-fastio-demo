#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FASTIO_CMAKE="$PROJECT_ROOT/micropython.cmake"

MICROPYTHON_ROOT="${MICROPYTHON_ROOT:-/tmp/micropython}"
MICROPYTHON_REPO="${MICROPYTHON_REPO:-https://github.com/vickyleu/micropython.git}"
MICROPYTHON_BRANCH="${MICROPYTHON_BRANCH:-course/idf6-esp32s3}"
BOARD="${BOARD:-ESP32_GENERIC_P4}"
PORT="${PORT:-/dev/ttyACM0}"
BAUD="${BAUD:-460800}"
FLASH_CHIP="${FLASH_CHIP:-esp32p4}"
FLASH_MODE="${FLASH_MODE:-dio}"
FLASH_FREQ="${FLASH_FREQ:-80m}"
FIRMWARE_DIR="${FIRMWARE_DIR:-$PROJECT_ROOT/firmware}"
SCRIPT_FILE="${SCRIPT_FILE:-$PROJECT_ROOT/main.py}"
IDF_PATH="${IDF_PATH:-$HOME/.espressif/esp-idf/v6.0}"
IDF_EXPORT_SH="${IDF_EXPORT_SH:-$IDF_PATH/export.sh}"

if [ -z "${FLASH_SIZE:-}" ]; then
  if [ "$FLASH_CHIP" = "esp32p4" ] || [ "$BOARD" = "ESP32_GENERIC_P4" ]; then
    FLASH_SIZE="16MB"
  else
    FLASH_SIZE="4MB"
  fi
fi

if [ "$FLASH_CHIP" = "esp32p4" ] || [ "$BOARD" = "ESP32_GENERIC_P4" ]; then
  BOOTLOADER_OFFSET="0x2000"
else
  BOOTLOADER_OFFSET="0x0"
fi

if [ -x /usr/bin/python3 ]; then
  HOST_PYTHON_DEFAULT="/usr/bin/python3"
else
  HOST_PYTHON_DEFAULT="$(command -v python3)"
fi
HOST_PYTHON="${HOST_PYTHON:-${PYTHON:-$HOST_PYTHON_DEFAULT}}"
ESPTOOL="${ESPTOOL:-$HOST_PYTHON -m esptool}"
MPREMOTE="${MPREMOTE:-$HOST_PYTHON -m mpremote}"

PARTITION_OFFSET="0x8000"
FIRMWARE_OFFSET="0x10000"

MP_ROOT="$MICROPYTHON_ROOT"
MP_PORTS_DIR="$MP_ROOT/ports/esp32"
LOCAL_BOARD_DIR="$PROJECT_ROOT/boards/$BOARD"
BUILD_DIR="$MP_PORTS_DIR/build-$BOARD"
BOOT_SRC_DEFAULT="$BUILD_DIR/bootloader/bootloader.bin"
PART_SRC_DEFAULT="$BUILD_DIR/partition-table/partition-table.bin"
PART_SRC_ALT="$BUILD_DIR/partition_table/partition-table.bin"
FIRMWARE_SRC="$BUILD_DIR/micropython.bin"
IDF_LOG_FILE="${TMPDIR:-/tmp}/fastio-idf-export.log"
IDF_ENV_READY="0"

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "缺少依赖: $1" >&2
    exit 1
  }
}

need_file_executable() {
  if [ ! -x "$1" ]; then
    echo "不可执行或不存在: $1" >&2
    exit 1
  fi
}

run_host_python_module() {
  "$HOST_PYTHON" -m "$@"
}

run_micropython_make() {
  local make_args=(-C "$MP_PORTS_DIR")

  if [ -d "$LOCAL_BOARD_DIR" ]; then
    make_args+=("BOARD_DIR=$LOCAL_BOARD_DIR")
  else
    make_args+=("BOARD=$BOARD")
  fi

  make "${make_args[@]}" "$@"
}

reset_local_board_sdkconfig_cache() {
  if [ ! -d "$LOCAL_BOARD_DIR" ]; then
    return
  fi

  # Force IDF to regenerate sdkconfig from the repo-local board defaults
  # instead of reusing a stale cached choice from an earlier build.
  rm -f \
    "$BUILD_DIR/sdkconfig" \
    "$BUILD_DIR/sdkconfig.old" \
    "$BUILD_DIR/submodules/sdkconfig" \
    "$BUILD_DIR/submodules/sdkconfig.old"
}

check_prereq() {
  need_file_executable "$HOST_PYTHON"
  need_cmd git
  need_cmd make

  if ! run_host_python_module esptool version >/dev/null 2>&1; then
    echo "缺少 esptool，请先执行: $HOST_PYTHON -m pip install --user esptool mpremote" >&2
    exit 1
  fi

  if ! run_host_python_module mpremote --help >/dev/null 2>&1; then
    echo "缺少 mpremote，请先执行: $HOST_PYTHON -m pip install --user esptool mpremote" >&2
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
  if [ ! -d "$MP_ROOT/.git" ]; then
    if [ -e "$MP_ROOT" ] && [ ! -d "$MP_ROOT/.git" ]; then
      echo "目标路径已存在但不是 git 仓库: $MP_ROOT" >&2
      exit 1
    fi
    echo "准备 MicroPython fork: $MICROPYTHON_REPO#$MICROPYTHON_BRANCH -> $MP_ROOT"
    git clone --depth 1 --branch "$MICROPYTHON_BRANCH" "$MICROPYTHON_REPO" "$MP_ROOT"
  fi

  if [ ! -d "$MP_PORTS_DIR" ]; then
    echo "无效的 MicroPython ESP32 端口目录: $MP_PORTS_DIR" >&2
    exit 1
  fi

  local current_branch
  current_branch="$(git -C "$MP_ROOT" branch --show-current 2>/dev/null || true)"
  if [ "$current_branch" != "$MICROPYTHON_BRANCH" ]; then
    if [ -n "$(git -C "$MP_ROOT" status --porcelain)" ]; then
      echo "MicroPython 工作树不干净，无法自动切换到分支: $MICROPYTHON_BRANCH" >&2
      echo "请先清理或手动切换：$MP_ROOT" >&2
      exit 1
    fi
    git -C "$MP_ROOT" fetch --depth 1 origin "$MICROPYTHON_BRANCH"
    git -C "$MP_ROOT" checkout "$MICROPYTHON_BRANCH"
  fi
}

ensure_idf() {
  if [ "$IDF_ENV_READY" = "1" ]; then
    return
  fi

  if [ ! -f "$IDF_EXPORT_SH" ]; then
    echo "未找到 ESP-IDF 环境脚本: $IDF_EXPORT_SH" >&2
    echo "请安装 ESP-IDF 6.0，或通过 IDF_PATH=/path/to/esp-idf/v6.0 指定路径" >&2
    exit 1
  fi

  if ! source "$IDF_EXPORT_SH" >"$IDF_LOG_FILE" 2>&1; then
    echo "加载 ESP-IDF 环境失败: $IDF_EXPORT_SH" >&2
    echo "日志: $IDF_LOG_FILE" >&2
    tail -n 40 "$IDF_LOG_FILE" >&2 || true
    exit 1
  fi

  if ! command -v idf.py >/dev/null 2>&1; then
    echo "ESP-IDF 环境加载后仍未找到 idf.py" >&2
    echo "日志: $IDF_LOG_FILE" >&2
    exit 1
  fi

  IDF_ENV_READY="1"
}

prepare_micropython() {
  ensure_micropython
  ensure_idf
  reset_local_board_sdkconfig_cache
  run_micropython_make submodules
}

collect_firmware() {
  mkdir -p "$FIRMWARE_DIR"

  local boot_src="$BOOT_SRC_DEFAULT"
  local part_src="$PART_SRC_DEFAULT"
  if [ ! -f "$part_src" ]; then
    part_src="$PART_SRC_ALT"
  fi

  if [ ! -f "$boot_src" ] || [ ! -f "$part_src" ] || [ ! -f "$FIRMWARE_SRC" ]; then
    echo "编译产物不存在，先执行构建：make build" >&2
    exit 1
  fi

  cp "$boot_src" "$FIRMWARE_DIR/bootloader.bin"
  cp "$part_src" "$FIRMWARE_DIR/partition-table.bin"
  cp "$FIRMWARE_SRC" "$FIRMWARE_DIR/micropython.bin"
  echo "固件已同步到：$FIRMWARE_DIR"
}

build_firmware() {
  prepare_micropython
  run_micropython_make "USER_C_MODULES=$FASTIO_CMAKE"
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
  $MPREMOTE connect "$PORT" fs cp "$script_path" :main.py
}

repl_board() {
  require_port
  $MPREMOTE connect "$PORT" repl
}

reset_board() {
  require_port
  $MPREMOTE connect "$PORT" reset
}

list_ports() {
  find /dev -maxdepth 1 \( -name 'ttyACM*' -o -name 'ttyUSB*' -o -name 'tty.usb*' -o -name 'tty.usbmodem*' \) | sort
}

clean_build() {
  prepare_micropython
  run_micropython_make clean
}

clean_firmware() {
  rm -rf "$FIRMWARE_DIR"
}

help() {
  echo "fastio 本地工作流脚本"
  echo "默认行为："
  echo "  - 自动使用 MicroPython fork: $MICROPYTHON_REPO#$MICROPYTHON_BRANCH"
  echo "  - 缺少本地源码时自动 clone 到: $MICROPYTHON_ROOT"
  echo "  - 默认尝试加载 ESP-IDF: $IDF_EXPORT_SH"
  echo "  - 主机 Python 默认使用: $HOST_PYTHON"
  echo "  - 默认板级目标: $BOARD"
  echo "  - 默认芯片: $FLASH_CHIP"
  if [ -d "$LOCAL_BOARD_DIR" ]; then
    echo "  - 使用当前仓库板级目录: $LOCAL_BOARD_DIR"
  fi
  echo
  echo "常用命令："
  echo "  $0 prepare"
  echo "  $0 build"
  echo "  $0 firmware"
  echo "  $0 flash"
  echo "  $0 upload main.py"
  echo "  $0 pipeline"
  echo "  $0 run"
  echo "  $0 repl"
  echo "  $0 reset"
  echo "  $0 ports"
  echo
  echo "S3 示例："
  echo "  BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 $0 build"
}

case "${1:-}" in
  help|-h|--help)
    help
    ;;
  check)
    check_prereq
    ;;
  prepare)
    check_prereq
    prepare_micropython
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
    check_prereq
    clean_build
    ;;
  clean-firmware)
    clean_firmware
    ;;
  clean-all)
    check_prereq
    clean_build
    clean_firmware
    ;;
  *)
    echo "参数错误：${1:-}" >&2
    help
    exit 1
    ;;
esac
