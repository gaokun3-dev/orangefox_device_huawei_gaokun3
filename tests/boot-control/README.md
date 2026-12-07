# HIDL boot control成品检查

OrangeFox12.1的`update_engine_sideload`使用HIDL boot control。设备的Android17系统提供AIDL服务，recovery需自行携带AOSP的`android.hardware.boot@1.2-impl.recovery`，不能依赖已安装ROM提供passthrough实现。

## 镜像检查

```sh
python3 tests/boot-control/check-ramdisk.py ramdisk-recovery.cpio
```

也可传入gzip压缩的`ramdisk.img`。检查器直接读取newc归档，检查64位实现库的路径、AArch64架构、`HIDL_FETCH_IBootControl`动态导出符号、1.2接口依赖、服务执行权限及传递依赖，以及同一init服务块中未注释的1.0/1.1/1.2接口声明。依赖仅接受`system/lib64`，并断言成品的recovery链接器搜索路径与此一致。CI在上传产物前执行此检查，缺失即失败。

用真实成品的内存变异验证检查器，无需解包写入或接入设备：

```sh
python3 tests/boot-control/test-check-ramdisk.py ramdisk-recovery.cpio
```

检查器要求ELF保留节头；无节头时明确拒绝，不能据此认定该库在动态链接器中不可加载。

旧版`37523b2`产物执行结果：

```text
FAIL: Missing HIDL passthrough implementation: system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so
```

通过只证明成品具备所检查的加载条件。HIDL运行时注册、动态链接命名空间和实际OTA仍须真机验证。

## 真机验证

1. 启动修复镜像前，只读采集`misc`前64KiB，核对偏移2048处32字节BCAB的CRC、槽位数，以及偏移32768处64字节Virtual A/B消息的版本与magic。AOSP HAL初始化遇到无效元数据时可能重建消息，因此不能把`bootctl`查询一概视为无写入。
2. 在OrangeFox中检查`bootctl hal-info`、`get-number-slots`、`get-current-slot`、`get-active-boot-slot`与`get-snapshot-merge-status`。要求HIDL1.2可用，当前槽与`ro.boot.slot_suffix`一致，启动后的`misc`相关区域符合预期。
3. 检查`init.svc.boot-hal-1-2`及日志，确认服务稳定、无`Error getting bootctrl HIDL module`。同时核对1.0/1.1旧服务未抢占实例。
4. 获得刷写授权后，安装已校验的完整ROM包；保存`recovery.log`，确认payload完成、目标槽切换、首次开机与快照合并通过，再验四卷挂载和自动回刷守卫。通过初始化不能代替完整刷包验收。

## 实现依据

[LineageOS19.1的HIDL1.2默认实现](https://github.com/LineageOS/android_hardware_interfaces/tree/136a86ded4734dc0c330074f576fa563d9f083e4/boot/1.2/default)已有全部11个接口：1.0的8个、1.1的快照状态读写和1.2的活动槽查询。模块支持recovery变体，实际库名为`android.hardware.boot@1.0-impl-1.2.so`。
