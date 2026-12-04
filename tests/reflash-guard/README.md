# 自动回刷看门狗回归

`check-reflash-guard.py` 用来回归 review 第 1 条：OrangeFox 装完 ROM 后会把自身写回 `boot_a`/`boot_b`，而本机没有 recovery 分区，boot 槽里是系统自己的 Android 启动镜像。设备树用 `OF_NO_REFLASH_CURRENT_ORANGEFOX` 加补丁把那段自动调用编译掉。

## 它验证什么

从 `bootable/recovery/orangefox.cpp` 里取出「Virtual A/B compensations」到 `PartitionManager.Update_System_Details()` 之间那段，套上桩件后在有无该宏两种编译选项下各跑一次，比对 `twrpRepacker::Flash_Current_Twrp` 的调用次数。

桩件里的 `tw_auto_reflashtwrp` 取 1，对应机上已存的持久值。这一点是关键：`DataManager::LoadValues()` 先 `SetDefaultValues()` 再 `mPersist.LoadValues()`，所以机上已有的 `tw_auto_reflashtwrp=1` 会盖过编译期默认值。仅改默认值不足以阻止回刷，必须让调用点本身在编译期消失。

用例与期望：

| 用例 | `tw_auto_reflashtwrp` | `IsRecoveryOverwritten()` | 无宏 | 有宏 |
|---|---|---|---|---|
| 持久值为1且boot已变 | 1 | true | 1 次 | 0 次 |
| 持久值为1但boot未变 | 1 | false | 0 次 | 0 次 |
| 持久值为0但boot已变 | 0 | true | 0 次 | 0 次 |

脚本只在内存里计数，不读写任何分区，也不接触设备。

## 两段执行

1. 静态段：核对取出的片段里 `Flash_Current_Twrp` 确实位于 `OF_NO_REFLASH_CURRENT_ORANGEFOX` 的 `#ifndef` 块内，且 `#ifndef` 有配对的 `#endif`。不需要编译器。
2. 编译段：把片段套上桩件编译并运行上面的用例表。需要 C++ 编译器。

本机（Windows 开发机）没有 C++ 编译器，只能跑到静态段，退出码 3。CI 里用 `--require-compiler` 强制要求编译段，缺编译器即失败。

## 用法

```sh
# 在OrangeFox源码树根目录
python3 device/huawei/gaokun3/tests/reflash-guard/check-reflash-guard.py --require-compiler .

# 或直接指定文件，便于在没有完整源码树时核对
python3 check-reflash-guard.py --source /path/to/orangefox.cpp
```

退出码：0 通过；1 不符；2 用法错误；3 缺编译器且未加 `--require-compiler`。

CI 里由 `.github/workflows/build-orangefox.yml` 的 `Check automatic reflash guard` 步骤执行，位置在补丁应用之后、设备树铺设之前。

## 边界

这条回归验证的是「定义宏之后调用点不再存在」，属于编译期性质。它不能替代真机验收：装一次含 payload 的 ROM 包之后 `boot_a`/`boot_b` 是否真的没被改写，仍需在设备上比对摘要。真机验证尚未执行。
