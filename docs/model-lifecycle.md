# Model lifecycle / 模型生命周期 / モデルのライフサイクル

核查 / Checked: **2026-12-18**. [Demo 页面 / Open page](/models).

GA/Preview describes launch stage, independently of deprecation. “Not before” is a lower bound, not a promised shutdown date. “Unannounced” means no official date was found, never “will not retire”. Cloud and Developer API lifecycles differ. This is a dated documentation snapshot, not a live availability probe.

GA/Preview 与弃用状态分开记录；“不早于”并非确定关停日；“未公布”不等于永不下架。Cloud 与 Developer API 分开核对。此表是有日期的文档快照，不代表账号实测。

| Model | API | Stage | Status | Retirement | Replacement | Integrated | Notes / 官方依据 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemini-omni-1.2-flash` | Gemini platform · Interactions · ADC | GA | active | ≥ 2027-11-05 | — | Yes | 保留现有默认与能力：生成/编辑、续写、4K 放大。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/model-versions) [Source 2](https://docs.cloud.google.com/gemini/platform/models/gemini/omni-1-2-flash) |
| `gemini-omni-1.1-flash-preview` | Gemini platform · Interactions · ADC | Preview | deprecated | 2027-01-28 | gemini-omni-1.2-flash | Yes | 保留旧作品来源识别；新任务推荐 1.2。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/gemini/omni-1-1-flash) |
| `gemini-3.8-flash` | Gemini platform · GenerateContent · ADC | GA | active | ≥ 2027-09-02 | — | Yes | 提示词优化的新默认。现有部署的环境变量优先，部署时也需迁移。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/model-versions) |
| `gemini-2.5-flash` | Gemini platform · GenerateContent · ADC | GA | retired | 2026-10-20 | gemini-3.8-flash | Reference only | 旧提示词优化默认已退役，修正配置和部署脚本。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/model-versions) |
| `veo-3.1-generate-001` | Gemini platform · predictLongRunning · ADC | GA | active | ≥ 2027-05-04 | — | Yes | 新增 /veo 独立工作台；复用现有工作区、GCS、播放和导出；按模型限制图像参考与分辨率。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/veo/3-1-generate) |
| `veo-3.1-fast-generate-001` | Gemini platform · predictLongRunning · ADC | GA | active | ≥ 2027-05-04 | — | Yes | 新增 /veo 独立工作台；复用现有工作区、GCS、播放和导出；按模型限制图像参考与分辨率。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/veo/3-1-generate) |
| `veo-3.1-lite-generate-001` | Gemini platform · predictLongRunning · ADC | Preview | active | Unannounced / 未公布 | — | Yes | 新增 /veo 独立工作台；复用现有工作区、GCS、播放和导出；按模型限制图像参考与分辨率。 [Source 1](https://docs.cloud.google.com/gemini/platform/models/veo/3-1-generate) |

## 本轮更新 / Updates

- 视频主模型已是 Omni 1.2 GA，保留现有实现。 / The video model is already Omni 1.2 GA; existing implementation retained. / 動画モデルは既に Omni 1.2 GA。既存実装を維持。
- 标注 Omni 1.1 Preview 的 2027-01-28 退役日。 / Show Omni 1.1 Preview retirement on 2027-01-28. / Omni 1.1 Preview の廃止日 2027-01-28 を表示。
- 修复仍引用已退役 2.5 Flash 的提示词优化默认值。 / Replace the retired 2.5 Flash default used for prompt enhancement. / プロンプト改善の廃止済み 2.5 Flash 既定値を更新。

数据真源 / Source of truth: `static/model-lifecycle.json`; schema: `docs/model-lifecycle.schema.json`. Update JSON, this document and affected model labels together after checking official sources.
