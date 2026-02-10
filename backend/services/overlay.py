"""Pillow ベースのテキストオーバーレイ画像生成。

初回実行時に NotoSansJP-Black を自動ダウンロードし、
ffmpeg の overlay フィルターで合成するための PNG を生成する。
"""

import logging
from pathlib import Path

import budoux
import requests
from PIL import Image, ImageDraw, ImageFont

_ja_parser = budoux.load_default_japanese_parser()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# レイアウト定数
# ---------------------------------------------------------------------------
CANVAS_W = 1080
CANVAS_H = 1920

# タイトル（黒文字 + 白縁取り + 紫座布団）
TITLE_Y = 370
TITLE_FONT_SIZE = 58
TITLE_TEXT_COLOR = "#000000"
TITLE_STROKE_COLOR = "#FFFFFF"
TITLE_STROKE_WIDTH = 8
TITLE_BOX_COLOR = (124, 58, 237)  # 紫 #7C3AED
TITLE_BOX_ALPHA = 230  # ~90%
TITLE_BOX_PADDING = 28
TITLE_BOX_RADIUS = 20

# 字幕（白文字 + 極太黒縁取り）
SUB_Y = 1400
SUB_FONT_SIZE = 64
SUB_TEXT_COLOR = "#FFFFFF"
SUB_STROKE_COLOR = "#000000"
SUB_STROKE_WIDTH = 8

# ---------------------------------------------------------------------------
# フォント自動ダウンロード
# ---------------------------------------------------------------------------
FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"
FONT_FILENAME = "NotoSansJP-Black.ttf"
FONT_DOWNLOAD_URLS = [
    "https://github.com/google/fonts/raw/main/ofl/notosansjp/NotoSansJP-Black.ttf",
    "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/Japanese/NotoSansCJKjp-Black.otf",
]


def ensure_font() -> Path:
    """NotoSansJP-Black がなければダウンロードし、パスを返す。"""
    font_path = FONTS_DIR / FONT_FILENAME
    if font_path.exists():
        return font_path

    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("フォントをダウンロード中: %s", FONT_FILENAME)

    for url in FONT_DOWNLOAD_URLS:
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            font_path.write_bytes(resp.content)
            logger.info("フォントダウンロード完了: %s (%d bytes)", url, len(resp.content))
            return font_path
        except Exception as e:
            logger.warning("ダウンロード失敗 %s: %s", url, e)

    logger.warning("フォントのダウンロードに失敗。システムフォントにフォールバック。")
    return font_path  # 存在しないが _load_font 側でフォールバックする


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """フォントを読み込む。NotoSansJP-Black 優先。"""
    candidates = [
        FONTS_DIR / FONT_FILENAME,
        Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
        Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    ]
    for p in candidates:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


# ---------------------------------------------------------------------------
# テキスト描画ユーティリティ
# ---------------------------------------------------------------------------


def _wrap_text(
    text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, max_width: int
) -> list[str]:
    """budoux で文節分割し、意味の切れ目で折り返す。"""
    chunks = _ja_parser.parse(text)
    lines: list[str] = []
    current = ""
    for chunk in chunks:
        test = current + chunk
        bbox = font.getbbox(test)
        if bbox[2] - bbox[0] > max_width and current:
            lines.append(current)
            current = chunk
        else:
            current = test
    if current:
        lines.append(current)
    return lines or [text]


def _measure_lines(
    lines: list[str], font: ImageFont.FreeTypeFont | ImageFont.ImageFont
) -> list[int]:
    """各行のピクセル幅を返す。"""
    widths: list[int] = []
    for line in lines:
        bbox = font.getbbox(line)
        widths.append(bbox[2] - bbox[0])
    return widths


# ---------------------------------------------------------------------------
# オーバーレイ画像生成
# ---------------------------------------------------------------------------


def create_title_image(title: str, output_path: Path) -> Path:
    """タイトル: 黒文字 + 白縁取り + 紫座布団 の PNG を生成する。"""
    ensure_font()
    img = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = _load_font(TITLE_FONT_SIZE)

    # テキスト折り返し
    max_text_w = CANVAS_W - TITLE_BOX_PADDING * 4
    lines = _wrap_text(title, font, max_text_w)
    line_widths = _measure_lines(lines, font)

    # サイズ計算
    line_height = TITLE_FONT_SIZE + 16
    max_line_w = max(line_widths) if line_widths else 0
    total_text_h = line_height * len(lines)

    # 座布団（角丸矩形）
    box_w = max_line_w + TITLE_BOX_PADDING * 2 + TITLE_STROKE_WIDTH * 2
    box_h = total_text_h + TITLE_BOX_PADDING * 2
    box_x = (CANVAS_W - box_w) // 2
    box_y = TITLE_Y - TITLE_BOX_PADDING
    draw.rounded_rectangle(
        [box_x, box_y, box_x + box_w, box_y + box_h],
        radius=TITLE_BOX_RADIUS,
        fill=(*TITLE_BOX_COLOR, TITLE_BOX_ALPHA),
    )

    # テキスト描画（黒文字 + 白縁取り）
    for i, line in enumerate(lines):
        lw = line_widths[i]
        x = (CANVAS_W - lw) // 2
        y = TITLE_Y + i * line_height
        draw.text(
            (x, y),
            line,
            fill=TITLE_TEXT_COLOR,
            font=font,
            stroke_width=TITLE_STROKE_WIDTH,
            stroke_fill=TITLE_STROKE_COLOR,
        )

    img.save(output_path)
    return output_path


def create_subtitle_image(text: str, output_path: Path) -> Path:
    """字幕: 白文字 + 極太黒縁取り の PNG を生成する。"""
    ensure_font()
    img = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = _load_font(SUB_FONT_SIZE)

    # テキスト折り返し
    max_text_w = CANVAS_W - 80
    lines = _wrap_text(text, font, max_text_w)
    line_widths = _measure_lines(lines, font)

    line_height = SUB_FONT_SIZE + 16
    for i, line in enumerate(lines):
        lw = line_widths[i]
        x = (CANVAS_W - lw) // 2
        y = SUB_Y + i * line_height
        draw.text(
            (x, y),
            line,
            fill=SUB_TEXT_COLOR,
            font=font,
            stroke_width=SUB_STROKE_WIDTH,
            stroke_fill=SUB_STROKE_COLOR,
        )

    img.save(output_path)
    return output_path
