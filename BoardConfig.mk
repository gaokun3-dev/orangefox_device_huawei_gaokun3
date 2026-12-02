# 华为MateBook E Go（sc8280xp / gaokun3）OrangeFox板级配置

DEVICE_PATH := device/huawei/gaokun3

# 架构
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-2a
TARGET_CPU_VARIANT := generic
TARGET_CPU_ABI := arm64-v8a

TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv8-2a
TARGET_2ND_CPU_VARIANT := generic
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi

TARGET_BOARD_PLATFORM := sc8280xp
TARGET_BOOTLOADER_BOARD_NAME := gaokun3

TARGET_NO_BOOTLOADER := true
TARGET_NO_RECOVERY := false

TARGET_OTA_ASSERT_DEVICE := gaokun3

# 内核与镜像
TARGET_NO_KERNEL := false

# 显式置空，避免vendor/twrp/config/BoardConfigKernel.mk按TARGET_AUTO_KDIR推导不存在的kernel/huawei/gaokun3。
TARGET_KERNEL_SOURCE :=

# 预置内核与DTB不纳入版本控制，放置方法见README.md。
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt-boot/vmlinuz.efi
BOARD_USES_GENERIC_KERNEL_IMAGE := false

# 使用boot header v2，将内核、ramdisk与DTB打包在同一镜像内，避免引入vendor_boot。
BOARD_BOOT_HEADER_VERSION := 2
BOARD_MKBOOTIMG_ARGS += --header_version $(BOARD_BOOT_HEADER_VERSION)

BOARD_INCLUDE_DTB_IN_BOOTIMG := true
BOARD_PREBUILT_DTBIMAGE_DIR := $(DEVICE_PATH)/prebuilt-boot/dtb

BOARD_BOOTIMAGE_PARTITION_SIZE := 67108864
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 67108864
BOARD_USES_FULL_RECOVERY_IMAGE := false

# 不使用earlycon=efifb（会导致启动卡死）；保留efi_pstore.pstore_disable=1，避免崩溃日志写满UEFI NVRAM。
BOARD_KERNEL_CMDLINE := \
    androidboot.flash.locked=0 androidboot.verifiedbootstate=orange \
    iommu.passthrough=0 iommu.strict=0 \
    androidboot.hardware=gaokun3 \
    androidboot.boot_devices=soc@0/1c20000.pcie \
    androidboot.selinux=permissive androidboot.veritymode=disabled \
    firmware_class.path=/vendor/firmware/ \
    init=/init printk.devkmsg=on deferred_probe_timeout=10 \
    fw_devlink.sync_state=timeout \
    console=tty0 \
    clk_ignore_unused pd_ignore_unused arm64.nopauth efi=noruntime \
    efi_pstore.pstore_disable=1 \
    fbcon=rotate:1 usbhid.quirks=0x12d1:0x10b8:0x21000000 \
    himax_hx83121a_spi.disable_pressure=0 \
    snd_usb_audio.index=-2,-2,-2,-2

# 分区与文件系统
BOARD_SUPER_PARTITION_SIZE := 12884901888
BOARD_SUPER_PARTITION_GROUPS := gaokun3_dynamic_partitions
BOARD_GAOKUN3_DYNAMIC_PARTITIONS_PARTITION_LIST := system system_ext product vendor
BOARD_GAOKUN3_DYNAMIC_PARTITIONS_SIZE := 12683575296

# 缺少此项时init在switch_root阶段无法移动/metadata挂载点，会导致复位。
BOARD_USES_METADATA_PARTITION := true

TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true

BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_SYSTEM_EXTIMAGE_FILE_SYSTEM_TYPE := ext4
TARGET_COPY_OUT_VENDOR := vendor
TARGET_COPY_OUT_SYSTEM_EXT := system_ext
TARGET_COPY_OUT_PRODUCT := product

BOARD_FLASH_BLOCK_SIZE := 262144

# 本机没有独立的/recovery分区，不设置OF_AB_DEVICE_WITH_RECOVERY_PARTITION。
AB_OTA_UPDATER := true
AB_OTA_PARTITIONS += boot system system_ext product vendor

# 本机从ESP启动独立recovery；禁止自动将recovery写入Android boot槽。
OF_NO_REFLASH_CURRENT_ORANGEFOX := 1

# 分区表（TWRP在twrp.cpp中优先读取/etc/twrp.fstab）
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/twrp.fstab

# 显示与背光
# 面板原生分辨率1600x2560、32bpp（RGBX_8888），竖屏；不使用OF_LANDSCAPE_MODE（会强制TW_ROTATION=270）。
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888
TW_ROTATION := 0
TARGET_SCREEN_WIDTH := 1600
TARGET_SCREEN_HEIGHT := 2560

# OrangeFox的bootable/recovery/gui/theme/下仅提供portrait_hdpi主题。
TW_THEME := portrait_hdpi
TW_FRAMERATE := 60

# OF_SCREEN_H默认值为1920，按面板实际高度指定。
OF_SCREEN_H := 2560
OF_STATUS_H := 96
OF_STATUS_INDENT_LEFT := 48
OF_STATUS_INDENT_RIGHT := 48
OF_CLOCK_POS := 1

# 背光上限为4095。不定义TW_NO_SCREEN_BLANK：minuitwrp/graphics_fbdev.cpp中该路径仅写3字节，会截断4位亮度值。
TW_MAX_BRIGHTNESS := 4095
TW_BRIGHTNESS_PATH := "/sys/class/backlight/ae96000.dsi.0/brightness"
TW_DEFAULT_BRIGHTNESS := 2047

# 电池
TW_CUSTOM_BATTERY_PATH := "/sys/class/power_supply/gaokun-ec-battery"

# 功能选项
TW_EXCLUDE_MTP := true

# /data为明文ext4，未启用加密。
TW_INCLUDE_CRYPTO := false
TW_INCLUDE_FBE := false

TW_EXTRA_LANGUAGES := true
TW_INCLUDE_NTFS_3G := true
TW_INCLUDE_RESETPROP := true
TARGET_USES_MKE2FS := true
TARGET_USES_LOGD := true
TWRP_INCLUDE_LOGCAT := true

# 留空以交由TWRP的datamedia机制自动处理/data/media/0。
RECOVERY_SDCARD_ON_DATA :=

OF_USE_DMCTL := 1
OF_QUICK_BACKUP_LIST := /boot;super;

# ramdisk附加模块
TARGET_RECOVERY_DEVICE_MODULES += \
    libion \
    libnetutils \
    libdebuggerd_client
