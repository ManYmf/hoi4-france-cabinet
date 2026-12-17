# 开发和打包

[回到安装说明](../README.md) · [测试记录](testing.md) · [English](english.md)

使用 Python 3.10 或更新版本。生成、测试和打包只需要标准库。命令都在仓库根目录执行，以下示例使用 PowerShell。

## 没有安装游戏时

```powershell
python -X utf8 -m unittest discover -v
python -X utf8 sandbox.py
python -X utf8 package_mod.py
```

行为测试读取 `release` 中的实际脚本，使用简化的初始条件。`sandbox.py` 会列出法国均衡和军改优先路线的模拟日期。打包程序核对路径、描述文件、脚本和语言文件后，将 38 个游戏文件与 MIT 许可写入 `dist` 下的 ZIP，并打印 SHA-256。它不会把文件安装进游戏目录。

## 从本机游戏数据生成

用 Steam 的“浏览本地文件”找到包含 `launcher-settings.json` 的游戏安装目录，按提示粘贴该目录的路径。测试会读取原版科技、国策、历史数据和游戏随附的脚本文档。

```powershell
$env:HOI4_GAME = Read-Host 'HOI4 游戏安装目录'
python -X utf8 build.py
python -X utf8 -m unittest discover -v
python -X utf8 package_mod.py
git diff --stat -- release
```

也可以单次执行 `python -X utf8 build.py --game "游戏安装目录"`。这个参数只对本次生成有效。要运行数据库测试，仍需设置 `HOI4_GAME`。未设置时，`unittest discover` 会列出跳过的数据库测试。

生成器会改写仓库的 `release`。原版数据只从本机读取。请在生成前保存自己的修改。清理意外文件时先检查它们的来源。游戏补丁可能改变前置、互斥或成本，跨版本时请重审规则和实际游戏表现，再更新支持版本。

## 怎样修改策略

| 文件 | 用途 |
| --- | --- |
| [campaigns.py](../campaigns.py) | 六国优先级、最早启动日、改线判据、外交标记及战时优先事项 |
| [national.py](../national.py) | 读取玩家本地国策前置、跳过条件与工期，生成选择、等待与结算逻辑 |
| [diplomacy.py](../diplomacy.py) | 直接参战与支援伙伴的日期、目标、外交关系和冷却，以及国共的外援联络 |
| [policies.py](../policies.py) | 顾问、经济与征兵法、国会游说、偏执、整军和战争债券 |
| [economies.py](../economies.py) | 可用地区、建造队列、基建和扩槽、军工产线与船坞补单 |
| [research.py](../research.py) | 六国科研组、前置、DLC、槽位和单项工时 |
| [world.py](../world.py) 与 [world_panel.py](../world_panel.py) | 玩家身份与资格、每日调度、模块开关、阶段指引与双语面板 |
| [plan.py](../plan.py) | 法国路线、工厂与生产方案、通用装备和情报局升级表 |
| [engine.py](../engine.py) | 脚本格式化函数、法国每日触发、计时和科研槽预算 |
| [management.py](../management.py) | 共用扣费与队列检查，法国国内决策和生产 |
| [agency.py](../agency.py) | 情报局建局和升级、民工占用与释放、可招募名额检查 |
| [panel.py](../panel.py) | 法国面板、共用情报局开关与文本 |
| [clause.py](../clause.py) | 读取本项目需要的脚本结构，保留重复键和顺序 |
| [build.py](../build.py) | 校验游戏版本并生成两个描述文件、脚本与本地化 |
| [sandbox.py](../sandbox.py) | 用简化环境执行发布脚本，检查逐日行为 |
| [test_historical.py](../test_historical.py)、[test_policies.py](../test_policies.py) 与 [test_catalogue.py](../test_catalogue.py) | 六国运行、决议扣费和游戏数据库交叉核验 |
| [test_horizon.py](../test_horizon.py) | 六条路线各运行九年，核对完整工期与支付，额外原版可用条件采用有利输入 |
| [package_mod.py](../package_mod.py) | 验证文件清单并生成可直接解压的 ZIP |

修改国策或科技顺序时，注意持久变量使用数字索引。改变索引含义会影响旧档中的进度。先用新档测试，再决定是否要做存档迁移。新增文件时，同步修改打包清单与独立测试清单。游戏脚本使用 LF，两个 `.yml` 本地化文件保留 UTF-8 BOM。

## 维护六国路线

可单独运行 `python -X utf8 test_horizon.py` 查看六国在理想可用条件下的国策结算顺序。程序使用实际的前置、互斥、日历门槛、战时插队和计时规则，假定资源充足、无原版跳过且其余可用条件成立。只用它检查排程，不能据此预测一局游戏的完成日期。

1. 每条路线只匹配一棵列明的原版树。添加国策时检查每组前置至少有一个可达的父项，避免把互斥的分支同时排入计划。可能被自动跳过的国策不能当作玩家主动改线的证据。
2. 将主动引发重要外交的国策加入相应路线的 `foreign` 名单。除了检查直接奖励，还应检查原版事件和隐藏效果。直接参战必须分别测试有效窗口、无目标、条约冲突、用户关闭权限和过期路径。
3. 国策结算调用游戏本身的效果。不要把原版事件、奖励脚本或素材复制进仓库。增加科研项目时核对年份、互斥、父项、DLC 和双语名称。改进计费逻辑时同时测试原版已扣费和未扣费两种情况。
4. 用真实游戏复核重点节点。离线环境对可用性、条约、政治点和施工仅提供有限的输入，无法代替其他国家的实际决定。检查暂停、恢复、手动国策、科研槽占用和国家失去资格后的状态。

## 提交改动

欢迎提交 [Issue](https://github.com/ManYmf/hoi4-france-cabinet/issues) 或 Pull Request。请说明解决的具体问题、游戏版本和运行过的测试，逻辑修改尽量附上能复现问题的测试。仓库保留可直接安装的生成结果，修改生成器后请同步检查 `release` 的差异。不要提交本机游戏文件、存档、启动器数据库、个人路径或未脱敏的日志。
