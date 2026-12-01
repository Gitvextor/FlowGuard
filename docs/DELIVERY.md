# 本轮交付与验证

本轮基于远端 main 的 `113e549044b5f2f01905172d940b3774c0757d9a`，将已有 FlowGuard 底座和初版三态能力完善为可运行、可演示、可审计的 Windows 桌面 MVP。

## 已交付

- 重构工作台视觉与布局，补齐显式演示 / 实时模式、连接确认、暂停继续、结束、失败反馈和小窗口适配。
- 加强会话与线程隔离：暂停 / 替换后的迟到结果丢弃；后台推理不会阻塞暂停；只保留最新待处理上下文。
- 增加截图前后身份核验和主显示器检查，避免标题与截图错配。
- 本地 JSON 原子写入、损坏记录提示、更正审计、完整导出、长期偏航后的有效恢复线索。
- 高置信度偏航通知与冷却、有限失败重试；失败不写成偏航。
- 统一验收命令、依赖锁定、Windows CI 定义、图标与依赖声明、本地可执行构建。
- 36 例合成场景、可复跑对照、真实模型评测入口，以及组员互评问卷和证据表。

## 本机已运行

环境：Windows，Python 3.13.11，PyQt6 6.12.1；确切依赖以 `requirements-lock.txt` 为准。

| 验证 | 结果与解释 |
|---|---|
| 单元 / 集成 / Qt 交互回归 | 60 项通过；覆盖状态机、错误路径、并发竞争、存储和界面 |
| 静态检查 | Ruff 的语法与 F 类检查通过 |
| 本地截图底座 | 真实屏幕 JPEG、内存压缩、mock 管线、文字存储通过；不上传截图 |
| 场景对照 | 17/36，47.22%，macro-F1 0.3730；这是应用名规则对照，不是模型结果 |
| 界面渲染 | 实际 Qt 控件渲染 6 张图，核对中文、三态、恢复卡片和窄窗口 |
| 原生窗口逐步操作 | 最终 exe 已通过开始、三态切换、更正理由输入 / 键盘选态 / 保存、暂停计时冻结、继续、结束及原生文件对话框导出；磁盘和导出均保留 4 条原判断和 1 条更正 |
| 本地打包 | PyInstaller onedir 构建成功；最终 exe 已实际启动并完成上述交互，包含自有图标和依赖许可文件 |

完整本机证据位于 `D:\jianglingtian\flowguard\verification`；真实窗口演示的文字记录位于 `D:\jianglingtian\flowguard\manual-sessions`。最终打包版的会话位于 `D:\jianglingtian\flowguard\packaged-sessions`，人工操作清单位于 verification/manual-ui.json。它们是本机路径，不是仓库中可下载的远端附件。仓库保留示例截图与实际基线结果。

## 本轮未验证

没有使用真实 API Key 调用视觉模型；未声称准确率提升、优于 INA 或提高人的专注力。原生导出已完成手工验收；复制按钮及剪贴板字段通过 Qt 集成检查，尚未完成向外部应用粘贴的手工验收。系统通知策略经过测试，真实 Windows 通知是否展示还受系统设置影响。没有进行第二台电脑、完整多显示器配置或长期运行测试。远端 CI 的执行状态与产物以 [GitHub Actions](https://github.com/Gitvextor/FlowGuard/actions/workflows/verify.yml) 为准。

同一应用和标题下的内容变化不会触发新分析。恢复线索来自记录中的标题与摘要，不能保证定位到文档光标或代码行。会话活动秒数不是有效专注时长。旧会话保留在磁盘，但重启后暂不支持从界面重新打开。

构建为本地未签名版本，未公开发布；项目和 PyQt6 的组合分发许可需要在公开发包前明确，详见 THIRD_PARTY_NOTICES。源码与上游版权声明已保留。本轮没有修改 `third_party/INA` 或稳定模型字段。

## 复跑

```powershell
python scripts/verify.py --output D:\jianglingtian\flowguard\verification --desktop
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1 -Python D:\jianglingtian\flowguard\.venv\Scripts\python.exe
```

操作地图见 [FEATURE_MAP](FEATURE_MAP.md)，评价口径见 [PEER_REVIEW](PEER_REVIEW.md)，模型评测入口见 [evaluation](../evaluation/README.md)。

本轮最终 exe 的 SHA-256：`21b51dec7569665e0be3357f15858fe9e5bf2648706487951911113308947319`。源码更新见 [仓库提交历史](https://github.com/Gitvextor/FlowGuard/commits/main/)。
