# 功能与验证地图

当前标准入口是 `python main.py --demo`；统一验收入口是 `python scripts/verify.py --output <目录> --desktop`。修改入口、配置或证据格式时同步更新本表。

| 用户入口 | 操作与预期结果 | 证据 | 回归入口 |
|---|---|---|---|
| 任务输入 | 空白开始被阻止；填写目标后开始 | 提示、session.json | `tests/test_ui.py` |
| 下一步演示 | 主任务 → 必要绕路 → 偏航 → 返回 | 三态、轨迹、恢复卡片 | `tests/test_ui.py`, `scripts/render_demo.py` |
| 暂停 / 继续 | 计时冻结、停止新采集、保留会话目录 | status、事件数不丢失 | `tests/test_reliability.py`, `tests/test_ui.py` |
| 结束 / 新任务 | 已结束可导出；旧结果不混入新会话 | ended_at、generation 回归 | 同上 |
| 模型连接 | 缺密钥 / 未确认发送不能开启；更换服务商清除密钥 | 连接对话框 | `tests/test_ui.py`, `tests/test_reliability.py` |
| 实时护航 | 应用 / 标题稳定后采集；排除自身和副屏 | metadata / capture 测试 | `tests/test_windows_context.py`, `tests/test_event_detector.py` |
| 快速切窗 | 防抖；截图期间身份变化则丢弃 | capture 次数、无错配记录 | `tests/test_event_detector.py`, `tests/test_windows_context.py` |
| 模型失败 | 显示暂不可用、不写入偏航；有限重试 | error 计数、空 history | `tests/test_reliability.py`, `tests/test_ui.py` |
| 恢复线索 | 长时间偏航后仍指向最后有效轨迹 | anchor 内容 | `tests/test_reliability.py` |
| 更正所选判断 | 必填理由，保留原判断，刷新轨迹和恢复线索 | corrections.json、导出 | `tests/test_ui.py`, `tests/test_reliability.py` |
| 复制恢复线索 | 剪贴板含位置 / 线索 / 下一步 | 界面反馈、手动粘贴检查 | 手工验收 |
| 导出本次记录 | 保存原判断和更正；禁止覆盖内部存储 | JSON schema_version=1 | `tests/test_ui.py`, `tests/test_reliability.py` |
| Windows 通知 | 实时偏航、置信度 ≥ .75、间隔 ≥60 s | Policy 判定 | `tests/test_reliability.py`；真实系统通知仍需环境验证 |
| 小窗口 | 宽度 <1000 时隐藏侧栏、卡片纵向排列 | 06-compact.png | `scripts/render_demo.py`, `tests/test_ui.py` |
| 场景评测 | 36 例及混淆矩阵，失败计入分母 | baseline.json | `scripts/evaluate.py`, `tests/test_evaluation.py` |
| 打包 | 测试通过后生成完整 onedir 文件夹 | FlowGuard.exe、依赖许可证 | `scripts/build_windows.ps1`，启动后手工验收 |

## 配置入口

| 配置 | 作用 |
|---|---|
| `--demo` | 填入示例任务，选择交互演示 |
| `--data-dir` / `FLOWGUARD_DATA_DIR` | 本地文字会话根目录；CLI 优先 |
| `FLOWGUARD_LLM_PROVIDER` | openai / gemini |
| `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_BASE_URL` | OpenAI 兼容视觉接口；HTTPS 地址 |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini 视觉接口 |
| `FLOWGUARD_LLM_TIMEOUT` | 单次网络超时 1–120 秒，默认 30 秒 |
| `--foundation` | 兼容早期底座验收；会做真实本地截图，不上传 |

## 手工验收顺序

1. 启动，尝试空任务，再开始示例；确认没有凭空产生真实模型结果。
2. 暂停，等待，确认计时和轨迹冻结；继续后还是同一会话。
3. 连续点下一步，核对必要绕路 / 偏航 / 返回和恢复线索。
4. 选中轨迹，更正为必要绕路并写理由；导出后核对原判断仍存在。
5. 结束，导出，开始不同目标；核对旧轨迹不混入新任务。
6. 调整窗口大小、使用 Tab / Ctrl+Enter；查看连接对话框的必填与发送说明。
7. 使用自有密钥时，在主屏工作窗口验证实时采集、失败提示、通知冷却和暂停。该项需要真实模型服务，本轮未完成。
