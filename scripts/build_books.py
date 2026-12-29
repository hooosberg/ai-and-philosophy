#!/usr/bin/env python3
"""
Deterministic Multi-Format Publishing Pipeline for 'AI & Philosophy' (The Open-Source Green Book).
Compiles Trilingual Markdown manuscripts (zh, en, ja) + 48 verified museum plates + Index of Plates into:
  1. Pure-static Online Classical Web Reader (dist/web/{zh,en,ja}/)
  2. W3C / Apple Books / Amazon Kindle Reflowable EPUB 3.0 (dist/releases/*.epub & dist/kdp/*)
  3. Two-Pass Typeset Print & Reader PDFs with Mirrored Spine Gutters, Running Headers, Outer Page Numbers,
     Exact Dot-Leader TOC Page Numbers, 300+ DPI Print-Gamma Plates, and KDP Full-Wrap Paperback Covers!
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import generate_covers  # noqa: E402

DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
MS_DIR = ROOT / "manuscript"
DIST_DIR = ROOT / "dist"
DIST_WEB = DIST_DIR / "web"
DIST_REL = DIST_DIR / "releases"
DIST_KDP = DIST_DIR / "kdp"
DIST_TMP = DIST_DIR / "_tmp"

EDITIONS = {
    "zh": {
        "html_lang": "zh-CN",
        "dc_lang": "zh-CN",
        "book_id": "urn:uuid:6c90f4b2-2026-4a12-9b01-01a1b00c0301",
        "series": "The Open-Source Green Book",
        "main_title": "AI与哲学",
        "subtitle": "算力洪流里的十六把古典手术刀",
        "title": "AI与哲学：算力洪流里的十六把古典手术刀",
        "short_title": "AI与哲学 · 绿皮书",
        "author": "湖森堡 (Hooosberg)",
        "cover": "cover-zh.jpg",
        "banner": "social-banner-zh.png",
        "epub_name": "ai-and-philosophy-zh.epub",
        "pdf_name": "ai-and-philosophy-zh.pdf",
        "kdp_trim": False,
        "web_free_download": True,
        "plates_title": "馆藏名画总目（全四十八幅）",
        "plates_intro": "本书各章所配四十八幅绘画均为创作者逝世逾百年的公有领域传世名作（PD-Old-100 / PD-Art）及各大博物馆开放馆藏图像。兹按章节顺序汇录画家、作品年代与馆藏机构如下：",
        "plate_prefix": "图",
        "ui": {
            "toc": "全书总目录",
            "preface": "自序",
            "copyright": "版权与版本说明",
            "afterword": "后记",
            "github_btn": "⭐ GitHub 开源绿皮书主仓",
            "dl_pdf": "⬇ 免费下载典藏 PDF",
            "dl_epub": "⬇ 免费下载流式 EPUB",
            "amz_badge": "v1.0 四卷十六章全本完结 · 100% 免登录免费读",
            "copy_btn": "复制本章刀法提示词",
            "copied": "已复制",
            "prev": "← 上一章",
            "next": "下一章 →",
            "home_link": "https://hooosberg.com",
            "home_label": "个人博客 hooosberg.com",
        },
    },
    "en": {
        "html_lang": "en",
        "dc_lang": "en",
        "book_id": "urn:uuid:6c90f4b2-2026-4a12-9b02-01a1b00c0302",
        "series": "The Open-Source Green Book",
        "main_title": "AI & Philosophy",
        "subtitle": "Sixteen Classical Razors for Thinking and Building with Machines",
        "title": "AI & Philosophy: Sixteen Classical Razors for Thinking and Building with Machines",
        "short_title": "AI & Philosophy",
        "author": "Hooosberg",
        "cover": "cover-en.jpg",
        "banner": "social-banner-en.png",
        "epub_name": "ai-and-philosophy-en.epub",
        "pdf_name": "ai-and-philosophy-en.pdf",
        "kdp_epub_name": "ai-and-philosophy-en-kindle.epub",
        "kdp_pdf_name": "ai-and-philosophy-en-paperback-interior-5.5x8.5.pdf",
        "kdp_wrap_name": "ai-and-philosophy-en-paperback-wrap-cover-5.5x8.5.pdf",
        "kdp_trim": True,
        "web_free_download": False,
        "plates_title": "Index of Museum Masterworks (48 Plates)",
        "plates_intro": "All forty-eight historical plates reproduced in this book are Public Domain masterworks (PD-Old-100 / PD-Art) and open-access museum collection works, credited below in order of appearance to their respective artists and holding institutions.",
        "plate_prefix": "Plate",
        "ui": {
            "toc": "Contents",
            "preface": "Preface",
            "copyright": "Copyright & Edition Notice",
            "afterword": "Afterword",
            "github_btn": "⭐ GitHub Open-Source Repo",
            "dl_pdf": "Print Edition (Amazon)",
            "dl_epub": "Kindle Edition (Amazon)",
            "amz_badge": "Complete 16-Chapter Edition · Free Open-Access Web Reader · Official Kindle & Paperback on Amazon",
            "copy_btn": "Copy Razor Prompt",
            "copied": "Copied",
            "prev": "← Previous",
            "next": "Next →",
            "home_link": "https://hooosberg.com/en",
            "home_label": "hooosberg.com/en",
        },
    },
    "ja": {
        "html_lang": "ja",
        "dc_lang": "ja",
        "book_id": "urn:uuid:6c90f4b2-2026-4a12-9b03-01a1b00c0303",
        "series": "The Open-Source Green Book",
        "main_title": "AIと哲学",
        "subtitle": "無限計算時代を生き抜く16の古典的「思考の刃」",
        "title": "AIと哲学：無限計算時代を生き抜く16の古典的「思考の刃」",
        "short_title": "AIと哲学 · 緑皮書",
        "author": "Hooosberg",
        "cover": "cover-ja.jpg",
        "banner": "social-banner-ja.png",
        "epub_name": "ai-and-philosophy-ja.epub",
        "pdf_name": "ai-and-philosophy-ja.pdf",
        "kdp_epub_name": "ai-and-philosophy-ja-kindle.epub",
        "kdp_pdf_name": "ai-and-philosophy-ja-paperback-interior-5.5x8.5.pdf",
        "kdp_wrap_name": "ai-and-philosophy-ja-paperback-wrap-cover-5.5x8.5.pdf",
        "kdp_trim": True,
        "web_free_download": False,
        "plates_title": "収録名画総目録（全48点）",
        "plates_intro": "本書各章に収録された全48点の歴史的絵画は、すべて作者没後100年以上を経過したパブリックドメイン名作（PD-Old-100 / PD-Art）および各美術館のオープンアクセス収蔵品です。掲載順に作者・制作年・所蔵機関を以下に記します。",
        "plate_prefix": "図",
        "ui": {
            "toc": "目次",
            "preface": "序文",
            "copyright": "著作権およびエディション表示",
            "afterword": "あとがき",
            "github_btn": "⭐ GitHub 公式リポジトリ",
            "dl_pdf": "ペーパーバック版",
            "dl_epub": "Kindle 版",
            "amz_badge": "全4巻16章完全版 · Web 全文無料公開 · Amazon.co.jp Kindle・ペーパーバック出版",
            "copy_btn": "実践刀法プロンプトをコピー",
            "copied": "コピー完了",
            "prev": "← 前へ",
            "next": "次へ →",
            "home_link": "https://hooosberg.com/en",
            "home_label": "hooosberg.com/en",
        },
    },
}


def prepare_print_plates(plates: list[dict]) -> Path:
    """
    Prepare print-compensated plate JPEGs in dist/_tmp/print_plates/:
    Applies shadow-lifting gamma compensation strictly to dark chiaroscuro paintings (mean luminance < 88)
    so uncoated book paper preserves museum detail without muddying dark tones.
    """
    out_dir = DIST_TMP / "print_plates"
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in plates:
        src = ROOT / p["jpg"]
        dst = out_dir / f"{p['id']}.jpg"
        with Image.open(src) as im:
            rgb = im.convert("RGB")
            gray = rgb.convert("L")
            hist = gray.histogram()
            total_px = sum(hist)
            mean_lum = sum(i * count for i, count in enumerate(hist)) / max(1, total_px)
            if mean_lum < 88.0:
                gamma = 0.80 if mean_lum < 62.0 else 0.86
                lut = [min(255, int(round(((i / 255.0) ** gamma) * 255.0))) for i in range(256)]
                lifted = rgb.point(lut * 3)
                lifted = ImageEnhance.Contrast(lifted).enhance(1.04)
                lifted.save(dst, "JPEG", quality=93, optimize=True, dpi=(300, 300))
            else:
                rgb.save(dst, "JPEG", quality=93, optimize=True, dpi=(300, 300))
    return out_dir


def generate_plates_index_md(lang: str, plates: list[dict]) -> str:
    """Generate clean back-matter Markdown listing all 48 museum masterworks."""
    cfg = EDITIONS[lang]
    lines = [f"# {cfg['plates_title']}", "", cfg["plates_intro"], ""]
    sep = "-" if lang in ("zh", "ja") else "."
    for p in plates:
        ch = p["chapter"]
        idx = p["plate_index"]
        cap = p[f"caption_{lang}"]
        lines.append(f"- **{cfg['plate_prefix']} {ch}{sep}{idx}**: {cap}")
    return "\n".join(lines) + "\n"


def inline_md_to_xhtml(text: str) -> str:
    """Convert inline Markdown (**bold**, *italic*, `code`, [label](url)) to strict XHTML."""
    tokens: list[str] = []

    def save_token(xhtml_frag: str) -> str:
        idx = len(tokens)
        tokens.append(xhtml_frag)
        return f"@@TOK{idx}@@"

    def repl_code(m):
        return save_token(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`]+)`", repl_code, text)

    def repl_link(m):
        lbl = html.escape(m.group(1))
        href = html.escape(m.group(2), quote=True)
        return save_token(f'<a href="{href}">{lbl}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    escaped = html.escape(text)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)

    for idx, frag in enumerate(tokens):
        escaped = escaped.replace(f"@@TOK{idx}@@", frag)
    return escaped


def md_to_xhtml_body(md_text: str, img_mode: str = "web", copy_label: str = "Copy", print_plates_dir: Path | None = None) -> tuple[str, str]:
    """
    Convert structured chapter Markdown into clean, valid XHTML5 body fragment.
    """
    lines = md_text.splitlines()
    out: list[str] = []
    h1_title = ""
    i = 0
    in_list = False

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    while i < len(lines):
        raw = lines[i]
        s = raw.strip()

        if not s:
            close_list()
            i += 1
            continue

        if s.startswith("```"):
            close_list()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_escaped = html.escape("\n".join(code_lines).strip())
            if img_mode == "web":
                out.append(
                    f'<div class="razor-box">'
                    f'<div class="razor-toolbar"><button type="button" class="copy-btn" onclick="copyRazor(this)">{html.escape(copy_label)}</button></div>'
                    f'<pre class="razor-pre"><code>{code_escaped}</code></pre>'
                    f'</div>'
                )
            elif img_mode == "epub":
                epub_lines = "<br />".join(html.escape(ln) for ln in "\n".join(code_lines).strip().splitlines())
                out.append(f'<div class="razor-box"><p class="razor-text">{epub_lines}</p></div>')
            else:
                out.append(f'<div class="razor-box"><pre class="razor-pre"><code>{code_escaped}</code></pre></div>')
            continue

        if s == "---":
            close_list()
            out.append('<hr class="section-rule" />')
            i += 1
            continue

        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m_img:
            close_list()
            alt_txt = html.escape(m_img.group(1), quote=True)
            orig_src = m_img.group(2)
            stem = Path(orig_src).stem
            if img_mode == "web":
                src = f"../assets/plates/{stem}.webp"
            elif img_mode == "epub":
                src = f"images/{stem}.jpg"
            else:
                p_dir = print_plates_dir if print_plates_dir else (ASSETS_DIR / "plates")
                src = (p_dir / f"{stem}.jpg").as_uri()

            caption_html = ""
            if i + 1 < len(lines) and lines[i + 1].strip().startswith("*") and lines[i + 1].strip().endswith("*"):
                cap_raw = lines[i + 1].strip().strip("*")
                caption_html = f'<figcaption>{inline_md_to_xhtml(cap_raw)}</figcaption>'
                i += 1

            lazy_attr = ' loading="lazy"' if img_mode == "web" else ""
            out.append(
                f'<figure class="plate-figure">'
                f'<img src="{html.escape(src, quote=True)}" alt="{alt_txt}"{lazy_attr} />'
                f'{caption_html}'
                f'</figure>'
            )
            i += 1
            continue

        if s.startswith("# "):
            close_list()
            t = s[2:].strip()
            if not h1_title:
                h1_title = t
            out.append(f"<h1>{inline_md_to_xhtml(t)}</h1>")
            i += 1
            continue
        if s.startswith("## "):
            close_list()
            out.append(f"<h2>{inline_md_to_xhtml(s[3:].strip())}</h2>")
            i += 1
            continue
        if s.startswith("### "):
            close_list()
            out.append(f"<h3>{inline_md_to_xhtml(s[4:].strip())}</h3>")
            i += 1
            continue

        if s.startswith(">"):
            close_list()
            bq_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            bq_inner = "<br />".join(inline_md_to_xhtml(x) for x in bq_lines if x)
            out.append(f'<blockquote class="canon-quote"><p>{bq_inner}</p></blockquote>')
            continue

        if s.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_md_to_xhtml(s[2:].strip())}</li>")
            i += 1
            continue

        close_list()
        para_parts = [s]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", ">", "- ", "```", "![", "---")):
                break
            para_parts.append(nxt)
            i += 1
        para_html = "<br />".join(inline_md_to_xhtml(p) for p in para_parts)
        out.append(f"<p>{para_html}</p>")

    close_list()
    return h1_title, "\n".join(out)


WEB_CSS = """
:root {
  --bg: #F6F2E9;
  --paper: #FCF9F2;
  --green: #12281F;
  --green-soft: #1B3B2E;
  --gold: #B68F40;
  --gold-light: #D8B76E;
  --ink: #1F2421;
  --muted: #5A625C;
  --line: #DFD7C5;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: "Songti SC", "STSong", "Hiragino Mincho ProN", "Yu Mincho", Georgia, "Times New Roman", serif;
  line-height: 1.85;
  font-size: 18px;
  -webkit-font-smoothing: antialiased;
}
.topbar {
  background: var(--green);
  color: #F2EBDC;
  border-bottom: 2px solid var(--gold);
  padding: 12px 20px;
  position: sticky;
  top: 0;
  z-index: 50;
}
.topbar-inner {
  max-width: 980px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px 16px;
}
.brand {
  color: #F2EBDC;
  text-decoration: none;
  font-weight: 700;
  letter-spacing: 0.04em;
  font-size: 16px;
}
.top-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: 13px;
}
.btn-pill {
  display: inline-flex;
  align-items: center;
  padding: 5px 12px;
  border-radius: 999px;
  text-decoration: none;
  border: 1px solid rgba(216, 183, 110, 0.55);
  color: #F2EBDC;
  background: rgba(255, 255, 255, 0.06);
  font-weight: 600;
}
.btn-pill:hover { background: rgba(216, 183, 110, 0.2); }
.btn-pill--gold {
  background: var(--gold);
  color: #102119;
  border-color: var(--gold-light);
}
.lang-switch a {
  color: #C9C2B0;
  text-decoration: none;
  margin-left: 6px;
  padding: 3px 7px;
  border-radius: 4px;
}
.lang-switch a.active {
  color: #102119;
  background: var(--gold-light);
  font-weight: 700;
}
.container {
  max-width: 780px;
  margin: 36px auto 72px;
  padding: 40px 44px;
  background: var(--paper);
  border: 1px solid var(--line);
  box-shadow: 0 10px 32px rgba(18, 40, 31, 0.05);
}
@media (max-width: 680px) {
  .container { margin: 12px; padding: 24px 20px; }
  body { font-size: 16.5px; }
}
h1 {
  font-size: 1.9em;
  line-height: 1.32;
  color: var(--green);
  margin: 0 0 10px;
  border-bottom: 1px solid var(--line);
  padding-bottom: 14px;
}
h2 {
  font-size: 1.32em;
  color: var(--green-soft);
  margin: 40px 0 16px;
  letter-spacing: 0.02em;
}
h3 {
  font-size: 1.12em;
  color: var(--green);
  margin: 28px 0 12px;
}
p { margin: 0 0 1.25em; text-align: justify; }
a { color: var(--green-soft); text-underline-offset: 3px; }
.canon-quote {
  margin: 22px 0 26px;
  padding: 14px 20px;
  background: #F3EDE0;
  border-left: 4px solid var(--gold);
  color: #2C332E;
  font-size: 0.94em;
}
.canon-quote p { margin: 0; }
.plate-figure {
  margin: 30px 0;
  text-align: center;
}
.plate-figure img {
  max-width: 100%;
  height: auto;
  border: 1px solid #C9BFA9;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.09);
}
.plate-figure figcaption {
  margin-top: 9px;
  font-size: 0.84em;
  color: var(--muted);
}
.section-rule {
  border: 0;
  border-top: 1px solid var(--line);
  margin: 36px 0 24px;
}
.razor-box {
  background: #13281F;
  color: #F2EBDC;
  border: 1px solid var(--gold);
  border-radius: 8px;
  overflow: hidden;
  margin: 16px 0 22px;
}
.razor-toolbar {
  display: flex;
  justify-content: flex-end;
  padding: 8px 12px;
  background: rgba(0, 0, 0, 0.24);
  border-bottom: 1px solid rgba(216, 183, 110, 0.28);
}
.copy-btn {
  cursor: pointer;
  background: var(--gold);
  color: #11241B;
  border: 0;
  border-radius: 4px;
  padding: 4px 11px;
  font-size: 12.5px;
  font-weight: 700;
}
.razor-pre {
  margin: 0;
  padding: 16px 18px;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, monospace;
  font-size: 14px;
  line-height: 1.65;
}
.hero-card {
  display: grid;
  grid-template-columns: 210px 1fr;
  gap: 28px;
  align-items: center;
  margin-bottom: 32px;
  padding-bottom: 28px;
  border-bottom: 1px solid var(--line);
}
@media (max-width: 640px) {
  .hero-card { grid-template-columns: 1fr; text-align: center; }
  .hero-card img { margin: 0 auto; }
}
.hero-card img {
  width: 200px;
  border-radius: 4px;
  box-shadow: 0 10px 26px rgba(18, 40, 31, 0.24);
}
.badge-bar {
  display: inline-block;
  font-family: -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--green);
  background: #EAE2CE;
  border: 1px solid var(--gold);
  padding: 4px 10px;
  border-radius: 4px;
  margin-bottom: 10px;
}
.vol-heading {
  margin: 30px 0 12px;
  padding: 8px 14px;
  background: var(--green);
  color: #F2EBDC;
  font-size: 1.02em;
  border-left: 4px solid var(--gold);
}
.toc-list {
  list-style: none;
  padding: 0;
  margin: 0;
}
.toc-list li {
  border-bottom: 1px dashed var(--line);
  padding: 10px 4px;
}
.toc-list a {
  text-decoration: none;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
}
.toc-list a:hover strong { color: var(--gold); }
.toc-sub {
  display: block;
  font-size: 0.86em;
  color: var(--muted);
}
.pager {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 44px;
  padding-top: 20px;
  border-top: 1px solid var(--line);
  font-family: -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 14px;
}
.pager a {
  text-decoration: none;
  font-weight: 600;
  padding: 8px 14px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--bg);
}
.footer-note {
  text-align: center;
  font-size: 13px;
  color: var(--muted);
  margin-top: 34px;
  font-family: -apple-system, BlinkMacSystemFont, sans-serif;
}
"""

EPUB_CSS = """
html {
  -webkit-text-size-adjust: 100%;
}
body {
  font-family: "Songti SC", "STSong", "Hiragino Mincho ProN", Georgia, serif;
  line-height: 1.76;
  margin: 0;
  padding: 0;
  word-wrap: break-word;
  overflow-wrap: break-word;
  widows: 2;
  orphans: 2;
}
figure, div, blockquote, img, p, h1, h2, h3, ul, ol, li, hr {
  box-sizing: border-box;
  max-width: 100%;
}
h1 {
  font-size: 1.62em;
  line-height: 1.32;
  border-bottom: 1px solid rgba(182, 143, 64, 0.55);
  padding-bottom: 0.38em;
  margin: 0.5em 0 0.65em 0;
  break-after: avoid;
  page-break-after: avoid;
}
h2 {
  font-size: 1.24em;
  line-height: 1.36;
  margin: 1.45em 0 0.55em 0;
  break-after: avoid;
  page-break-after: avoid;
}
h3 {
  font-size: 1.08em;
  line-height: 1.4;
  margin: 1.15em 0 0.45em 0;
  break-after: avoid;
  page-break-after: avoid;
}
p {
  margin: 0 0 0.95em 0;
  text-align: justify;
}
li {
  margin-bottom: 0.38em;
  line-height: 1.58;
}
a, code {
  overflow-wrap: anywhere;
  word-break: break-word;
}
code {
  font-family: "SF Mono", ui-monospace, Menlo, monospace;
  font-size: 0.88em;
}
.cover-wrap {
  text-align: center;
  margin: 0;
  padding: 0;
  break-inside: avoid;
  page-break-inside: avoid;
}
.cover-img {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  max-height: 76vh;
  width: auto;
  height: auto;
  object-fit: contain;
}
.canon-quote {
  margin: 1.05em 0;
  padding: 0.72em 0.95em;
  border-left: 3px solid #B68F40;
  background-color: rgba(182, 143, 64, 0.10);
  font-size: 0.93em;
  break-inside: avoid;
  page-break-inside: avoid;
}
.canon-quote p {
  margin: 0;
}
.plate-figure {
  display: block;
  margin: 1.05em 0;
  padding: 0;
  text-align: center;
  break-inside: avoid;
  page-break-inside: avoid;
}
.plate-figure img {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  max-height: 48vh;
  width: auto;
  height: auto;
  object-fit: contain;
}
.plate-figure figcaption {
  font-size: 0.81em;
  line-height: 1.45;
  opacity: 0.8;
  margin-top: 0.42em;
  text-align: center;
}
.razor-box {
  margin: 1.05em 0;
  padding: 0.82em 0.95em;
  border: 1px solid rgba(182, 143, 64, 0.65);
  border-radius: 4px;
  background-color: rgba(182, 143, 64, 0.08);
  break-inside: avoid;
  page-break-inside: avoid;
}
.razor-text {
  font-family: "SF Mono", ui-monospace, Menlo, monospace;
  font-size: 0.85em;
  line-height: 1.56;
  margin: 0;
  text-align: left;
  overflow-wrap: anywhere;
  word-wrap: break-word;
}
.section-rule {
  border: 0;
  border-top: 1px solid rgba(182, 143, 64, 0.4);
  margin: 1.35em 0;
}
.vol-divider {
  text-align: center;
  margin-top: 18vh;
  padding: 0 0.5em;
}
"""


COMMERCIAL_VAULT_DIR: Path | None = None


def resolve_ms_lang_dir(lang: str) -> Path:
    if COMMERCIAL_VAULT_DIR is not None and (COMMERCIAL_VAULT_DIR / lang / "ch16.md").exists():
        return COMMERCIAL_VAULT_DIR / lang
    return MS_DIR / lang


def get_ordered_docs(lang: str, bs: dict, plates: list[dict]) -> list[dict]:
    """Return ordered document manifest for a language edition (including back-matter Index of Plates)."""
    ms_lang = resolve_ms_lang_dir(lang)
    docs = []
    if (ms_lang / "00_copyright.md").exists():
        docs.append({"slug": "copyright", "md_text": (ms_lang / "00_copyright.md").read_text(encoding="utf-8"), "kind": "front"})
    docs.append({"slug": "preface", "md_text": (ms_lang / "00_preface.md").read_text(encoding="utf-8"), "kind": "front"})

    vol_map = {v["id"]: v[lang] for v in bs["volumes"]}
    seen_vols = set()
    for ch in bs["chapters"]:
        n = ch["num"]
        ch_path = ms_lang / f"ch{n:02d}.md"
        if not ch_path.exists():
            continue
        vid = ch["volume"]
        vol_title = vol_map[vid] if vid not in seen_vols else None
        seen_vols.add(vid)
        docs.append({
            "slug": f"ch{n:02d}",
            "md_text": ch_path.read_text(encoding="utf-8"),
            "kind": "chapter",
            "num": n,
            "volume_id": vid,
            "volume_title": vol_title,
            "meta": ch,
        })
    if (ms_lang / "99_afterword.md").exists():
        docs.append({"slug": "afterword", "md_text": (ms_lang / "99_afterword.md").read_text(encoding="utf-8"), "kind": "back"})
    docs.append({"slug": "plates_index", "md_text": generate_plates_index_md(lang, plates), "kind": "back"})
    return docs


def build_web_edition(lang: str, bs: dict, plates: list[dict]):
    cfg = EDITIONS[lang]
    ui = cfg["ui"]
    out_dir = DIST_WEB / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    docs = get_ordered_docs(lang, bs, plates)

    dl_buttons = ""
    if cfg["web_free_download"]:
        dl_buttons = (
            f'<a class="btn-pill" href="../downloads/{cfg["pdf_name"]}">{html.escape(ui["dl_pdf"])}</a>'
            f'<a class="btn-pill" href="../downloads/{cfg["epub_name"]}">{html.escape(ui["dl_epub"])}</a>'
        )
    else:
        dl_buttons = f'<a class="btn-pill" href="{ui["home_link"]}">{html.escape(ui["home_label"])}</a>'

    def wrap_page(page_title: str, inner_html: str) -> str:
        lang_links = []
        for l_code, l_label in [("zh", "中文"), ("en", "EN"), ("ja", "日本語")]:
            cls = ' class="active"' if l_code == lang else ""
            lang_links.append(f'<a href="../{l_code}/index.html"{cls}>{l_label}</a>')
        return f"""<!DOCTYPE html>
<html lang="{cfg['html_lang']}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(page_title)} | {html.escape(cfg['short_title'])}</title>
  <meta name="description" content="{html.escape(cfg['subtitle'])}" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="index.html">📗 {html.escape(cfg['short_title'])}</a>
      <div class="top-actions">
        <a class="btn-pill btn-pill--gold" href="https://github.com/hooosberg/ai-and-philosophy" target="_blank" rel="noopener">{html.escape(ui['github_btn'])}</a>
        {dl_buttons}
        <span class="lang-switch">{''.join(lang_links)}</span>
      </div>
    </div>
  </header>
  <main class="container">
    {inner_html}
    <div class="footer-note">
      Copyright © 2026 {html.escape(cfg['author'])} · <a href="{ui['home_link']}">{html.escape(ui['home_label'])}</a> · <a href="https://github.com/hooosberg/ai-and-philosophy">The Open-Source Green Book</a>
    </div>
  </main>
  <script>
    function copyRazor(btn) {{
      var code = btn.closest('.razor-box').querySelector('code').innerText;
      navigator.clipboard.writeText(code).then(function() {{
        var old = btn.innerText;
        btn.innerText = {json.dumps(ui['copied'])};
        setTimeout(function() {{ btn.innerText = old; }}, 1600);
      }});
    }}
  </script>
</body>
</html>"""

    parsed_titles = {}
    for idx, d in enumerate(docs):
        h1, body_xhtml = md_to_xhtml_body(d["md_text"], img_mode="web", copy_label=ui["copy_btn"])
        parsed_titles[d["slug"]] = h1

        prev_link = f'<a href="{docs[idx - 1]["slug"]}.html">{html.escape(ui["prev"])}</a>' if idx > 0 else f'<a href="index.html">↑ {html.escape(ui["toc"])}</a>'
        next_link = f'<a href="{docs[idx + 1]["slug"]}.html">{html.escape(ui["next"])}</a>' if idx + 1 < len(docs) else f'<a href="index.html">↑ {html.escape(ui["toc"])}</a>'
        pager = f'<nav class="pager">{prev_link}<a href="index.html">{html.escape(ui["toc"])}</a>{next_link}</nav>'
        (out_dir / f"{d['slug']}.html").write_text(wrap_page(h1, body_xhtml + pager), encoding="utf-8")

    toc_parts = [
        f'<div class="hero-card">'
        f'<img src="../assets/covers/{cfg["cover"]}" alt="{html.escape(cfg["title"])}" />'
        f'<div>'
        f'<span class="badge-bar">{html.escape(ui["amz_badge"])}</span>'
        f'<h1>{html.escape(cfg["main_title"])}</h1>'
        f'<p><strong>{html.escape(cfg["subtitle"])}</strong></p>'
        f'<p style="margin-bottom:0;">{html.escape(cfg["author"])}</p>'
        f'</div></div>',
        f'<h2>{html.escape(ui["toc"])}</h2>',
        '<ul class="toc-list">',
    ]
    for d in docs:
        if d["kind"] == "front":
            toc_parts.append(f'<li><a href="{d["slug"]}.html"><strong>{html.escape(parsed_titles[d["slug"]])}</strong></a></li>')
    toc_parts.append("</ul>")

    for vol in bs["volumes"]:
        vid = vol["id"]
        toc_parts.append(f'<div class="vol-heading">{html.escape(vol[lang])}</div><ul class="toc-list">')
        for d in docs:
            if d.get("volume_id") == vid:
                m = d["meta"]
                sub = m[f"subtitle_{lang}"]
                toc_parts.append(
                    f'<li><a href="{d["slug"]}.html"><span><strong>{html.escape(parsed_titles[d["slug"]])}</strong>'
                    f'<span class="toc-sub">{html.escape(sub)}</span></span><span>→</span></a></li>'
                )
        toc_parts.append("</ul>")

    toc_parts.append('<ul class="toc-list" style="margin-top:20px;">')
    for d in docs:
        if d["kind"] == "back":
            toc_parts.append(f'<li><a href="{d["slug"]}.html"><strong>{html.escape(parsed_titles[d["slug"]])}</strong><span>→</span></a></li>')
    toc_parts.append("</ul>")

    (out_dir / "index.html").write_text(wrap_page(cfg["title"], "\n".join(toc_parts)), encoding="utf-8")


def build_epub_edition(lang: str, bs: dict, plates: list[dict], out_epub: Path | None = None) -> Path:
    cfg = EDITIONS[lang]
    docs = get_ordered_docs(lang, bs, plates)
    epub_path = out_epub if out_epub is not None else (DIST_REL / cfg["epub_name"])
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest_items = [
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="cover-img" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>',
        '<item id="cover-page" href="cover.xhtml" media-type="application/xhtml+xml"/>',
    ]
    spine_items = ['<itemref idref="cover-page"/>']
    nav_li = []
    ncx_navpoints = []
    chapter_xhtml_files: dict[str, str] = {}

    chapter_xhtml_files["cover.xhtml"] = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{cfg['dc_lang']}" lang="{cfg['dc_lang']}">
<head><meta charset="UTF-8"/><title>{html.escape(cfg['title'])}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body epub:type="cover">
  <div class="cover-wrap"><img class="cover-img" src="images/cover.jpg" alt="{html.escape(cfg['title'])}"/></div>
</body>
</html>"""

    play_order = 1
    for d in docs:
        if d.get("volume_title"):
            v_id = f"vol_{d['volume_id']}"
            v_fn = f"{v_id}.xhtml"
            v_title = d["volume_title"]
            chapter_xhtml_files[v_fn] = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{cfg['dc_lang']}" lang="{cfg['dc_lang']}">
<head><meta charset="UTF-8"/><title>{html.escape(v_title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><div class="vol-divider"><h1>{html.escape(v_title)}</h1></div></body>
</html>"""
            manifest_items.append(f'<item id="{v_id}" href="{v_fn}" media-type="application/xhtml+xml"/>')
            spine_items.append(f'<itemref idref="{v_id}"/>')

        slug = d["slug"]
        fn = f"{slug}.xhtml"
        h1, body_xhtml = md_to_xhtml_body(d["md_text"], img_mode="epub")
        chapter_xhtml_files[fn] = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{cfg['dc_lang']}" lang="{cfg['dc_lang']}">
<head><meta charset="UTF-8"/><title>{html.escape(h1)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
{body_xhtml}
</body>
</html>"""
        manifest_items.append(f'<item id="{slug}" href="{fn}" media-type="application/xhtml+xml"/>')
        spine_items.append(f'<itemref idref="{slug}"/>')
        nav_li.append(f'<li><a href="{fn}">{html.escape(h1)}</a></li>')
        ncx_navpoints.append(
            f'<navPoint id="np-{play_order}" playOrder="{play_order}">'
            f'<navLabel><text>{html.escape(h1)}</text></navLabel>'
            f'<content src="{fn}"/></navPoint>'
        )
        play_order += 1

    for p in plates:
        pid = p["id"]
        manifest_items.append(f'<item id="img-{pid}" href="images/{pid}.jpg" media-type="image/jpeg"/>')

    nav_xhtml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{cfg['dc_lang']}" lang="{cfg['dc_lang']}">
<head><meta charset="UTF-8"/><title>{html.escape(cfg['ui']['toc'])}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
  <nav epub:type="toc" id="toc">
    <h1>{html.escape(cfg['ui']['toc'])}</h1>
    <ol>{''.join(nav_li)}</ol>
  </nav>
</body>
</html>"""

    toc_ncx = f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{cfg['book_id']}"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>{html.escape(cfg['title'])}</text></docTitle>
  <navMap>{''.join(ncx_navpoints)}</navMap>
</ncx>"""

    content_opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="BookId" version="3.0" xml:lang="{cfg['dc_lang']}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">
    <dc:identifier id="BookId">{cfg['book_id']}</dc:identifier>
    <dc:title id="main-title">{html.escape(cfg['title'])}</dc:title>
    <dc:creator>{html.escape(cfg['author'])}</dc:creator>
    <dc:language>{cfg['dc_lang']}</dc:language>
    <dc:publisher>Hooosberg (hooosberg.com)</dc:publisher>
    <dc:rights>Copyright (c) 2026 Hooosberg. All rights reserved.</dc:rights>
    <meta property="belongs-to-collection" id="c01">{html.escape(cfg['series'])}</meta>
    <meta refines="#c01" property="collection-type">series</meta>
    <meta property="dcterms:modified">{now_iso}</meta>
    <meta name="cover" content="cover-img"/>
  </metadata>
  <manifest>
    {''.join(manifest_items)}
  </manifest>
  <spine toc="ncx">
    {''.join(spine_items)}
  </spine>
</package>"""

    container_xml = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

    with zipfile.ZipFile(epub_path, "w") as zf:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 29, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_STORED
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, "application/epub+zip")
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", EPUB_CSS, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", content_opf, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/toc.ncx", toc_ncx, compress_type=zipfile.ZIP_DEFLATED)
        for fn, content in chapter_xhtml_files.items():
            zf.writestr(f"OEBPS/{fn}", content, compress_type=zipfile.ZIP_DEFLATED)
        zf.write(ASSETS_DIR / "covers" / cfg["cover"], "OEBPS/images/cover.jpg", compress_type=zipfile.ZIP_DEFLATED)
        for p in plates:
            zf.write(ROOT / p["jpg"], f"OEBPS/images/{p['id']}.jpg", compress_type=zipfile.ZIP_DEFLATED)
    return epub_path


def find_chrome() -> str:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise RuntimeError("Chrome headless binary not found for PDF rendering.")


def extract_pdf_section_pages(pdf_path: Path, slugs: list[str]) -> tuple[int, dict[str, int]]:
    """
    Parse Pass-1 PDF page-by-page using pdftotext form-feed boundaries (\x0c)
    and locate deterministic zero-layout anchor tokens 'PGMARK_<slug>_END' for every section.
    """
    raw_txt = subprocess.check_output(["pdftotext", str(pdf_path), "-"]).decode("utf-8", errors="ignore")
    pages = raw_txt.split("\x0c")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    total_pages = len(pages)

    page_map: dict[str, int] = {}
    for slug in slugs:
        token = f"PGMARK_{slug}_END"
        found = None
        for p_idx, p_txt in enumerate(pages, start=1):
            if token in p_txt:
                found = p_idx
                break
        if found is None:
            raise RuntimeError(f"Failed to resolve physical PDF page for section '{slug}' in {pdf_path.name}")
        page_map[slug] = found
    return total_pages, page_map


def build_pdf_edition(lang: str, bs: dict, plates: list[dict], print_plates_dir: Path, kdp_interior: bool = False, out_pdf: Path | None = None) -> int:
    """
    Two-pass deterministic PDF compiler:
      Pass 1 -> Render with '00' TOC page placeholders and extract exact physical page numbers via pdftotext.
      Pass 2 -> Re-render with exact dot-leader TOC page numbers, mirrored recto/verso spine gutters,
                classical running headers, outer page numbers, and 300+ DPI shadow-compensated museum plates.
    Returns final total page count.
    """
    chrome = find_chrome()
    cfg = EDITIONS[lang]
    docs = get_ordered_docs(lang, bs, plates)
    DIST_TMP.mkdir(parents=True, exist_ok=True)
    if out_pdf is None:
        out_pdf = DIST_REL / cfg["pdf_name"]

    # Mirrored recto/verso margins (0.80in inside spine gutter, 0.56in outside edge -> exceeds KDP 0.375"-0.50" rule!)
    run_left = cfg["main_title"].upper() if lang == "en" else cfg["main_title"]
    run_right = cfg["series"].upper()

    if kdp_interior or cfg["kdp_trim"]:
        size_css = "5.5in 8.5in"
        top_m, out_m, bot_m, gut_m = "0.72in", "0.56in", "0.74in", "0.80in"
        base_pt = "9.8pt"
    else:
        size_css = "152mm 228mm"
        top_m, out_m, bot_m, gut_m = "18mm", "15mm", "19mm", "20mm"
        base_pt = "10.2pt"

    cover_uri = (ASSETS_DIR / "covers" / cfg["cover"]).as_uri()

    # Pre-parse all documents once
    parsed_docs = []
    section_titles = {}
    for d in docs:
        h1, body_xhtml = md_to_xhtml_body(d["md_text"], img_mode="pdf", print_plates_dir=print_plates_dir)
        section_titles[d["slug"]] = h1
        parsed_docs.append((d, h1, body_xhtml))

    def render_html(page_nums: dict[str, int] | None) -> str:
        is_probe = page_nums is None
        sections_html = []
        if not kdp_interior and not cfg["kdp_trim"]:
            sections_html.append(f'<section class="pdf-cover"><img src="{cover_uri}" alt="cover" /></section>')
        else:
            # Classical Half-Title / Title Page (Page 1, Recto)
            sections_html.append(
                f'<section class="half-title">'
                f'<div class="ht-kicker">{html.escape(cfg["series"].upper())}</div>'
                f'<h1>{html.escape(cfg["main_title"])}</h1>'
                f'<p class="ht-sub">{html.escape(cfg["subtitle"])}</p>'
                f'<div class="ht-rule"></div>'
                f'<p class="ht-author">{html.escape(cfg["author"])}</p>'
                f'</section>'
            )

        # Copyright immediately on Page 2 (Verso / back of Title Page, standard publishing convention!)
        copy_doc = next((item for item in parsed_docs if item[0]["slug"] == "copyright"), None)
        if copy_doc:
            probe_span = '<span class="pg-probe">PGMARK_copyright_END</span>' if is_probe else ""
            sections_html.append(f'<section class="pdf-copyright" id="sec-copyright">{probe_span}{copy_doc[2]}</section>')

        # Single-page Print Table of Contents with dot leaders & exact physical page numbers!
        toc_rows = []
        for d, h1, _ in parsed_docs:
            if d["slug"] == "copyright":
                continue
            if d.get("volume_title"):
                toc_rows.append(f'<li class="toc-vol">{html.escape(d["volume_title"])}</li>')
            toc_label = cfg["ui"]["preface"] if d["slug"] == "preface" else h1
            pno = str(page_nums[d["slug"]]) if (page_nums and d["slug"] in page_nums) else "00"
            toc_rows.append(
                f'<li class="toc-row"><a href="#sec-{d["slug"]}">'
                f'<span class="toc-title">{html.escape(toc_label)}</span>'
                f'<span class="toc-dots"></span>'
                f'<span class="toc-pno">{pno}</span>'
                f'</a></li>'
            )
        sections_html.append(
            f'<section class="pdf-toc"><h1>{html.escape(cfg["ui"]["toc"])}</h1><ul>{"".join(toc_rows)}</ul></section>'
        )

        # Remaining body chapters (Preface, Part I-IV + Chapters 1-16, Afterword, Index of Plates)
        for d, h1, body_xhtml in parsed_docs:
            if d["slug"] == "copyright":
                continue
            if d.get("volume_title"):
                sections_html.append(f'<section class="pdf-vol"><h1>{html.escape(d["volume_title"])}</h1></section>')
            cls_extra = " pdf-plates-idx" if d["slug"] == "plates_index" else ""
            probe_span = f'<span class="pg-probe">PGMARK_{d["slug"]}_END</span>' if is_probe else ""
            sections_html.append(f'<section class="pdf-chapter{cls_extra}" id="sec-{d["slug"]}">{probe_span}{body_xhtml}</section>')

        return f"""<!DOCTYPE html>
<html lang="{cfg['html_lang']}">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(cfg['title'])}</title>
  <style>
    @page {{
      size: {size_css};
      margin: {top_m} {out_m} {bot_m} {gut_m};
    }}
    @page :left {{
      margin-top: {top_m};
      margin-right: {gut_m};
      margin-bottom: {bot_m};
      margin-left: {out_m};
      @top-left {{
        content: {json.dumps(run_left, ensure_ascii=False)};
        font-family: "Songti SC", "Hiragino Mincho ProN", "Baskerville", Georgia, serif;
        font-size: 7.4pt;
        letter-spacing: 0.10em;
        color: #7A756B;
      }}
      @bottom-left {{
        content: counter(page);
        font-family: "Baskerville", Georgia, serif;
        font-size: 8.4pt;
        color: #4A463F;
      }}
    }}
    @page :right {{
      margin-top: {top_m};
      margin-right: {out_m};
      margin-bottom: {bot_m};
      margin-left: {gut_m};
      @top-right {{
        content: {json.dumps(run_right, ensure_ascii=False)};
        font-family: "Baskerville", Georgia, serif;
        font-size: 7.2pt;
        letter-spacing: 0.12em;
        color: #7A756B;
      }}
      @bottom-right {{
        content: counter(page);
        font-family: "Baskerville", Georgia, serif;
        font-size: 8.4pt;
        color: #4A463F;
      }}
    }}
    @page :first {{
      margin: {'0' if (not kdp_interior and not cfg['kdp_trim']) else f'{top_m} {out_m} {bot_m} {gut_m}'};
      @top-right {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}
    @page cleanpage {{
      @top-left {{ content: none; }}
      @top-right {{ content: none; }}
      @bottom-left {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}
    @page cleanpage:left {{
      margin-top: {top_m};
      margin-right: {gut_m};
      margin-bottom: {bot_m};
      margin-left: {out_m};
      @top-left {{ content: none; }}
      @top-right {{ content: none; }}
      @bottom-left {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}
    @page cleanpage:right {{
      margin-top: {top_m};
      margin-right: {out_m};
      margin-bottom: {bot_m};
      margin-left: {gut_m};
      @top-left {{ content: none; }}
      @top-right {{ content: none; }}
      @bottom-left {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}
    body {{
      font-family: "Songti SC", "STSong", "Hiragino Mincho ProN", "Baskerville", Georgia, serif;
      font-size: {base_pt};
      line-height: 1.68;
      color: #181C1A;
      margin: 0;
      widows: 2;
      orphans: 2;
    }}
    .pdf-cover {{
      page: cleanpage;
      page-break-after: always;
      width: 100%;
      height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #11271E;
    }}
    .pdf-cover img {{ width: 100%; height: 100%; object-fit: cover; }}
    .half-title {{
      page: cleanpage;
      page-break-after: always;
      padding: 2.1in 0.35in 0;
      text-align: center;
    }}
    .ht-kicker {{ font-size: 8.2pt; letter-spacing: 0.16em; color: #6B6559; margin-bottom: 22pt; white-space: nowrap; }}
    .pg-probe {{
      position: absolute;
      font-size: 1pt;
      line-height: 1;
      color: transparent;
      pointer-events: none;
    }}
    .half-title h1 {{ font-size: 22pt; line-height: 1.25; border: 0; color: #12281F; margin: 0 0 12pt; padding: 0; }}
    .ht-sub {{ font-size: 10.8pt; line-height: 1.45; color: #3A3F3C; margin: 0 auto; max-width: 3.4in; text-align: center; }}
    .ht-rule {{ width: 0.9in; border-top: 1pt solid #B68F40; margin: 28pt auto; }}
    .ht-author {{ font-size: 10.5pt; letter-spacing: 0.10em; color: #181C1A; text-align: center; }}
    .pdf-copyright {{
      page: cleanpage;
      page-break-before: always;
      page-break-after: always;
      padding-top: 18%;
      font-size: 8.4pt;
      line-height: 1.62;
      color: #3B403D;
    }}
    .pdf-copyright h1 {{ font-size: 11.5pt; margin-bottom: 8pt; }}
    .pdf-copyright ul {{ padding-left: 14pt; }}
    .pdf-copyright li {{ margin-bottom: 5pt; }}
    .pdf-toc {{
      page: cleanpage;
      page-break-before: always;
      page-break-after: always;
    }}
    .pdf-toc h1 {{ margin-bottom: 6pt; padding-bottom: 4pt; font-size: 13.8pt; }}
    .pdf-toc ul {{ list-style: none; padding: 0; margin: 0; }}
    .pdf-toc li.toc-vol {{
      font-weight: bold;
      color: #12281F;
      border-bottom: 0.8pt solid #12281F;
      margin-top: 6.2pt;
      padding: 2pt 0 1.5pt;
      font-size: 8.5pt;
    }}
    .pdf-toc li.toc-row {{ padding: 1.75pt 0; font-size: 8.3pt; line-height: 1.38; }}
    .pdf-toc li.toc-row a {{
      display: flex;
      align-items: baseline;
      color: #181C1A;
      text-decoration: none;
    }}
    .toc-title {{ flex: 0 1 auto; padding-right: 4pt; }}
    .toc-dots {{
      flex: 1 1 auto;
      border-bottom: 0.6pt dotted #AAA292;
      margin: 0 4pt;
      min-width: 14pt;
    }}
    .toc-pno {{
      flex: 0 0 auto;
      font-variant-numeric: tabular-nums;
      color: #333;
      min-width: 16pt;
      text-align: right;
    }}
    .pdf-vol {{
      page: cleanpage;
      page-break-before: always;
      page-break-after: always;
      padding-top: 34%;
      text-align: center;
    }}
    .pdf-vol h1 {{
      font-size: 16pt;
      line-height: 1.4;
      border-top: 1.4pt solid #12281F;
      border-bottom: 1.4pt solid #12281F;
      padding: 14pt 0;
    }}
    .pdf-chapter {{ page-break-before: always; }}
    .pdf-plates-idx ul {{ padding-left: 14pt; font-size: 8.3pt; line-height: 1.5; }}
    .pdf-plates-idx li {{ margin-bottom: 3.2pt; }}
    h1 {{ font-size: 14.8pt; line-height: 1.3; color: #12281F; border-bottom: 0.8pt solid #C5B798; padding-bottom: 5pt; margin: 0 0 9pt; page-break-after: avoid; }}
    h2 {{ font-size: 11.4pt; color: #1B3B2E; margin: 14pt 0 6pt; page-break-after: avoid; }}
    h3 {{ font-size: 10pt; color: #12281F; margin: 11pt 0 5pt; page-break-after: avoid; }}
    p {{ margin: 0 0 7.8pt; text-align: justify; }}
    a {{ color: #181C1A; text-decoration: none; }}
    .canon-quote {{
      margin: 9pt 0 11pt;
      padding: 6.5pt 9.5pt;
      background: #F4EFE4;
      border-left: 2.4pt solid #B68F40;
      font-size: 8.8pt;
      line-height: 1.56;
      page-break-inside: avoid;
    }}
    .canon-quote p {{ margin: 0; }}
    .plate-figure {{
      margin: 10pt 0;
      text-align: center;
      page-break-inside: avoid;
    }}
    /* Strictly <= 3.50in x 2.22in -> guarantees >= 340-520 DPI across all 48 museum plates! */
    .plate-figure img {{
      max-width: 3.50in;
      max-height: 2.22in;
      width: auto;
      height: auto;
      border: 0.5pt solid #B8AE99;
    }}
    .plate-figure figcaption {{
      font-size: 7.8pt;
      color: #555;
      margin-top: 3.5pt;
    }}
    .section-rule {{ border: 0; border-top: 0.6pt solid #D4CBB8; margin: 12pt 0 9pt; }}
    .razor-box {{
      border: 0.8pt solid #12281F;
      background: #F5F2EA;
      padding: 7.5pt 9.5pt;
      border-radius: 3pt;
      page-break-inside: avoid;
    }}
    .razor-pre {{
      margin: 0;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: ui-monospace, Menlo, monospace;
      font-size: 8.1pt;
      line-height: 1.48;
    }}
  </style>
</head>
<body>
{''.join(sections_html)}
</body>
</html>"""

    tag = f"{lang}_{'kdp' if kdp_interior else 'rel'}"
    tmp_html = DIST_TMP / f"book_{tag}.html"
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    # Pass 1: Render with zero-layout PGMARK probes & measure exact physical page numbers
    all_slugs = [d["slug"] for d, _, _ in parsed_docs]
    tmp_html.write_text(render_html(None), encoding="utf-8")
    subprocess.run(
        [chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}", tmp_html.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    _, page_map = extract_pdf_section_pages(out_pdf, all_slugs)

    # Pass 2: Inject exact dot-leader TOC page numbers (without probe text) & render final print PDF
    tmp_html.write_text(render_html(page_map), encoding="utf-8")
    subprocess.run(
        [chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}", tmp_html.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    raw_final = subprocess.check_output(["pdftotext", str(out_pdf), "-"]).decode("utf-8", errors="ignore").split("\x0c")
    if raw_final and not raw_final[-1].strip():
        raw_final = raw_final[:-1]
    return len(raw_final)


def build_gateway_index():
    gateway = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AI &amp; Philosophy · The Open-Source Green Book | Hooosberg</title>
  <link rel="stylesheet" href="assets/style.css" />
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <span class="brand">📗 AI &amp; Philosophy · The Open-Source Green Book</span>
      <div class="top-actions">
        <a class="btn-pill btn-pill--gold" href="https://github.com/hooosberg/ai-and-philosophy">⭐ Star on GitHub</a>
        <a class="btn-pill" href="https://hooosberg.com">hooosberg.com</a>
      </div>
    </div>
  </header>
  <main class="container">
    <h1>AI &amp; Philosophy · 多语种开源绿皮书馆</h1>
    <p>16 个古典哲学真命题 × 16 篇一线 AI 工程反常识随笔 × 48 幅博物馆公版名画真迹 × 16 张实战刀法卡。中、英、日三语全十六章完整版免登录在线畅读；英、日正式版同步发行 Amazon Kindle 与 5.5"×8.5" 按需印刷平装书。</p>
    <ul class="toc-list">
      <li><a href="zh/index.html"><span><strong>简体中文版 · 《AI与哲学：算力洪流里的十六把古典手术刀》</strong><span class="toc-sub">v1.0 全本完结（4 卷 16 章全文 + 48 幅馆藏真迹 + 馆藏名画总目 + EPUB/PDF 直下）</span></span><span>进入阅读 →</span></a></li>
      <li><a href="en/index.html"><span><strong>English Edition · AI &amp; Philosophy: Sixteen Classical Razors for Thinking and Building with Machines</strong><span class="toc-sub">v1.0 Complete 16-Chapter Edition · Full-Text Web Reader &amp; Amazon.com Kindle / Paperback</span></span><span>Read Online →</span></a></li>
      <li><a href="ja/index.html"><span><strong>日本語版 · 『AIと哲学：無限計算時代を生き抜く16の古典的「思考の刃」』</strong><span class="toc-sub">v1.0 全16章完全版 · 全文オンライン閲覧 &amp; Amazon.co.jp Kindle・ペーパーバック</span></span><span>オンライン閲覧 →</span></a></li>
    </ul>
  </main>
</body>
</html>"""
    (DIST_WEB / "index.html").write_text(gateway, encoding="utf-8")


def main():
    global COMMERCIAL_VAULT_DIR
    args = sys.argv[1:]
    if "--commercial-vault" in args:
        idx = args.index("--commercial-vault")
        if idx + 1 >= len(args):
            raise SystemExit("Usage: --commercial-vault <dir>")
        COMMERCIAL_VAULT_DIR = Path(args[idx + 1]).resolve()

    clean = "--no-clean" not in args
    if clean and DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)

    # Regenerate fresh covers first so covers & manuscripts can never drift
    generate_covers.main()

    bs = json.loads((DATA_DIR / "book_structure.json").read_text(encoding="utf-8"))
    plates = json.loads((DATA_DIR / "plates_catalog.json").read_text(encoding="utf-8"))

    DIST_REL.mkdir(parents=True, exist_ok=True)
    print_plates_dir = prepare_print_plates(plates)

    for lang in ("zh", "en", "ja"):
        cfg = EDITIONS[lang]
        ms_lang = resolve_ms_lang_dir(lang)
        has_full_16 = all((ms_lang / f"ch{n:02d}.md").exists() for n in range(1, 17))

        if cfg["kdp_trim"]:
            if not has_full_16:
                print(
                    f"[{lang.upper()} Sample Preview] Public repo holds Preface + Chapter 1 preview only; "
                    f"pass --commercial-vault <dir> to compile full 16-chapter Amazon KDP bundle."
                )
                continue
            DIST_KDP.mkdir(parents=True, exist_ok=True)
            kdp_lang_dir = DIST_KDP / lang
            kdp_lang_dir.mkdir(parents=True, exist_ok=True)
            epub_path = build_epub_edition(lang, bs, plates, out_epub=kdp_lang_dir / cfg["kdp_epub_name"])
            pdf_path = kdp_lang_dir / cfg["kdp_pdf_name"]
            pages = build_pdf_edition(lang, bs, plates, print_plates_dir=print_plates_dir, kdp_interior=True, out_pdf=pdf_path)
            shutil.copy2(ASSETS_DIR / "covers" / cfg["cover"], kdp_lang_dir / f"kindle-front-{cfg['cover']}")
            wrap_info = generate_covers.build_kdp_paperback_wrap_pdf(
                lang=lang,
                page_count=pages,
                out_pdf_path=kdp_lang_dir / cfg["kdp_wrap_name"],
            )
            print(
                f"[{lang.upper()} KDP Bundle] {pages} pages | Spine {wrap_info['spine_in']:.4f}\" | "
                f"Wrap Cover {wrap_info['total_w_in']}\"x{wrap_info['total_h_in']}\" ({wrap_info['pixels'][0]}x{wrap_info['pixels'][1]} px @ 300 DPI)"
            )
        else:
            epub_path = build_epub_edition(lang, bs, plates, out_epub=DIST_REL / cfg["epub_name"])
            pdf_path = DIST_REL / cfg["pdf_name"]
            pages = build_pdf_edition(lang, bs, plates, print_plates_dir=print_plates_dir, kdp_interior=False, out_pdf=pdf_path)

        epub_mb = epub_path.stat().st_size / (1024 * 1024)
        pdf_mb = pdf_path.stat().st_size / (1024 * 1024)
        print(f"[{lang.upper()} Release] EPUB ({epub_mb:.2f} MB) + PDF ({pages} pages, {pdf_mb:.2f} MB)")

    shutil.rmtree(DIST_TMP, ignore_errors=True)
    print("Open-source Chinese release & edition verification artifacts built cleanly!")


if __name__ == "__main__":
    main()
