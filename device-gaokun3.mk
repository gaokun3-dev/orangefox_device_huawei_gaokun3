# gaokun3的OrangeFox产品内容

$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/emulated_storage.mk)

PRODUCT_USE_DYNAMIC_PARTITIONS := true

# 与gaokun-android一致使用launch.mk：内核启用CONFIG_DM_SNAPSHOT，未启用CONFIG_DM_USER（不使用压缩快照）。
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/launch.mk)

AB_OTA_PARTITIONS := boot system system_ext product vendor

PRODUCT_LOCALES := en_US zh_CN

TARGET_RECOVERY_DEVICE_MODULES += \
    libion \
    libnetutils \
    libdebuggerd_client

PRODUCT_SOONG_NAMESPACES += $(DEVICE_PATH)
TARGET_RECOVERY_DEVICE_DIRS += $(DEVICE_PATH)/twrp

# 仅构建recovery时不含vendor侧VINTF元数据，关闭内核VINTF检查。
PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false
