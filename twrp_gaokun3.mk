# gaokun3的OrangeFox产品定义

# OrangeFox要求产品名以twrp_开头，第二段为设备代号（orangefox.mk据此推导DEVICE）。
PRODUCT_NAME := twrp_gaokun3
PRODUCT_DEVICE := gaokun3

# 不使用device/$(PRODUCT_BRAND)/$(PRODUCT_DEVICE)：PRODUCT_BRAND首字母大写，对应路径不存在。
DEVICE_PATH := device/huawei/gaokun3
COMMON_PATH := $(DEVICE_PATH)

PRODUCT_RELEASE_NAME := $(PRODUCT_DEVICE)
CUSTOM_VENDOR := twrp
BOARD_VENDOR := Huawei

PRODUCT_BRAND := Huawei
PRODUCT_MODEL := MateBook E Go
PRODUCT_MANUFACTURER := Huawei

PRODUCT_PLATFORM := sc8280xp

$(call inherit-product, vendor/$(CUSTOM_VENDOR)/config/common.mk)
$(call inherit-product, $(DEVICE_PATH)/device-gaokun3.mk)
