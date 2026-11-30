# OrangeFox Recovery设备树（`gaokun3`）

Huawei MateBook E Go（`gaokun3`，Snapdragon 8cx Gen 3 / `SC8280XP`）的OrangeFox Recovery设备树。本机是UEFI + systemd-boot + 主线内核的Android设备，**没有recovery分区**，recovery以独立initrd的形式经ESP上的BLS启动条目加载。

本仓库只负责编出recovery的ramdisk，不构建完整Android系统，也不产出可刷的分区镜像。Android本体的设备树在[gaokun-android](https://github.com/gaokun3-dev/gaokun-android)仓库的`device/huawei/gaokun3/`。

## 一、产出物

编出的`recovery.img`只用于取出其中的ramdisk段。kernel与dtb段不进入设备：本机recovery与系统共用同一个内核与DTB，启动recovery时使用该槽已有的`Image`与`gaokun3.dtb`，只把initrd换成这份ramdisk。也就是说编出的镜像只有ramdisk段是有效数据，**整镜像不可刷**。

这份ramdisk如何安装到设备上，正在gaokun-android的[#244](https://github.com/gaokun3-dev/gaokun-android/pull/244)中讨论。

## 二、构建

按[OrangeFox构建指南](https://wiki.orangefox.tech/dev/building)用官方同步脚本准备源码，把本仓库放到`device/huawei/gaokun3`，再应用`patches/`下的补丁：

```sh
git clone https://gitlab.com/OrangeFox/sync.git orangefox-sync
(cd orangefox-sync && ./orangefox_sync.sh --branch 12.1 --path "$HOME/fox_12.1")
cd "$HOME/fox_12.1"

git clone -b fox_12.1 https://github.com/gaokun3-dev/orangefox_device_huawei_gaokun3.git device/huawei/gaokun3
bash device/huawei/gaokun3/patches/apply.sh .

source build/envsetup.sh
lunch twrp_gaokun3-eng
mka recoveryimage
```

`BoardConfig.mk`里的内核与DTB指向本仓库的`prebuilt-boot/`，这个目录已在`.gitignore`中忽略。构建前需要放入`prebuilt-boot/vmlinuz.efi`与`prebuilt-boot/dtb/gaokun3.dtb`，获取方式见gaokun-android的[`prebuilt-boot/README.md`](https://github.com/gaokun3-dev/gaokun-android/blob/dev/device/huawei/gaokun3/prebuilt-boot/README.md)。这两个文件只用于让`recoveryimage`目标能够生成，不会进入设备。

`patches/apply.sh`可以重复运行，已应用的补丁会跳过。在源码树路径之后加`--check`（`bash device/huawei/gaokun3/patches/apply.sh . --check`）只检查、不修改源码树。`patches/`下的补丁修正的是OrangeFox自身的问题，与本机无关，被OrangeFox上游合入后即可删除。

## 三、文件说明

| 文件 | 作用 |
| --- | --- |
| `AndroidProducts.mk` | 声明唯一产物`twrp_gaokun3`与lunch名 |
| `twrp_gaokun3.mk` | 产品定义：`PRODUCT_NAME` / `PRODUCT_DEVICE` / `DEVICE_PATH` / 品牌型号 |
| `device-gaokun3.mk` | 产品内容：继承AOSP基础件、动态分区、Virtual A/B、recovery工具集、`TARGET_RECOVERY_DEVICE_DIRS` |
| `BoardConfig.mk` | 板级配置：架构、预编译内核与dtb、boot镜像格式、super尺寸、TWRP/OrangeFox全部开关 |
| `vendorsetup.sh` | OrangeFox的构建期环境变量（`FOX_*`），由`envsetup.sh`自动source |
| `twrp.fstab` | TWRP分区表。TWRP优先读`/etc/twrp.fstab`，不存在才退`/etc/recovery.fstab` |
| `twrp/recovery/root/init.recovery.gaokun3.rc` | 设备专用init片段，由`/init.rc`的`import /init.recovery.${ro.hardware}.rc`引入 |
| `twrp/recovery/root/system/etc/twrp.flags` | 分区在界面上的显示名与可用操作，安装到ramdisk的`/etc/twrp.flags` |
| `patches/` | 对OrangeFox `bootable/recovery`的补丁与应用脚本`apply.sh` |
| `prebuilt-boot/` | 预置内核与DTB（不入库） |

`twrp/`下的内容通过`TARGET_RECOVERY_DEVICE_DIRS`覆盖进`$(TARGET_RECOVERY_ROOT_OUT)`，这是TWRP设备树的通用机制，不需要额外的make规则。

## 四、本机硬件与内核带来的取舍

这些是本设备树的实际依据，改任何一个之前请先确认设备侧事实没有变。

### 分区布局（`/dev/block/by-name/`只有10项）

`EFI_system_partition`(p1)、`Microsoft_reserved_partition`(p2)、`Basic_data_partition`(p6)、`misc`(p9)、`metadata`(p10)、`boot_a`(p11)、`boot_b`(p12)、`super`(p13)、`userdata`(p14)，以及一个回环项`nvme0n1`。

**没有**`recovery`、`cache`、`dtbo`、`vbmeta`、`vendor_boot`、`persist`、`modem`、`bluetooth`、`dsp`、`efs*`、`vendor_dlkm`、`odm`。参考设备（如`sm84xx-common`、`mondrian`）的fstab与flags里这些条目全部不写，否则TWRP会去找不存在的节点并在分区列表里留下错误项。

### 显示（`1600x2560`，竖屏）

面板原生`1600x2560@32bpp`，`fb0`的`virtual_size`与`stride`分别是`1600,2560`与`6400`。内核cmdline里的`fbcon=rotate:1`只影响fbcon文本控制台，不改变`fb0`的几何，所以`TW_ROTATION := 0`（`OF_LANDSCAPE_MODE`会强制270，本机不能用）。

`TW_THEME`取`portrait_hdpi`——OrangeFox的`gui/theme/`下只有`common`、`extra-languages`、`portrait_hdpi`三个目录，取不到主题会让构建在`theme selection failed`处直接退出。

`TW_MAX_BRIGHTNESS := 4095`取自`/sys/class/backlight/ae96000.dsi.0/max_brightness`。注意**不要**定义`TW_NO_SCREEN_BLANK`：`minuitwrp/graphics_fbdev.cpp`的亮度分支用`snprintf(buf, 4, "%03d", TW_MAX_BRIGHTNESS/2)`只写3字节，`4095/2 = 2047`会被截成`"204"`。不定义它则走`FBIOBLANK`，亮度仍可由`data.cpp`的滑杆设置。

### framebuffer节点路径

`minuitwrp`硬编码`open("/dev/graphics/fb0")`。本机`fb`设备的sysfs name是`graphics/fb0`，ramdisk里的`system/etc/ueventd.rc`带`subsystem graphics` + `dirname /dev/graphics`规则，ueventd会自动建出`/dev/graphics/fb0`，`init.recovery.gaokun3.rc`里不需要手工`mknod`或`symlink`。

### `/dev/block/bootdevice`

TWRP大量硬编码`/dev/block/bootdevice/by-name/...`，而UEFI启动没有bootloader传`ro.boot.bootdevice`（`getprop`为空），无法照抄高通设备的`${ro.boot.bootdevice}`插值。`init.recovery.gaokun3.rc`里写死PCIe控制器路径`soc@0/1c20000.pcie`建立软链。

### 电池

内核与ramdisk都没有health HAL服务，`GetBatteryInfo()`取不到值。`TW_CUSTOM_BATTERY_PATH`指向`/sys/class/power_supply/gaokun-ec-battery`——设了这个变量会自动打开`TW_USE_LEGACY_BATTERY_SERVICES`，直接读sysfs。

### `/data`与内置存储

`/data`是**明文ext4，不加密**，所以`TW_INCLUDE_CRYPTO`、`TW_INCLUDE_FBE`都是`false`，`twrp.fstab`里也没有`fileencryption` / `metadata_encryption` / `keydirectory`。内置存储走`/data/media/0`，由TWRP的datamedia机制自动处理（不定义`RECOVERY_SDCARD_ON_DATA`）。

`/cache`分区不存在。TWRP的`TWFunc::get_log_dir()`在`/cache`不可写时会退到`/data`，不会崩。

### MTP

内核缺`CONFIG_USB_CONFIGFS_F_MTP` / `CONFIG_USB_CONFIGFS_F_PTP`，所以`TW_EXCLUDE_MTP := true`，USB只提供adb。

### Virtual A/B

`AB_OTA_UPDATER := true`，`system` / `system_ext` / `product` / `vendor`都在`super`里。`twrp.fstab`里这四条必须带`logical`（→`Is_Super = true`，走`Prepare_Super_Volume`建dm节点），只写`slotselect`不够。

`vendorsetup.sh`只启用Bash、sed和tar三个工具，Virtual A/B产品配置由`device-gaokun3.mk`继承。

`BoardConfig.mk`里**不要**设`OF_AB_DEVICE_WITH_RECOVERY_PARTITION`。`orangefox.mk`在`AB_OTA_UPDATER=true`时已自动置`FOX_AB_DEVICE := 1`；再设前者会额外定义`-DOF_AB_DEVICE_WITH_RECOVERY_PARTITION`，让`data.cpp`、`partitionmanager.cpp`、`twrp-functions.cpp`、`twrpRepacker.cpp`都去找本机不存在的`/recovery`分区。参考设备`mondrian`设了这一项，不要照抄。

### SELinux

`BOARD_KERNEL_CMDLINE`与Android树基本逐字一致，唯独`androidboot.selinux`取`permissive`。recovery用的是`bootable/recovery`自带的那套sepolicy，与Android侧`system/sepolicy`不是同一组域，本机也没有针对recovery域写过策略。先permissive保证能起来；要收紧成`enforcing`得先补齐恢复模式实际用到的规则并实测。

### 已废弃的变量

`fox_16.0`把一批旧名字改成了硬错误（`$(error ... is obsolete)`），照抄老设备树会直接构建失败。本设备树已避开：`FOX_USE_NANO_EDITOR`（nano现在默认从源码构建，要排除用`FOX_EXCLUDE_NANO_EDITOR=1`）、`FOX_USE_DMCTL`（改成`OF_USE_DMCTL`）、`OF_VIRTUAL_AB_DEVICE`（改成`FOX_VIRTUAL_AB_DEVICE`）、`OF_AB_DEVICE`、`OF_VANILLA_BUILD`、`TW_INCLUDE_INJECTTWRP`等。

## 五、验证

完整构建在同步了OrangeFox 12.1源码的Linux环境中进行。先确认`lunch twrp_gaokun3-eng`选中了`gaokun3`，再构建并检查ramdisk。设备树本身可以做以下检查：

- 语法：`grep -c $'\t' BoardConfig.mk`（AOSP makefile用空格缩进，应为0），`bash -n vendorsetup.sh`
- 分区表里出现的每个块设备都必须在设备上真实存在：
  ```sh
  adb shell ls -l /dev/block/by-name/
  ```
- `twrp.fstab`与`twrp/recovery/root/system/etc/twrp.flags`里同一挂载点的块设备必须一致（flags文件的条目会覆盖fstab的块设备）

上机方式见第一节。

## 六、已知限制

- **没有recovery分区**，recovery只能从ESP引导，无法用`fastboot flash recovery`。
- **只出ramdisk**，`recovery.img`的kernel与dtb段是预置件的拷贝，整镜像不可刷。
- `twrp.fstab`里`/data`写的是ext4明文；若将来设备改成FBE，需要同步改fstab与打开`TW_INCLUDE_CRYPTO`。
- 本机内核缺`CONFIG_USB_CONFIGFS_F_MTP`，MTP不可用。
- recovery的sepolicy未补齐，暂以`permissive`运行。
- 屏幕文本输出为8x16点阵字体（内核未开`CONFIG_FONTS`，无CJK字形），fbcon只能是ASCII；图形界面由TWRP自己的FreeType渲染，不受此限。
