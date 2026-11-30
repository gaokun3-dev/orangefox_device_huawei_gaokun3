# AGENTS.md

华为MateBook E Go（`gaokun3`，`SC8280XP`）的OrangeFox Recovery设备树；Android设备树见[gaokun-android](https://github.com/gaokun3-dev/gaokun-android)。本机从ESP加载独立ramdisk启动recovery，产物取自`recovery.img`的ramdisk段。

## 修改与核查

- 引用OrangeFox、TWRP或内核的变量、宏、属性与路径前须对照对应源码树核实；未上机测试的改动如实注明。
- 本机默认由`gk3boot`从`boot_a`/`boot_b`启动，须禁用OrangeFox自动重刷`/boot`，避免覆盖系统启动镜像；配置与脚本中不得出现本机绝对路径或本地参考目录。
- `patches/`存放针对OrangeFox `bootable/recovery`的补丁，使用`git format-patch -N`生成，英文标题与正文，附`Origin:`与`Upstream-Status:`标签，上游合入后删除。
- 提交前检查：`grep -n $'\t' *.mk`、`bash -n vendorsetup.sh patches/apply.sh`、`bash patches/apply.sh <源码树> --check`。

## 用语、注释与提交

- **语言与用语**：文档、注释与提交信息使用标准简体中文书面语（`patches/*.patch`与运行时日志用英文），不用口语、网络语或拟人表达（如“打挂”“不会崩”“大声报错”）。
- **排版与符号**：中文与英文、数字、行内代码之间不加空格；文档、注释与脚本输出不使用emoji、装饰符号（如`⚠️`、`⇒`、`✓`、`✗`）、`【】`与`「」`（中文引号用“”），注释内不使用Markdown加粗。
- **注释边界**：只说明非显而易见的硬件事实或构建/框架约束；引用上游源码只写文件路径与符号名，不写具体行号；不解释基础语法，不在多个文件重复写同一段说明。
- **提交信息**：标题采用“模块：简明摘要”，正文说明修改原因与验证情况。
