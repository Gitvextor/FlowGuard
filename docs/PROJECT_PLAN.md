# 项目当前状态

当前已完成 Windows 桌面 MVP 的主要闭环，后续重点是模型与用户效果验证。

| 里程碑 | 状态 | 证据 |
|---|---|---|
| 稳定数据模型、截图、存储和 API 底座 | 已有底座，本轮加强校验与存储安全 | app/core、tests |
| Windows 上下文和事件触发 | 已集成，本轮补采集竞争与主屏边界 | app/context、功能地图 |
| 三态分类与恢复线索 | 已集成；真实模型效果未测 | app/ai、离线错误路径测试 |
| 原生界面与会话体验 | 已重构并真实操作 | docs/images、交付说明 |
| 更正、审计、导出、通知策略 | 已实现并离线验证 | tests/test_reliability.py |
| 可复现验证和本地 Windows 打包 | 已运行 | scripts/verify.py、build_windows.ps1 |
| 真实模型 36 场景评测 | 待自有 API Key 运行 | evaluation/README.md |
| 真人任务实验与组员互评 | 问卷和协议已备好，尚未收集数据 | docs/PEER_REVIEW.md |
| 第二台机器和系统通知实测 | 待验证 | docs/DELIVERY.md |

早期 HANDOFF、开题讲稿和项目 brief 保留为历史规划，不代表当前功能缺失情况。当前验收以 README、FEATURE_MAP 和 DELIVERY 为准。
