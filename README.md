# OrangeFox Recovery设备树（`gaokun3`）

华为MateBook E Go（`gaokun3`，`SC8280XP`）的OrangeFox Recovery设备树，对应`fox_12.1`分支。Android设备树见[gaokun-android](https://github.com/gaokun3-dev/gaokun-android)。

本机以独立ramdisk从ESP启动recovery，启动时复用对应槽位已有的内核与DTB，构建完成后从`recovery.img`中提取ramdisk段使用。

## 构建

1. 同步OrangeFox 12.1源码树，将本仓库克隆至`device/huawei/gaokun3`并应用补丁：

```sh
git clone https://gitlab.com/OrangeFox/sync.git orangefox-sync
(cd orangefox-sync && ./orangefox_sync.sh --branch 12.1 --path "$HOME/fox_12.1")
cd "$HOME/fox_12.1"

git clone -b fox_12.1 https://github.com/gaokun3-dev/orangefox_device_huawei_gaokun3.git device/huawei/gaokun3
bash device/huawei/gaokun3/patches/apply.sh .
```

2. 按gaokun-android的[`prebuilt-boot/README.md`](https://github.com/gaokun3-dev/gaokun-android/blob/dev/device/huawei/gaokun3/prebuilt-boot/README.md)准备内核与DTB，放入`device/huawei/gaokun3/prebuilt-boot/vmlinuz.efi`与`device/huawei/gaokun3/prebuilt-boot/dtb/gaokun3.dtb`。

3. 构建`recoveryimage`：

```sh
source build/envsetup.sh
lunch twrp_gaokun3-eng
mka recoveryimage
```

`patches/apply.sh`可重复执行，附加`--check`参数可仅检查补丁状态。
