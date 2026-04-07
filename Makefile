# 统一入口：本地编译/刷写/串口交互都通过脚本完成

SHELL := /bin/bash

PORT ?= /dev/ttyACM0
BOARD ?= ESP32_GENERIC_S3
BAUD ?= 460800
FLASH_CHIP ?= esp32s3
FLASH_SIZE ?= 4MB
FLASH_FREQ ?= 80m
FLASH_MODE ?= dio

MICROPYTHON_ROOT ?= /tmp/micropython
FIRMWARE_DIR ?= firmware
SCRIPT_FILE ?= main.py

WORKFLOW ?= scripts/fastio-workflow.sh

export PORT BOARD BAUD FLASH_CHIP FLASH_SIZE FLASH_FREQ FLASH_MODE MICROPYTHON_ROOT FIRMWARE_DIR SCRIPT_FILE

.PHONY: help check build firmware flash erase upload upload-main upload-script repl reset ports clean clean-firmware clean-all pipeline run

help:
	@$(WORKFLOW) help

check:
	@$(WORKFLOW) check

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
