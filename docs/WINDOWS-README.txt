FlowGuard · Windows 本地体验版

双击 FlowGuard.exe 打开。请保留整个文件夹（包括 _internal），不要只复制 exe。
不需要安装 Python。当前构建未经数字签名，未发布到应用商店。

快速体验：填入示例任务 → 开始护航 → 查资料 → 看娱乐视频 → 返回代码查看恢复卡。
依次查看：主任务、必要绕路、可能偏航、返回任务。
暂停和继续保留当前会话；选中轨迹可更正；结束后可以导出 JSON。

演示不采集屏幕，也不代表模型能力。
实时模式：选择实时护航，在模型连接中填写自有视觉模型服务密钥并确认截图发送。
实时模式仅支持主显示器，截图在内存处理，传输到所选模型服务；文字轨迹保存在本机。
界面填写的密钥不写盘；也可将 .env.example 复制成 .env 并自行配置。

默认记录目录：用户目录下的 .flowguard/sessions。
可使用：FlowGuard.exe --demo --data-dir D:\jianglingtian\flowguard\sessions

完整说明见 docs/DELIVERY.md 和 docs/FEATURE_MAP.md。
本地源代码位于项目工作区。此构建未完成第二台机器验证或真实模型效果实验。
依赖许可见 dependency-licenses；上游与仓库许可见 LICENSE、THIRD_PARTY_NOTICES.md。
