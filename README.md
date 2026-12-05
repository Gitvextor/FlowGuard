# FlowGuard · 任务护航

理解必要的绕路，给回来留一条线索。面向 Windows 的任务上下文助手：声明目标，识别主任务 / 必要绕路 / 可能偏航，并从已有轨迹生成 Resume Anchor。

![FlowGuard 演示界面](docs/images/dashboard.png)

**当前交付：可运行的原生桌面应用、独立 Windows 打包脚本、60 项回归测试、36 个合成评测场景。** 演示不采集屏幕；实时模式需要用户自己的视觉模型 API Key 和截图发送确认。尚未完成真实模型评测或真人效果实验。

## 立即体验

Windows / Python 3.13（本机验证版本）。依赖和构建产物建议放在 D 盘：

```powershell
python -m venv D:\jianglingtian\flowguard\.venv
& D:\jianglingtian\flowguard\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
& D:\jianglingtian\flowguard\.venv\Scripts\python.exe main.py --demo --data-dir D:\jianglingtian\flowguard\sessions
```

点击“开始护航”，按绿色按钮依次查资料、看娱乐视频、返回代码。返回时，恢复卡会列出中断前的工作位置、最近的相关线索和当前窗口。暂停后继续会保留同一会话。选中轨迹可以更正判断、填写理由，结束后仍可导出 JSON。

`python main.py` 也会打开桌面应用，初始选择安全的交互演示。`--ui` 保留兼容；`--foundation` 运行早期底座验收。

## 使用真实模型

1. 切换到“实时护航”，写下具体任务。
2. 点击“模型连接”，填写 OpenAI 兼容接口或 Gemini 的密钥、视觉模型和地址，阅读并确认截图发送说明。
3. 开始后切换到**主显示器**上的工作窗口。应用 / 标题稳定变化后才分析，同一上下文不重复请求。

也可复制 `.env.example` 为项目根目录的 `.env`；打包版读取 `FlowGuard.exe` 同目录的 `.env`。已有环境变量优先，界面填写的密钥不写盘。配置密钥仍需在界面确认截图发送。

截图仅在内存处理，实时模式会将主屏截图、任务和窗口标题发送到所选模型服务。文字轨迹默认位于 `~/.flowguard/sessions`，可用 `--data-dir` 或 `FLOWGUARD_DATA_DIR` 更改。暂停停止新采集；已发出的网络请求无法撤回，迟到结果不会进入已暂停或替换的会话。

## 已落地的行为

- 三态判断与依据；必要绕路不触发偏航通知。
- 高置信度偏航才发系统提醒，60 秒冷却；低置信度保留可更正的判断。
- 恢复线索取自完整历史中的有效工作轨迹，长时间偏航不会把最后工作位置挤掉。
- 后台推理、最新上下文排队、有限重试，网络失败不冒充偏航。
- 原子写入、暂停 / 继续 / 结束、人工更正审计、完整会话导出。
- 缩小窗口时自动切换纵向布局，支持键盘操作和 `Ctrl+Enter` 开始 / 暂停。

## 复现与打包

```powershell
python scripts/verify.py --output D:\jianglingtian\flowguard\verification --desktop
python scripts/evaluate.py --mode baseline --output D:\jianglingtian\flowguard\baseline.json
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1 -Python D:\jianglingtian\flowguard\.venv\Scripts\python.exe
```

统一验收产生测试日志、指标 JSON、界面截图和验证清单。`--desktop` 额外做本地真实截图冒烟测试，截图不保存、不上传。Windows CI 使用同一入口，执行状态与产物见 [GitHub Actions](https://github.com/Gitvextor/FlowGuard/actions/workflows/verify.yml)。

打包默认输出 `D:\jianglingtian\flowguard\release\dist\FlowGuard\FlowGuard.exe`。请保留整个 `FlowGuard` 文件夹；不是只复制 exe。本轮为本地未签名构建，未发布安装包。

## 评审入口

| 你要看什么 | 文件 |
|---|---|
| 用户入口 → 操作 → 证据 → 测试 | [功能地图](docs/FEATURE_MAP.md) |
| 已完成与验证边界 | [交付说明](docs/DELIVERY.md) |
| 工作量、创造性和个人贡献问卷 | [组员互评材料](docs/PEER_REVIEW.md) |
| 评测口径及真实模型命令 | [场景评测](evaluation/README.md) |
| 数据流、线程与存储约束 | [架构](docs/ARCHITECTURE.md) |
| 论文依据、设计参考与复用范围 | [设计与出处](docs/DESIGN.md) |

## 范围与出处

本项目针对单主屏的上下文切换；同一应用和标题下的内容变化不会触发新分析。事件计数不等于专注时间，模型置信度未经校准。系统通知展示受 Windows 勿扰设置影响。没有做 URL 追踪、OCR、键鼠接管、模型训练或跨设备同步。

参考 CHI 2026 的 [Intentionality-supportive AI (INA)](https://intentassistant.github.io/)。完整上游代码固定于 `third_party/INA`，保留原始 MIT 许可。主动适配的文件和边界见 [第三方声明](THIRD_PARTY_NOTICES.md)；论文作者的实验数据不属于 FlowGuard 的效果证据。原创和既有代码许可范围见 [LICENSE](LICENSE)。
