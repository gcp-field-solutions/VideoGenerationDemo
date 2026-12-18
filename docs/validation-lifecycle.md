# 模型生命周期更新验证（2026-12-18）

本轮范围：模型入口与官方生命周期更新；保留原有语种、鉴权方式与核心工作流。

- 官方状态和日期的数据源：`static/model-lifecycle.json`；日期语义由 `docs/model-lifecycle.schema.json` 限定。
- 离线回归命令：`python -m unittest discover -s tests -q`。
- 实际通过：62 项；无付费生成测试。
- 本轮新增检查包括模型入口覆盖、平台隔离、日期语义、静态页与资源路由。
- 视频生命周期页已用真实浏览器查看中/英/日三语、搜索和 390px 窄屏；页面宽度 390px，表格局部横向滚动。截图位于 `docs/screenshots/`。

Cloud Run revision、线上验收与真实 API 调用结果在部署完成后另行记录。离线通过不能证明账号配额、区域权限或云端生成成功。

- 3.8 请求参数迁移：文本优化与结构化建议改用 `thinkingLevel=LOW`，不再发送 2.5 的 `thinkingBudget=0`；新增三项适配器回归检查。官方依据：https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash
