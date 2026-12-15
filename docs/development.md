# 开发和打包

[回到安装说明](../README.md) · [测试记录](testing.md) · [English](english.md)

使用 Python 3.10 或更新版本。生成、测试和打包只需要标准库。命令都在仓库根目录执行，以下示例使用 PowerShell。

## 没有安装游戏时

```powershell
python -X utf8 -m unittest -v test_runtime test_agency test_package
python -X utf8 sandbox.py
python -X utf8 package_mod.py
```

行为测试读取 `release` 中的实际脚本，使用简化的初始条件。`sandbox.py` 会列出均衡和军改优先路线的模拟日期。打包程序核对路径、描述文件、脚本和语言文件后，将 18 个游戏文件与 MIT 许可写入 `dist` 下的 ZIP，并打印 SHA-256。它不会把文件安装进游戏目录。

## 从本机游戏数据生成

用 Steam 的“浏览本地文件”找到包含 `launcher-settings.json` 的游戏安装目录，按提示粘贴该目录的路径。测试会读取原版科技、国策、历史数据和游戏随附的脚本文档。

```powershell
$env:HOI4_GAME = Read-Host 'HOI4 游戏安装目录'
python -X utf8 build.py
python -X utf8 -m unittest discover -v
python -X utf8 package_mod.py
git diff --stat -- release
```

也可以单次执行 `python -X utf8 build.py --game "游戏安装目录"`。这个参数只对本次生成有效。要运行数据库测试，仍需设置 `HOI4_GAME`。未设置时，`unittest discover` 会明确跳过 10 项数据库测试。

生成器会改写仓库的 `release`。原版数据只从本机读取。请在生成前保存自己的修改。清理意外文件时先检查它们的来源。游戏补丁可能改变前置、互斥或成本，跨版本时请重审规则和实际游戏表现，再更新支持版本。

## 怎样修改策略

| 文件 | 用途 |
| --- | --- |
| [plan.py](../plan.py) | 国策候选及顺序、额外门槛、科研项目、顾问、工厂地区、产线批次和情报局升级表 |
| [engine.py](../engine.py) | 每日触发、国家资格、内部计时、政治点和科研槽预算 |
| [management.py](../management.py) | 政治决策、普通建造队列和新产线 |
| [agency.py](../agency.py) | 情报局建局和升级、民工占用与释放、可招募名额检查 |
| [panel.py](../panel.py) | 决议按钮、状态显示与中英文文本 |
| [clause.py](../clause.py) | 读取本项目需要的脚本结构，保留重复键和顺序 |
| [build.py](../build.py) | 校验游戏版本并生成两个描述文件、脚本与本地化 |
| [sandbox.py](../sandbox.py) | 用简化环境执行发布脚本，检查逐日行为 |
| [package_mod.py](../package_mod.py) | 验证文件清单并生成可直接解压的 ZIP |

修改国策或科技顺序时，注意持久变量使用数字索引。改变索引含义会影响旧档中的进度。先用新档测试，再决定是否要做存档迁移。新增文件时，同步修改打包清单与独立测试清单。游戏脚本使用 LF，两个 `.yml` 本地化文件保留 UTF-8 BOM。

## 提交改动

欢迎提交 [Issue](https://github.com/ManYmf/hoi4-france-cabinet/issues) 或 Pull Request。请说明解决的具体问题、游戏版本和运行过的测试，逻辑修改尽量附上能复现问题的测试。仓库保留可直接安装的生成结果，修改生成器后请同步检查 `release` 的差异。不要提交本机游戏文件、存档、启动器数据库、个人路径或未脱敏的日志。
