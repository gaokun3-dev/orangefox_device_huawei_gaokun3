# gaokun3的OrangeFox产品清单

# orangefox.mk通过$(filter twrp_%,$(TARGET_PRODUCT))识别目标产品。
PRODUCT_MAKEFILES := \
    $(LOCAL_DIR)/twrp_gaokun3.mk

COMMON_LUNCH_CHOICES := \
    twrp_gaokun3-eng \
    twrp_gaokun3-userdebug
