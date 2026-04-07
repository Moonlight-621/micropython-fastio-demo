# 统一入口：本地编译/刷写/串口交互都通过脚本完成

SHELL := /bin/bash

PORT ?= /dev/ttyACM0
BOARD ?= ESP32_GENERIC_P4
BAUD ?= 460800
FLASH_CHIP ?= esp32p4
FLASH_SIZE ?= 16MB
FLASH_FREQ ?= 80m
FLASH_MODE ?= dio

MICROPYTHON_ROOT ?= /tmp/micropython
MICROPYTHON_REPO ?= https://github.com/vickyleu/micropython.git
MICROPYTHON_BRANCH ?= course/idf6-esp32s3
IDF_PATH ?= $(HOME)/.espressif/esp-idf/v6.0
HOST_PYTHON ?= /usr/bin/python3
FIRMWARE_DIR ?= firmware
SCRIPT_FILE ?= main.py

WORKFLOW ?= scripts/fastio-workflow.sh

export PORT BOARD BAUD FLASH_CHIP FLASH_SIZE FLASH_FREQ FLASH_MODE MICROPYTHON_ROOT MICROPYTHON_REPO MICROPYTHON_BRANCH IDF_PATH HOST_PYTHON FIRMWARE_DIR SCRIPT_FILE

.PHONY: help check prepare build firmware flash erase upload upload-main upload-script repl reset ports clean clean-firmware clean-all pipeline run prepare-s3 build-s3 firmware-s3 flash-s3 pipeline-s3 run-s3

help:
	@$(WORKFLOW) help

check:
	@$(WORKFLOW) check

prepare:
	@$(WORKFLOW) prepare

build:
	@$(WORKFLOW) build

firmware:
	@$(WORKFLOW) firmware

flash:
	@$(WORKFLOW) flash

erase:
	@$(WORKFLOW) erase

upload:
	@$(WORKFLOW) upload $(SCRIPT_FILE)

upload-main:
	@$(WORKFLOW) upload main.py

upload-script:
	@if [ -z "$(SCRIPT_FILE)" ] ; then \
		echo "使用示例：make upload-script SCRIPT_FILE=my_script.py"; \
		exit 1; \
	fi
	@$(WORKFLOW) upload "$(SCRIPT_FILE)"

repl:
	@$(WORKFLOW) repl

reset:
	@$(WORKFLOW) reset

ports:
	@$(WORKFLOW) ports

clean:
	@$(WORKFLOW) clean

clean-firmware:
	@$(WORKFLOW) clean-firmware

clean-all:
	@$(WORKFLOW) clean-all

pipeline:
	@$(WORKFLOW) pipeline

run:
	@$(WORKFLOW) run

prepare-s3:
	@BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB $(WORKFLOW) prepare

build-s3:
	@BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB $(WORKFLOW) build

firmware-s3:
	@BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB $(WORKFLOW) firmware

flash-s3:
	@BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB $(WORKFLOW) flash

pipeline-s3:
	@BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB $(WORKFLOW) pipeline

run-s3:
	@BOARD=ESP32_GENERIC_S3 FLASH_CHIP=esp32s3 FLASH_SIZE=4MB $(WORKFLOW) run
