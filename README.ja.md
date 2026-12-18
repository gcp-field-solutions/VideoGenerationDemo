# Omni Flash Video Lab

モデルの GA/Preview 状態、公式廃止日、移行先：[ライフサイクル表](docs/model-lifecycle.md)。Demo の「モデルの状態と廃止予定」(`/models?lang=ja`) から閲覧できます。確認日：2026-12-18。

![モデルのライフサイクル画面](docs/screenshots/model-lifecycle.ja.jpg)

[English](./README.md) · [日本語](./README.ja.md) · [中文](./README.zh-CN.md)

**Gemini Omni Flash** 向けのローカル / Cloud Run 実験台です。既定モデルは正式版 **Omni 1.2 Flash**（`gemini-omni-1.2-flash`）。UI から **1.1 Flash Preview** や任意のモデル ID にも切り替えられます。ショットリストと参照画像／参照動画を渡し、Google Cloud **Agent Platform Interactions API** で生成・多轮編集・延長・拡大を行います。

能力とプロンプトの詳細は [learning_guide.md](./learning_guide.md)（中国語）。画面内の **API ガイド**（`/docs` でも開けます）に各機能、モデル別の上限、公式ページをまとめています。この README は起動・デプロイ・API の使い方です。

### 音声の設定

スタジオには **人の声、BGM、環境音・効果音**（初期値オン）と **字幕**（初期値オフ）があります。Omni のネイティブ音声パラメータではなく、プロンプトによる指示です。**元のプロンプトの明示的な要望・禁止を常に優先**します。指定がなければ、オンの項目は場面や雰囲気から推測して生成し、オフの項目は省きます。指定した台詞・言語・音楽の詳細を保持し、プロンプト補助のオン・オフに関係なく適用します。

設定はモードごとの下書き、タスク履歴、エクスポートに保存し、「この設定を使用」で復元できます。4 種の生成と延長の追加部分が対象です。編集では台詞の変更はできず、アップスケールはテキスト指示を受け付けません。モデルの遵守は保証されず、生成後にアプリが音声を強制的に消去・差し替えすることはありません。

`POST /api/generate` の `audio_preferences: {"speech": true, "music": true, "effects": true}` と `no_subtitles: true` は最終プロンプトへ変換されます。Omni の未対応フィールドとして送信しません。詳細画面で実際のプロンプトを確認できます。`audio_preferences` がない場合は旧 `generate_audio` / `no_bgm` を使用します。隠れた BGM 禁止と引用符だけに依存する台詞制限は削除しました。

公式：[音声プロンプトガイド](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/video/video-gen-prompt-guide)。


### 高速な動画再生

ビューアーは **最大720pの軽量プレビュー**を標準とし、元の画質に切り替えられます。音声と焼き込み字幕を保持し、ダウンロード・編集・延長・アップスケールには原本を使います。FFmpegでH.264/AAC MP4（メタデータを先頭へ配置）とJPEGカバーを作成し、有料の生成APIを再呼び出ししません。

新しいGCS動画は完了後に準備し、過去の作品は初回表示時に準備します。準備中は原本を読み込めます。初回には時間がかかりますが、完成したプレビューは `OUTPUT_GCS_URI/playback/v1/` に保存し、再デプロイ後も再利用します。処理は1件ずつ、待機は最大3件です。自動処理の上限は128 MiB、既知の長さ120秒、エンコード180秒です。失敗しても原本は保持します。

選択直後に動画を読み込み、詳細の取得を待ちません。ギャラリーは動画の並列読込みではなく画像カバーを使います。ワークスペースで認可されたストリーミングはRange要求を転送し、シークとブラウザーのプライベートキャッシュに対応します。直近3つのプレーヤーを保持し、古い低速転送を中断します。小さい動画は署名付きGCS経路で直接再生し、失敗・低速時は認可されたストリーミング経路へ1回切り替えます。再度失敗した場合は再試行を案内します。保存済みプレビューの検索はエンコード待ち行列から独立し、状態取得の一時的な失敗は有限回再試行します。画質と準備状態を表示します。初回起動やネットワークによる遅延は残ります。

検証：`python3 -m unittest discover -s tests -q`。8087番のローカルサービスに対し `PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs VIDEO_FIXTURE=/tmp/clip.mp4 node tests/playback_browser.mjs` で実メディアを使ったブラウザー回帰を実行できます。画質切替、再利用、遅延応答、代替経路、再試行と生成APIの呼出しがないことを確認します。

## できること

| UI | API `task` | 内容 |
| --- | --- | --- |
| **Generate → Text** | `text_to_video` | テキストから新規クリップ |
| **Generate → First frame** | `image_to_video` | 1 枚の静止画を第 0 フレームに |
| **Generate → First + last** | `image_to_video` | 2 枚の間を補間 |
| **Generate → References** | `reference_to_video` | 参照画像最大 10、参照動画最大 3 |
| **Continue / Edit** | `edit` | 1.2 は多轮が既定。1.1 は毎回 `gs://` を再送 |
| **Extend** | `extend` | 3–10 秒を末尾に追加し結合クリップを返す。**1.2 の入力は任意長**、**本 Demo の 1.1 は ≤ 30 秒**。出力はおよそ ≤ **40 秒** |
| **Upscale** | `upscale` | 1.2 のみ。15 秒以内のクリップを高解像度化。テキスト不可 |

### Extend：1.1 と 1.2 の重要差

公式: [Extend videos](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/video/extend-videos)、[1.2 モデルカード](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/omni-1-2-flash)、[1.1 モデルカード](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/omni-1-1-flash)（Deprecated）。

| | 1.2 | 1.1（本 Demo） |
| --- | --- | --- |
| 入力 | **任意長** | **≤ 30 秒** で遮断 |
| **見る**（約 10 秒） | 次の展開を決める**文脈**として末尾約 10 秒だけ使う | 同様 |
| **残す**（約 30 秒） | 出力はソース末尾約 30 秒 + 新セグメント。それより前は切り捨て | 同様 |
| 1 回の追加 | **3–10 秒**（15 秒ではない） | 同じ |
| 出力 | およそ ≤ **40 秒**（末 30 + 新 ≤10） | 同じ |

60 秒ソースに 10 秒延長すると約 **40 秒**（末 30 + 新 10）であり、70 秒にはなりません。「末尾 10 秒」は**文脈窓**であり、「ファイルにソースが 10 秒しか残らない」という意味ではありません。`15+15+15=45` では設計しないでください。

## ローカル起動

```bash
cp .env.example .env
# GOOGLE_CLOUD_PROJECT / INPUT_GCS_URI / OUTPUT_GCS_URI を設定
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

http://127.0.0.1:8000 を開きます。生成は 1–3 分以上かかることがあります。

## Cloud Run

```bash
PROJECT_ID=your-gcp-project BUCKET=your-gcs-bucket ./deploy/cloud-run.sh
```

実行中の生成は開始したインスタンスがポーリングするため、`--no-cpu-throttling` と `--max-instances 1` を維持します。履歴は GCS に保存されるので、ゼロスケールや再デプロイ後も残ります。

## スタジオ・作品集・タスク履歴

- **スタジオ**：8 つの機能それぞれが自分のパラメータだけを表示し、下書きを個別に保持します。再読込後も下書きと開いていた作品が戻ります。
- **プレビュー**：完成した動画から 編集を継続 / 編集 / 延長 / 高解像度化 にそのまま進めます。「この設定を使用」で当時の入力をスタジオに戻せます。入力、送信したプロンプト、同じ元動画から派生したバージョン（並べて再生）を確認できます。
- **作品集**：タイトル、コレクション、メモ、お気に入り、アーカイブ、復元できるごみ箱。
- **ワークスペース**：履歴はブラウザのワークスペース（http-only cookie）に紐付きます。「ワークスペース → 復元ファイルを書き出す」で別の端末から同じワークスペースを開けます。記録は `OUTPUT_GCS_URI/workspaces/`（`WORKSPACE_STORE_URI` で変更可）に保存されます。
- 表示言語：English / 日本語 / 中文。

## 既知の制限

- 非同期ジョブとして扱うこと。
- 音声ファイル入力なし。台詞編集不可。
- Extend は公式どおり：**入力は任意長**。`response_format.duration` が今回の追加秒数（3–10）。`aspect_ratio` はライブで拒否されるため送らない。長いソースを Demo 側で切り詰めない。
- 多輪 `previous_interaction_id` は Continue / Edit のみ。そのターンは `video_config.task` を送らない。Extend と Upscale は常に `gs://` と `task` を再送する。
- Upscale はテキスト不可。解像度は 360p→720p/1080p、720p→1080p/4k。1080p→4k は不可。Upscale 後の Edit/Extend は `gs://` を再送。
- 失敗時は Omni の `errors` 原文を `message` に出す。
- 素材の **fragmented / CMAF MP4** は progressive に remux（長さは変えない）。meta に `source_remuxed: true` が出ることがある。

詳細は [learning_guide.md](./learning_guide.md) を参照。

2026-12-18 確認：Omni 1.1 Preview の廃止日は 2027-01-28。プロンプト改善の既定値を `gemini-3.8-flash` に更新。既存デプロイで `PROMPT_ENHANCE_MODEL=gemini-2.5-flash` を設定している場合は環境変数も移行してください。未確認のカスタムモデルの公開段階は不明と表示します。

3.8 のテキスト改善と構造化された次の操作提案には `thinkingLevel=LOW` を使用し、旧 2.5 の token budget は送信しません。

## Veo 3.1 スタジオ（2026-12-18）

ナビの **Veo 3.1** から `/veo` を開くと、標準/Fast GA と Lite Preview を利用できます。専用 predictLongRunning アダプターで既存 ADC・ワークスペース・GCS・作品一覧・再生を再利用し、Omni Interactions も維持します。

- テキスト、開始画像、開始/終了フレームから生成。標準/Fast は被写体参照画像 1～3 枚（8 秒）に対応し、Lite は被写体参照に非対応。JPEG/PNG は各 20 MB まで、現在のワークスペースからアップロードします。
- 4/6/8 秒、縦横比、同期音声、除外指定、seed、1～4 本の出力。標準は 4K、Fast/Lite は 1080p まで。本デモの 4K 生成は 8 秒です。
- 完成した Veo 動画を 7 秒延長。複数出力の選択インデックスを保持し、元の動画は残ります。
- タスク永続化、重複送信防止、更新/再起動後も元の処理を復元。待機停止でクラウド生成はキャンセルされず、再生・保存で再生成しません。
- 既存の作品一覧で名前変更・アーカイブ・書き出しが可能。Veo 作品の次操作は Veo ページを開き、Omni パラメーターの混用を防ぎます。英語・日本語・中国語の既存設定を引き継ぎます。

標準/Fast は GA、廃止は **2027-05-04 以降**。Lite は Preview で廃止日未公表。us-central1 の固定クォータアクセスが必要です。新しい秘密情報やバケットは不要です。

公式資料：[モデル](https://docs.cloud.google.com/gemini/platform/models/veo/3-1-generate)、[被写体参照](https://docs.cloud.google.com/gemini/platform/models/video/generate-videos-from-references)、[開始/終了フレーム](https://docs.cloud.google.com/gemini/platform/models/video/generate-videos-from-first-and-last-frames)、[延長](https://docs.cloud.google.com/gemini/platform/models/video/extend-videos)。製品内ガイドは `/veo#guide`。
