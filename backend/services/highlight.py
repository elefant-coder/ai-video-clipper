import json

import anthropic


def detect_highlights(
    segments: list[dict], api_key: str, max_clips: int = 5
) -> list[dict]:
    """Claude APIで文字起こしテキストから面白いハイライト区間を検出する。"""
    # セグメントをテキスト形式に変換
    transcript_text = _format_transcript(segments)

    client = anthropic.Anthropic(api_key=api_key)

    message = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=2048,
        messages=[
            {
                "role": "user",
                "content": f"""以下はYouTube動画の文字起こしです。視聴者が面白いと感じる切り抜きに適した区間を最大{max_clips}個選んでください。

選定基準:
- 驚きのある発言や意外な展開
- 感情的なリアクションが強い部分
- 名言・パンチラインになりそうな発言
- 議論が白熱している部分
- 笑いが起きそうな部分

各区間は15秒〜90秒にしてください。絶対に90秒（1分30秒）を超えないこと。

以下のJSON形式で返してください（JSON以外のテキストは不要）:
[
  {{
    "start": 開始秒数,
    "end": 終了秒数,
    "title": "切り抜きのタイトル（キャッチーに）",
    "reason": "選定理由"
  }}
]

文字起こし:
{transcript_text}""",
            }
        ],
    )

    response_text = message.content[0].text
    highlights = _parse_highlights(response_text)
    return _enforce_max_duration(highlights, max_seconds=90)


def _enforce_max_duration(
    highlights: list[dict], max_seconds: int = 90
) -> list[dict]:
    """各ハイライトの長さを max_seconds 以内に強制カットする。"""
    for h in highlights:
        duration = h["end"] - h["start"]
        if duration > max_seconds:
            h["end"] = h["start"] + max_seconds
    return highlights


def _format_transcript(segments: list[dict]) -> str:
    """セグメントを読みやすいテキスト形式に変換する。"""
    lines: list[str] = []
    for seg in segments:
        start_str = _format_time(seg["start"])
        end_str = _format_time(seg["end"])
        lines.append(f"[{start_str} - {end_str}] {seg['text']}")
    return "\n".join(lines)


def _format_time(seconds: float) -> str:
    """秒数を MM:SS 形式に変換する。"""
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def _parse_highlights(response_text: str) -> list[dict]:
    """Claude APIのレスポンスからJSON配列を抽出する。"""
    text = response_text.strip()

    # コードブロックで囲まれている場合を処理
    if "```" in text:
        start = text.find("```")
        end = text.rfind("```")
        inner = text[start:end]
        # ```json や ``` の行を除去
        lines = inner.split("\n")[1:]
        text = "\n".join(lines)

    # JSON配列の開始・終了位置を探す
    start_idx = text.find("[")
    end_idx = text.rfind("]")
    if start_idx != -1 and end_idx != -1:
        text = text[start_idx : end_idx + 1]

    return json.loads(text)
