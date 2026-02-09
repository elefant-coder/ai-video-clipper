# AI Video Clipper

YouTubeなどの長尺動画から、面白い切り抜きを自動生成するサービス。

## ターゲット
- YouTuber本人
- 切り抜き師
- ジャンル: ビジネス系

## 機能
- YouTube URL または動画ファイルから自動で切り抜き候補を抽出
- 「面白い」ポイントの自動検出（音声・映像・テキスト分析）
- ワンクリックで縦型/横型の切り抜き生成
- 自動字幕・テロップ生成

## 技術スタック
- **Frontend**: Next.js 14 + Tailwind CSS
- **Backend**: FastAPI (Python)
- **文字起こし**: Groq Whisper API（コスト最適）
- **映像分析**: Claude Vision API
- **音声分析**: librosa
- **動画処理**: ffmpeg
- **キュー**: Redis + Celery
- **ストレージ**: Cloudflare R2

## 「面白い」の検出シグナル
1. **音声シグナル**: 音量ピーク、笑い声、沈黙→急変化
2. **テキストシグナル**: キーワード（「やばい」「まじで」等）、名言、数字
3. **映像シグナル**: 表情変化、動きの激しさ

## プロジェクト構造
```
ai-video-clipper/
├── frontend/          # Next.js アプリ
├── backend/           # FastAPI サーバー
│   ├── api/          # API エンドポイント
│   ├── services/     # ビジネスロジック
│   │   ├── transcription.py    # 文字起こし
│   │   ├── audio_analysis.py   # 音声分析
│   │   ├── video_analysis.py   # 映像分析
│   │   ├── highlight_detector.py  # ハイライト検出
│   │   └── clip_generator.py   # 切り抜き生成
│   └── workers/      # Celery ワーカー
├── shared/           # 共通型定義
└── docker/           # Docker設定
```

## MVP スコープ ✅ 完了
1. ✅ YouTube URL入力 → 動画ダウンロード
2. ✅ 文字起こし（Groq Whisper）
3. ✅ テキストベースでハイライト候補抽出（Claude API）
4. ✅ ffmpegで切り出し（縦型対応）
5. ✅ 結果表示・ダウンロード

## セットアップ

### 必要なツール
- Node.js 18+
- Python 3.11+
- ffmpeg
- yt-dlp

### API キーの設定
```bash
# backend/.env を作成
cp backend/.env.example backend/.env

# 以下のキーを設定
GROQ_API_KEY=your_groq_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

- **Groq API Key**: https://console.groq.com/keys
- **Anthropic API Key**: https://console.anthropic.com/settings/keys

### 起動方法

**ターミナル1: バックエンド**
```bash
cd backend
source .venv/bin/activate
PYTHONPATH=.. uvicorn backend.main:app --reload --port 8000
```

**ターミナル2: フロントエンド**
```bash
cd frontend
npm run dev
```

**アクセス**: http://localhost:3000

## 開発ロードマップ
- [x] Phase 1: バックエンド基盤（文字起こし + 切り出し）
- [x] Phase 2: ハイライト検出ロジック
- [x] Phase 3: フロントエンド UI
- [ ] Phase 4: 音声・映像分析の統合
- [ ] Phase 5: 自動字幕・テロップ
