#
# twrp_gaokun3.mk -- gaokun3 的 OrangeFox 产品定义
#

# 产品名。OrangeFox 的三处消费者都要求它以 twrp_ 开头、第二段是设备名：
#   orangefox.mk:60        DEVICE := $(subst twrp_,,$(TARGET_PRODUCT))
#   OrangeFox_vendor.sh:40 FOX_DEVICE=$(cut -d'_' -f2 <<<$TARGET_PRODUCT)
# 于是产物名是 OrangeFox-<build>-gaokun3，default.prop 里的 twrp_gaokun3
# 会被 ox 脚本替换成 fox_gaokun3。
PRODUCT_NAME := twrp_gaokun3
PRODUCT_DEVICE := gaokun3

# 本仓库在 OrangeFox 源码树里的位置。不要照抄模板里的
# `device/$(PRODUCT_BRAND)/$(PRODUCT_DEVICE)`：本机 PRODUCT_BRAND 是 Huawei（首字母大写），
# 拼出来的 device/Huawei/gaokun3 不存在。
DEVICE_PATH := device/huawei/gaokun3

# 没有 <soc>-common 那样的公共子树，公共内容直接写在 device-gaokun3.mk 和
# BoardConfig.mk 里，两个路径都指回本目录。
COMMON_PATH := $(DEVICE_PATH)

PRODUCT_RELEASE_NAME := $(PRODUCT_DEVICE)
CUSTOM_VENDOR := twrp
BOARD_VENDOR := Huawei

PRODUCT_BRAND := Huawei
PRODUCT_MODEL := MateBook E Go
PRODUCT_MANUFACTURER := Huawei

# 平台名。只用于 orangefox.mk:791 的 -DPRODUCT_PLATFORM 与 twrp-functions.cpp
# 的版本行打印，取与 TARGET_BOARD_PLATFORM 一致的值。
PRODUCT_PLATFORM := sc8280xp

# OrangeFox 的公共产品配置：PRODUCT_BRAND 缺省值、ro.build.selinux=1、
# persist.sys.disable_rescue=true、PRODUCT_EXTRA_RECOVERY_KEYS 指向 lineage keys。
$(call inherit-product, vendor/$(CUSTOM_VENDOR)/config/common.mk)

# inherit-product 会给 PRODUCT_DEVICE 追加继承标记，路径使用固定文件名。
$(call inherit-product, $(DEVICE_PATH)/device-gaokun3.mk)
