#!/usr/bin/env python3
"""
Generate Classical 'Green Book' Covers & Amazon KDP Full-Wrap Paperback Covers:
  1. Vertical Kindle / Apple Books Covers (1600x2560, 1:1.6 ratio, strict 1:1 KDP Title/Subtitle match)
  2. GitHub / Web Social Preview Banners (1280x640)
  3. Amazon KDP 5.5"x8.5" Print-Ready Full-Wrap Paperback Cover PDFs (300 DPI, Back + Spine + Front + 0.125" Bleed + Barcode Safe Zone)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
PLATES_DIR = ROOT / "assets" / "plates"
COVERS_DIR = ROOT / "assets" / "covers"
COVERS_DIR.mkdir(parents=True, exist_ok=True)

# Classical Green Book Palette
BG_GREEN = (17, 39, 30)        # Deep British/Classical Forest Green #11271E
PANEL_GREEN = (12, 28, 22)     # Recessed inner panel #0C1C16
GOLD_BRIGHT = (214, 180, 114)  # Antique Foil Gold #D6B472
GOLD_MUTED = (168, 141, 88)    # Muted Brass #A88D58
IVORY = (242, 235, 220)        # Warm Classical Paper #F2EBDC
INK_MUTED = (200, 193, 176)
BARCODE_BG = (246, 242, 233)   # Clean light box for KDP ISBN barcode


def load_font(candidates: list[tuple[str, int]], size: int) -> ImageFont.FreeTypeFont:
    for path, idx in candidates:
        p = Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(str(p), size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


FONT_ZH_SERIF = [
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 1),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
    ("/System/Library/Fonts/PingFang.ttc", 0),
]
FONT_JA_SERIF = [
    ("/System/Library/Fonts/ヒラギノ明朝 ProN.ttc", 0),
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
]
FONT_EN_SERIF = [
    ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 0),
    ("/System/Library/Fonts/Supplemental/Georgia.ttf", 0),
    ("/System/Library/Fonts/Times.ttc", 0),
]
FONT_EN_ITALIC = [
    ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 2),
    ("/System/Library/Fonts/Supplemental/Georgia Italic.ttf", 0),
    ("/System/Library/Fonts/Times.ttc", 2),
]
FONT_EN_BOLD = [
    ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 4),
    ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 1),
    ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 0),
    ("/System/Library/Fonts/Times.ttc", 1),
]


def lift_shadows_for_print(im: Image.Image, gamma: float = 0.80) -> Image.Image:
    """Lift deep shadows on classical chiaroscuro paintings so uncoated book paper does not plug up."""
    lut = [min(255, int(round(((i / 255.0) ** gamma) * 255.0))) for i in range(256)]
    im_rgb = im.convert("RGB")
    lifted = im_rgb.point(lut * 3)
    return ImageEnhance.Contrast(lifted).enhance(1.05)


def draw_centered_in_box(draw: ImageDraw.ImageDraw, x0: int, width: int, y: int, text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((x0 + (width - tw) // 2, y), text, font=font, fill=fill)


def wrap_text_lines(draw: ImageDraw.ImageDraw, text: str, font, max_w: int, cjk: bool = False) -> list[str]:
    if cjk:
        lines, cur = [], ""
        for ch in text:
            test = cur + ch
            if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
        return lines
    words = text.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur.append(w)
        else:
            if cur:
                lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def render_front_panel(lang: str, W: int, H: int, for_print: bool = False) -> Image.Image:
    """
    Render front cover panel at exact (W, H) dimensions.
    Strictly matches KDP metadata word-for-word (Series, Title, Subtitle, Author) with zero unofficial extra lines.
    """
    img = Image.new("RGB", (W, H), BG_GREEN)
    draw = ImageDraw.Draw(img)
    s = W / 1600.0  # scale factor relative to 1600x2560 master

    m1 = round(84 * s)
    m2 = round(104 * s)
    draw.rectangle([m1, m1, W - m1, H - m1], outline=GOLD_MUTED, width=max(2, round(3 * s)))
    draw.rectangle([m2, m2, W - m2, H - m2], outline=GOLD_MUTED, width=max(1, round(1 * s)))

    r_dot = max(4, round(6 * s))
    for cx, cy in [(m2, m2), (W - m2, m2), (m2, H - m2), (W - m2, H - m2)]:
        draw.ellipse([cx - r_dot, cy - r_dot, cx + r_dot, cy + r_dot], fill=GOLD_BRIGHT)

    f_series = load_font(FONT_EN_SERIF, round(31 * s))
    draw_centered_in_box(draw, 0, W, round(190 * s), "THE OPEN-SOURCE GREEN BOOK", f_series, GOLD_MUTED)

    if lang == "zh":
        f_title = load_font(FONT_ZH_SERIF, round(132 * s))
        f_sub = load_font(FONT_ZH_SERIF, round(46 * s))
        f_author = load_font(FONT_ZH_SERIF, round(42 * s))
        draw_centered_in_box(draw, 0, W, round(305 * s), "AI 与 哲 学", f_title, IVORY)
        draw.line([(round(520 * s), round(505 * s)), (W - round(520 * s), round(505 * s))], fill=GOLD_BRIGHT, width=max(1, round(2 * s)))
        draw_centered_in_box(draw, 0, W, round(558 * s), "算力洪流里的十六把古典手术刀", f_sub, GOLD_BRIGHT)
        author_line = "湖 森 堡（Hooosberg） 著"
    elif lang == "en":
        f_title1 = load_font(FONT_EN_BOLD, round(116 * s))
        f_title2 = load_font(FONT_EN_BOLD, round(108 * s))
        f_sub = load_font(FONT_EN_SERIF, round(43 * s))
        f_author = load_font(FONT_EN_SERIF, round(44 * s))
        draw_centered_in_box(draw, 0, W, round(278 * s), "AI &", f_title1, GOLD_BRIGHT)
        draw_centered_in_box(draw, 0, W, round(402 * s), "PHILOSOPHY", f_title2, IVORY)
        draw.line([(round(520 * s), round(554 * s)), (W - round(520 * s), round(554 * s))], fill=GOLD_BRIGHT, width=max(1, round(2 * s)))
        # Exact KDP Subtitle across 2 balanced lines — zero extra unindexed subtitle lines!
        draw_centered_in_box(draw, 0, W, round(592 * s), "Sixteen Classical Razors for Thinking", f_sub, GOLD_BRIGHT)
        draw_centered_in_box(draw, 0, W, round(650 * s), "and Building with Machines", f_sub, GOLD_BRIGHT)
        author_line = "H O O O S B E R G"
    else:
        f_title = load_font(FONT_JA_SERIF, round(126 * s))
        f_sub = load_font(FONT_JA_SERIF, round(42 * s))
        f_author = load_font(FONT_JA_SERIF, round(44 * s))
        draw_centered_in_box(draw, 0, W, round(305 * s), "AI と 哲 学", f_title, IVORY)
        draw.line([(round(520 * s), round(505 * s)), (W - round(520 * s), round(505 * s))], fill=GOLD_BRIGHT, width=max(1, round(2 * s)))
        # Exact KDP Subtitle on 1 clean line
        draw_centered_in_box(draw, 0, W, round(558 * s), "無限計算時代を生き抜く16の古典的「思考の刃」", f_sub, GOLD_BRIGHT)
        author_line = "Hooosberg"

    # Centerpiece museum masterwork (Rembrandt's Aristotle with a Bust of Homer, 1653, Met CC0)
    plate_path = PLATES_DIR / "ch08_p1.jpg"
    box_w, box_h = round(1040 * s), round(1240 * s)
    box_x, box_y = (W - box_w) // 2, round(760 * s)
    pad = round(16 * s)
    draw.rectangle([box_x - pad, box_y - pad, box_x + box_w + pad, box_y + box_h + pad],
                   fill=PANEL_GREEN, outline=GOLD_BRIGHT, width=max(1, round(2 * s)))

    if plate_path.exists():
        with Image.open(plate_path) as pim:
            fitted = ImageOps.fit(pim.convert("RGB"), (box_w, box_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.38))
            fitted = lift_shadows_for_print(fitted, gamma=0.78 if for_print else 0.86)
            img.paste(fitted, (box_x, box_y))

    draw.line([(round(640 * s), round(2135 * s)), (W - round(640 * s), round(2135 * s))], fill=GOLD_MUTED, width=max(1, round(1.5 * s)))
    draw_centered_in_box(draw, 0, W, round(2200 * s), author_line, f_author, IVORY)
    return img


def build_vertical_cover(lang: str, filename: str):
    img = render_front_panel(lang, 1600, 2560, for_print=False)
    img.save(COVERS_DIR / filename, "JPEG", quality=92, optimize=True, progressive=True, dpi=(300, 300))


def build_social_banner(lang: str, filename: str):
    W, H = 1280, 640
    img = Image.new("RGB", (W, H), BG_GREEN)
    draw = ImageDraw.Draw(img)
    draw.rectangle([28, 28, W - 28, H - 28], outline=GOLD_MUTED, width=2)

    plate_path = PLATES_DIR / "ch02_p1.jpg"  # Vermeer's The Art of Painting
    pw, ph = 430, 504
    px, py = W - pw - 68, (H - ph) // 2
    draw.rectangle([px - 8, py - 8, px + pw + 8, py + ph + 8], fill=PANEL_GREEN, outline=GOLD_BRIGHT, width=2)
    if plate_path.exists():
        with Image.open(plate_path) as pim:
            fitted = ImageOps.fit(pim.convert("RGB"), (pw, ph), method=Image.Resampling.LANCZOS)
            img.paste(lift_shadows_for_print(fitted, gamma=0.88), (px, py))

    lx = 82
    f_kick = load_font(FONT_EN_SERIF, 22)
    draw.text((lx, 92), "THE OPEN-SOURCE GREEN BOOK  ·  HOOOSBERG.COM", font=f_kick, fill=GOLD_MUTED)

    if lang == "zh":
        f_t = load_font(FONT_ZH_SERIF, 74)
        f_s = load_font(FONT_ZH_SERIF, 30)
        f_m = load_font(FONT_ZH_SERIF, 23)
        draw.text((lx, 155), "AI 与哲学", font=f_t, fill=IVORY)
        draw.text((lx, 265), "算力洪流里的十六把古典手术刀", font=f_s, fill=GOLD_BRIGHT)
        draw.text((lx, 338), "4 卷 16 章全本  ·  48 幅博物馆公版真迹  ·  16 张实战刀法卡", font=f_m, fill=INK_MUTED)
        draw.text((lx, 386), "老子 · 维特根斯坦 · 苏格拉底 · 笛卡尔 · 黑格尔 · 康德 · 海德格尔", font=f_m, fill=INK_MUTED)
        draw.text((lx, 492), "湖森堡 (Hooosberg) 著  |  Web · EPUB 3 · PDF 全本开源", font=f_m, fill=GOLD_BRIGHT)
    elif lang == "en":
        f_t = load_font(FONT_EN_BOLD, 66)
        f_s = load_font(FONT_EN_SERIF, 26)
        f_m = load_font(FONT_EN_SERIF, 22)
        draw.text((lx, 152), "AI & Philosophy", font=f_t, fill=IVORY)
        draw.text((lx, 248), "Sixteen Classical Razors for Thinking and Building with Machines", font=f_s, fill=GOLD_BRIGHT)
        draw.text((lx, 326), "16 Complete Essays  ·  48 Museum Masterworks  ·  16 Practical Razors", font=f_m, fill=INK_MUTED)
        draw.text((lx, 370), "Laozi · Wittgenstein · Descartes · Hegel · Kant · Polanyi · Heidegger", font=f_m, fill=INK_MUTED)
        draw.text((lx, 492), "By Hooosberg  |  Open-Access Web Reader & Amazon Kindle / Paperback", font=f_m, fill=GOLD_BRIGHT)
    else:
        f_t = load_font(FONT_JA_SERIF, 68)
        f_s = load_font(FONT_JA_SERIF, 27)
        f_m = load_font(FONT_JA_SERIF, 22)
        draw.text((lx, 152), "AIと哲学", font=f_t, fill=IVORY)
        draw.text((lx, 256), "無限計算時代を生き抜く16の古典的「思考の刃」", font=f_s, fill=GOLD_BRIGHT)
        draw.text((lx, 334), "全16章完全版 × 48点の美術館名画 × 16の実践プロンプト刀法", font=f_m, fill=INK_MUTED)
        draw.text((lx, 380), "老子・ヴィトゲンシュタイン・デカルト・カント・ハイデガー・セネカ", font=f_m, fill=INK_MUTED)
        draw.text((lx, 492), "Hooosberg 著  |  Web 全文公開 & Amazon Kindle・ペーパーバック", font=f_m, fill=GOLD_BRIGHT)

    img.save(COVERS_DIR / filename, "PNG", optimize=True)


def build_kdp_paperback_wrap_pdf(lang: str, page_count: int, out_pdf_path: Path, caliper_in: float = 0.002252):
    """
    Build Amazon KDP Print-Ready Single-Page Full-Wrap Paperback Cover PDF at 300 DPI.
    Trim: 5.5" x 8.5", Bleed: 0.125" on all 4 outer edges.
    caliper_in = 0.002252"/page matches BOTH KDP White Paper Standard Color AND White Paper Black & White!
    Includes:
      - Back Cover (left) with 0.5"+ safe margins & reserved KDP 2.0"x1.2" ISBN Barcode zone at bottom-right
      - Spine (center) with >=0.0625" hinge clearance on both sides (auto-blank if page_count < 80)
      - Front Cover (right) matching KDP metadata word-for-word
    """
    DPI = 300
    bleed_in = 0.125
    trim_w_in = 5.500
    trim_h_in = 8.500
    spine_w_in = round(page_count * caliper_in, 4)

    total_w_in = bleed_in + trim_w_in + spine_w_in + trim_w_in + bleed_in
    total_h_in = bleed_in + trim_h_in + bleed_in

    W_px = int(round(total_w_in * DPI))
    H_px = int(round(total_h_in * DPI))
    bleed_px = int(round(bleed_in * DPI))       # 38 px
    trim_w_px = int(round(trim_w_in * DPI))     # 1650 px
    trim_h_px = int(round(trim_h_in * DPI))     # 2550 px
    spine_px = W_px - 2 * bleed_px - 2 * trim_w_px

    canvas = Image.new("RGB", (W_px, H_px), BG_GREEN)
    draw = ImageDraw.Draw(canvas)

    # 1. Paste Front Cover into right trim area [bleed + trim_w + spine, bleed]
    front_x0 = bleed_px + trim_w_px + spine_px
    front_panel = render_front_panel(lang, trim_w_px, trim_h_px, for_print=True)
    canvas.paste(front_panel, (front_x0, bleed_px))

    # 2. Render Back Cover into left trim area [bleed, bleed]
    back_x0 = bleed_px
    back_y0 = bleed_px
    m1 = 104
    m2 = 122
    draw.rectangle([back_x0 + m1, back_y0 + m1, back_x0 + trim_w_px - m1, back_y0 + trim_h_px - m1],
                   outline=GOLD_MUTED, width=3)
    draw.rectangle([back_x0 + m2, back_y0 + m2, back_x0 + trim_w_px - m2, back_y0 + trim_h_px - m2],
                   outline=GOLD_MUTED, width=1)

    text_left = back_x0 + 190
    text_max_w = trim_w_px - 380  # >= 0.63" safe margin from trim & spine hinge

    if lang == "en":
        f_head = load_font(FONT_EN_ITALIC, 41)
        f_body = load_font(FONT_EN_SERIF, 32)
        f_bul = load_font(FONT_EN_SERIF, 29)
        f_small = load_font(FONT_EN_ITALIC, 27)
        lead = "Model benchmarks age out in six weeks. Human cognitive blind spots have not moved an inch in two thousand years."
        p1 = ("Written from daily engineering practice alongside local AI agents, AI & Philosophy pairs "
              "sixteen real workflow failures with sixteen classical philosophical razors, forty-eight "
              "public-domain museum masterworks, and sixteen copy-ready prompts.")
        bullets = [
            "• Part I (Laozi, Wittgenstein, Socrates): Govern 10,000-file floods, borrow domain lexicons, and break sycophancy.",
            "• Part II (Descartes, Hegel): Enforce zero trust in verbal reports and run zero-memory cold critics.",
            "• Part III (Kant, Polanyi, Aristotle, Sartre, Nietzsche, Leibniz): Defend taste, skin in the game, and private context.",
            "• Part IV (Zhuangzi, Ockham, Plato, Heidegger, Seneca): Strip brittle graphs, shave context, and cure AI FOMO.",
        ]
        foot = "The Open-Source Green Book  ·  hooosberg.com"
        cjk = False
    else:
        f_head = load_font(FONT_JA_SERIF, 40)
        f_body = load_font(FONT_JA_SERIF, 30)
        f_bul = load_font(FONT_JA_SERIF, 27)
        f_small = load_font(FONT_JA_SERIF, 25)
        lead = "AIのベンチマークは6週間で古びるが、人間の認知の弱点は二千年間1ミリも変わっていない。"
        p1 = ("十数体のローカルAIエージェントと共にソフトウェアを開発・運用する現場エンジニアが、日々の実務でぶつかる壁を"
              "「16の古典哲学命題 × 48点の美術館名画 × 16の実践刀法カード」で解き明かす決定版。")
        bullets = [
            "・第一巻（老子・ヴィトゲンシュタイン・ソクラテス）：1日1万ファイル時代の無為、専門語彙表、逆詰問の産婆術",
            "・第二巻（デカルト・ヘーゲル）：自己申告ゼロ信頼の物理証拠ゲートと、記憶ゼロの冷徹査読官",
            "・第三巻（カント・ポランニー・アリストテレス・サルトル・ニーチェ・ライプニッツ）：審美眼の拒否権と私有失敗台帳",
            "・第四巻（荘子・オッカム・プラトン・ハイデガー・セネカ）：過剰設計の解体、バトンリレー、30日間ツール凍結規約",
        ]
        foot = "The Open-Source Green Book  ·  hooosberg.com"
        cjk = True

    cy = back_y0 + 225
    for ln in wrap_text_lines(draw, lead, f_head, text_max_w, cjk=cjk):
        draw.text((text_left, cy), ln, font=f_head, fill=GOLD_BRIGHT)
        cy += 56
    cy += 28
    draw.line([(text_left, cy), (text_left + 320, cy)], fill=GOLD_MUTED, width=2)
    cy += 38

    for ln in wrap_text_lines(draw, p1, f_body, text_max_w, cjk=cjk):
        draw.text((text_left, cy), ln, font=f_body, fill=IVORY)
        cy += 46
    cy += 30

    for b in bullets:
        for ln in wrap_text_lines(draw, b, f_bul, text_max_w, cjk=cjk):
            draw.text((text_left, cy), ln, font=f_bul, fill=INK_MUTED)
            cy += 41
        cy += 18

    # Lower-left imprint (strictly clear of lower-right KDP 2.0"x1.2" ISBN barcode box!)
    # KDP Barcode zone: 2.0" (600px) wide x 1.2" (360px) tall, >=0.25" (75px) from bottom trim & right spine fold
    bc_w, bc_h = int(2.0 * DPI), int(1.2 * DPI)
    bc_x1 = back_x0 + trim_w_px - 150
    bc_y1 = back_y0 + trim_h_px - 150
    bc_x0 = bc_x1 - bc_w
    bc_y0 = bc_y1 - bc_h
    draw.rectangle([bc_x0, bc_y0, bc_x1, bc_y1], fill=BARCODE_BG)

    draw.text((text_left, bc_y1 - 42), foot, font=f_small, fill=GOLD_MUTED)

    # 3. Render Spine Text ONLY if page_count >= 80 (KDP 79-page rule + 0.0625" variance margin on both sides)
    spine_x0 = bleed_px + trim_w_px
    safe_margin_px = int(round(0.0625 * DPI)) + 4  # >= 23 px clearance on each side of spine text
    avail_spine_h = spine_px - 2 * safe_margin_px
    if page_count >= 80 and avail_spine_h >= 26:
        font_sz = min(36, int(avail_spine_h * 0.72))
        if lang == "en":
            f_sp = load_font(FONT_EN_BOLD, font_sz)
            sp_text = "AI & PHILOSOPHY   ·   HOOOSBERG"
            sp_im = Image.new("RGBA", (trim_h_px - 360, spine_px), (0, 0, 0, 0))
            sp_dr = ImageDraw.Draw(sp_im)
            bb = sp_dr.textbbox((0, 0), sp_text, font=f_sp)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            sp_dr.text(((sp_im.width - tw) // 2, (spine_px - th) // 2 - bb[1]), sp_text, font=f_sp, fill=IVORY)
            rot = sp_im.rotate(-90, expand=True)  # Top-to-bottom standard US spine orientation
            canvas.paste(rot, (spine_x0, back_y0 + 180), rot)
        else:
            # Authentic Japanese vertical spine typography: upright Kanji/Kana + rotated Latin author
            f_sp_ja = load_font(FONT_JA_SERIF, min(34, int(avail_spine_h * 0.70)))
            f_sp_en = load_font(FONT_EN_SERIF, min(30, int(avail_spine_h * 0.64)))
            upright_chars = ["A", "I", "と", "哲", "学", "・"]
            step = int(f_sp_ja.size * 1.24)

            # Pre-render rotated author 'Hooosberg' (-90 deg clockwise)
            auth_txt = "Hooosberg"
            abb = draw.textbbox((0, 0), auth_txt, font=f_sp_en)
            aw, ah = abb[2] - abb[0], abb[3] - abb[1]
            auth_im = Image.new("RGBA", (aw + 8, spine_px), (0, 0, 0, 0))
            auth_dr = ImageDraw.Draw(auth_im)
            auth_dr.text((4 - abb[0], (spine_px - ah) // 2 - abb[1]), auth_txt, font=f_sp_en, fill=IVORY)
            auth_rot = auth_im.rotate(-90, expand=True)

            total_block_h = len(upright_chars) * step + 14 + auth_rot.height
            cur_y = back_y0 + (trim_h_px - total_block_h) // 2
            for ch in upright_chars:
                cbb = draw.textbbox((0, 0), ch, font=f_sp_ja)
                cw, ch_h = cbb[2] - cbb[0], cbb[3] - cbb[1]
                cx = spine_x0 + (spine_px - cw) // 2 - cbb[0]
                draw.text((cx, cur_y - cbb[1] + (step - ch_h) // 2), ch, font=f_sp_ja, fill=IVORY if ch != "・" else GOLD_BRIGHT)
                cur_y += step
            canvas.paste(auth_rot, (spine_x0, cur_y + 14), auth_rot)

    out_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_pdf_path, "PDF", resolution=300.0)
    return {
        "pages": page_count,
        "spine_in": spine_w_in,
        "total_w_in": round(total_w_in, 4),
        "total_h_in": round(total_h_in, 4),
        "pixels": (W_px, H_px),
    }


def main():
    build_vertical_cover("zh", "cover-zh.jpg")
    build_vertical_cover("en", "cover-en.jpg")
    build_vertical_cover("ja", "cover-ja.jpg")
    build_social_banner("zh", "social-banner-zh.png")
    build_social_banner("en", "social-banner-en.png")
    build_social_banner("ja", "social-banner-ja.png")
    print("Generated 3 vertical 300-DPI covers + 3 social banners in assets/covers/")


if __name__ == "__main__":
    main()
