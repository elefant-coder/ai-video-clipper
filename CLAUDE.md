# CLAUDE.md - AI Video Clipper 開発ガイド

## プロジェクト概要
長尺動画から「面白い」切り抜きを自動生成するWebサービス。

## 開発方針
- **MVP First**: まず動くものを作る。最適化は後。
- **日本語特化**: ビジネス系YouTube向け、日本語の「面白い」を検出
- **ワンクリックUX**: 複雑な設定なしで使える

## 技術的な制約
- Groq Whisper API: 最大25MBのファイルサイズ制限あり → 分割が必要
- ffmpeg: 必ずローカルにインストールされている前提
- yt-dlp: YouTube動画のダウンロードに使用

## API キー（開発時）
- GROQ_API_KEY: 環境変数から取得
- ANTHROPIC_API_KEY: 環境変数から取得

## コーディング規約
- Python: Black formatter, type hints必須
- TypeScript: ESLint + Prettier
- コミットメッセージ: 日本語OK、簡潔に

## 優先順位
1. バックエンドのコア機能（文字起こし→切り抜き）
2. 最小限のフロントエンド
3. 精度向上（音声・映像分析）

## よく使うコマンド
```bash
# バックエンド起動
cd backend && uvicorn main:app --reload

# フロントエンド起動
cd frontend && npm run dev

# Celeryワーカー起動
cd backend && celery -A workers.celery_app worker --loglevel=info
```

## テスト用YouTube URL
- ビジネス系: https://www.youtube.com/watch?v=xxxxx（後で追加）
