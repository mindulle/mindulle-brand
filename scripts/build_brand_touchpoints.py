#!/usr/bin/env python3
"""
Stage 2 Brand Identity & Tactile Touchpoints Generator for mindulle/mindulle-brand.

Generates:
  1. assets/png/touchpoints/touchpoint-a-stationery-suite.png   (1600x1200)
     Studio Stationery & Blind-Debossed Seal Suite (100% neutral studio identity)
  2. assets/png/touchpoints/touchpoint-b-botanical-packaging.png (1600x1200)
     Botanical Archive Slipcase & Label Packaging (Forest / Cotton / Amber)
  3. assets/png/99designs-application/06-mindulle-identity-motifs.png (1200x1500)
     Refreshed Showcase Sheet 06 combining Seals, Horizontal Lockup, Woodcut
     Botanical Motifs (sprout · clock · pappus), and Touchpoints A & B.

All visual proofs and a contact sheet are also written to /tmp/brand-stage2-verify/.
"""

from __future__ import annotations

import base64
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SEALS_DIR = ROOT / "assets" / "svg" / "brand" / "seals"
WOODCUT_DIR = ROOT / "assets" / "svg" / "motifs" / "woodcut"
PHOTO_DIR = ROOT / "assets" / "photo"
TOUCHPOINTS_OUT = ROOT / "assets" / "png" / "touchpoints"
APP_OUT = ROOT / "assets" / "png" / "99designs-application"
VERIFY_DIR = Path("/tmp/brand-stage2-verify")

PRETENDARD_DIR = Path("/home/ubuntu/mindulle-design-system/figma-automation/assets/fonts")

# Optional sonagi-graph verify_png integration
SONAGI_GRAPH = Path("/home/ubuntu/sonagi-graph")
if SONAGI_GRAPH.exists():
    sys.path.insert(0, str(SONAGI_GRAPH))
    from graphs.adapters import mockups as m_adapter
else:
    m_adapter = None


def read_svg_inline(path: Path, extra_class: str = "") -> str:
    """Return an inline <svg> snippet stripped of XML prolog/comments."""
    raw = path.read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>", "", raw)
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    raw = raw.strip()
    if extra_class:
        raw = re.sub(
            r"<svg\b",
            f'<svg class="{extra_class}"',
            raw,
            count=1,
        )
    return raw


def data_uri_file(path: Path, mime: str) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def pretendard_font_css() -> str:
    if not PRETENDARD_DIR.exists():
        return ""
    rules = []
    weights = [
        ("Pretendard-Regular.ttf", 400),
        ("Pretendard-Medium.ttf", 500),
        ("Pretendard-SemiBold.ttf", 600),
        ("Pretendard-Bold.ttf", 700),
    ]
    for fname, w in weights:
        fp = PRETENDARD_DIR / fname
        if fp.exists():
            rules.append(
                f"@font-face {{ font-family: 'Pretendard'; src: url('{fp.as_uri()}') format('truetype'); font-weight: {w}; }}"
            )
    return "\n".join(rules)


BASE_TYPO_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
:root {
  --mat: #E9E3D8;
  --cotton: #FAF7F1;
  --cotton-deep: #F3EDE2;
  --paper: #FBF9F5;
  --ink: #161616;
  --ink-soft: #383431;
  --muted: #5F5A52;
  --muted-light: #7A746A;
  --hairline: #D4CCC0;
  --forest: #1F362B;
  --forest-dark: #15251D;
  --forest-light: #2B4739;
  --amber: #9E5A03;
  --amber-soft: #C47A1C;
  --brass: #D4B47C;
}
body {
  background: var(--paper);
  color: var(--ink);
  font-family: 'Pretendard', 'Lato', -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased;
  overflow: hidden;
}
.cotton-grain {
  background-color: var(--cotton);
  background-image:
    radial-gradient(rgba(120, 105, 86, 0.055) 0.7px, transparent 0.7px),
    radial-gradient(rgba(255, 255, 255, 0.55) 0.7px, transparent 0.7px),
    linear-gradient(135deg, rgba(255, 255, 255, 0.45) 0%, rgba(235, 227, 214, 0.18) 100%);
  background-size: 14px 14px, 19px 19px, 100% 100%;
  background-position: 0 0, 7px 9px, 0 0;
}
.linen-mat {
  background-color: var(--mat);
  background-image:
    repeating-linear-gradient(
      0deg,
      rgba(22, 22, 22, 0.014) 0px,
      rgba(22, 22, 22, 0.014) 1px,
      transparent 1px,
      transparent 5px
    ),
    repeating-linear-gradient(
      90deg,
      rgba(22, 22, 22, 0.012) 0px,
      rgba(22, 22, 22, 0.012) 1px,
      transparent 1px,
      transparent 5px
    );
}
.bookcloth {
  background-color: var(--forest);
  background-image:
    repeating-linear-gradient(
      90deg,
      rgba(255, 255, 255, 0.025) 0px,
      rgba(255, 255, 255, 0.025) 1px,
      transparent 1px,
      transparent 3px
    ),
    repeating-linear-gradient(
      0deg,
      rgba(0, 0, 0, 0.06) 0px,
      rgba(0, 0, 0, 0.06) 1px,
      transparent 1px,
      transparent 4px
    );
}
.paper-sheet {
  border: 1px solid #CFC6B8;
  box-shadow:
    0 1px 0 rgba(22, 22, 22, 0.08),
    0 12px 24px -14px rgba(24, 18, 12, 0.24);
}
.deboss-frame {
  border: 1px solid rgba(154, 141, 124, 0.34);
  box-shadow:
    inset 1px 1px 0 rgba(132, 118, 98, 0.34),
    inset -1px -1px 0 rgba(255, 255, 255, 0.92),
    1px 1px 0 rgba(255, 255, 255, 0.78);
}
"""


def build_touchpoint_a_html(stage_only: bool = False) -> str:
    """Build Touchpoint A: Studio Stationery & Blind-Debossed Seal Suite."""
    pappus_svg = read_svg_inline(WOODCUT_DIR / "motif-pappus.svg", "woodcut-svg")
    sprout_svg = read_svg_inline(WOODCUT_DIR / "motif-sprout.svg", "woodcut-svg")
    master_seal_uri = (SEALS_DIR / "master-seal-light.svg").as_uri()
    woodcut_seal_uri = (SEALS_DIR / "pilot-option2-classic-woodcut.svg").as_uri()
    lockup_uri = (SEALS_DIR / "lockup-horizontal-light.svg").as_uri()
    desk_photo_uri = (PHOTO_DIR / "editorial-desk-specimen.webp").as_uri()

    w, h = (1460, 1000) if stage_only else (1600, 1200)
    pad = "24px" if stage_only else "42px 56px 36px"

    header_html = "" if stage_only else """
      <div class="plate-rule"></div>
      <div class="plate-top">
        <span>PLATE <b>01</b> · TOUCHPOINT A</span>
        <span>STUDIO STATIONERY &amp; BLIND-DEBOSSED SEAL SUITE</span>
        <span>MINDULLE STUDIO</span>
      </div>
      <div class="plate-rule"></div>
    """
    footer_html = "" if stage_only else """
      <div class="plate-foot">
        <span>STOCK<b>350 gsm Wild Cotton · 160 gsm Archive Folio</b></span>
        <span>PROCESS<b>K100 Letterpress · Blind Deboss · Amber 7563 U</b></span>
        <span>IDENTITY<b>100% Neutral Studio Archive · Zero Contact Info</b></span>
        <span>EDITION<b>01 · 2026</b></span>
      </div>
    """

    extra_css = f"""
    body {{
      width: {w}px; height: {h}px;
      background: {'#E9E3D8' if stage_only else '#FBF9F5'};
      padding: {pad};
      display: flex; flex-direction: column;
    }}
    .plate-rule {{ height: 2px; background: #161616; flex-shrink: 0; }}
    .plate-top {{
      display: flex; justify-content: space-between; align-items: baseline;
      margin: 10px 0; font-family: 'JetBrains Mono', monospace;
      font-size: 11px; letter-spacing: 0.16em; color: var(--muted); text-transform: uppercase;
    }}
    .plate-top b {{ color: var(--amber); font-weight: 700; }}
    .plate-foot {{
      margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--hairline);
      display: flex; gap: 48px; font-family: 'JetBrains Mono', monospace;
      font-size: 10px; letter-spacing: 0.12em; color: var(--muted-light); text-transform: uppercase;
    }}
    .plate-foot span b {{
      display: block; margin-top: 4px; font-family: 'Pretendard', sans-serif;
      font-size: 12.5px; font-weight: 600; letter-spacing: 0; color: var(--ink); text-transform: none;
    }}

    .exhibit-mat {{
      flex: 1;
      margin-top: {'0px' if stage_only else '18px'};
      border: {'none' if stage_only else '1px solid #CFC6B8'};
      border-radius: {'0px' if stage_only else '4px'};
      padding: {'22px' if stage_only else '34px 38px'};
      display: grid;
      grid-template-columns: 600px 1fr;
      gap: 32px;
      align-items: stretch;
      min-height: 0;
    }}

    /* Left: A5 Studio Archive Folio Sheet */
    .folio-sheet {{
      position: relative;
      border-radius: 2px;
      padding: 20px;
      display: flex;
      flex-direction: column;
    }}
    .folio-inner {{
      flex: 1;
      padding: 28px 34px 26px;
      display: flex;
      flex-direction: column;
      position: relative;
    }}
    .folio-double-rule {{
      border-top: 2px solid var(--ink);
      border-bottom: 1px solid var(--ink);
      height: 6px;
    }}
    .folio-meta-bar {{
      display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace;
      font-size: 9.5px; letter-spacing: 0.16em; color: var(--muted);
      padding: 9px 0; border-bottom: 1px solid var(--hairline);
      text-transform: uppercase;
    }}
    .folio-header {{
      text-align: center;
      padding: 28px 0 22px;
      border-bottom: 1px solid var(--hairline);
    }}
    .folio-kicker {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 9.5px; letter-spacing: 0.24em; color: var(--amber);
      text-transform: uppercase; margin-bottom: 10px; font-weight: 600;
    }}
    .folio-title {{
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 46px; font-weight: 700; letter-spacing: 0.14em;
      color: var(--ink); line-height: 1.05; text-transform: uppercase;
    }}
    .folio-sub {{
      margin-top: 8px;
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-style: italic; font-size: 20px; color: var(--muted);
      letter-spacing: 0.04em;
    }}
    .folio-lead {{
      margin-top: 22px;
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 19px; line-height: 1.56; color: var(--ink-soft);
      padding-bottom: 18px; border-bottom: 1px solid var(--hairline);
    }}
    .folio-grid {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 16px 24px;
      margin-top: 18px; padding-bottom: 20px; border-bottom: 1px solid var(--hairline);
    }}
    .folio-cell label {{
      display: block; font-family: 'JetBrains Mono', monospace;
      font-size: 8.5px; letter-spacing: 0.18em; color: var(--muted-light);
      text-transform: uppercase; margin-bottom: 4px;
    }}
    .folio-cell p {{
      font-size: 12.5px; line-height: 1.48; color: var(--ink); font-weight: 500;
    }}
    .folio-bottom {{
      margin-top: auto; padding-top: 18px;
      display: flex; justify-content: space-between; align-items: flex-end;
    }}
    .deboss-impression {{
      position: relative; width: 158px; height: 158px;
      display: flex; align-items: center; justify-content: center;
    }}
    .deboss-impression img {{
      width: 146px; height: 146px; display: block;
      filter: grayscale(100%) contrast(45%) brightness(118%);
      opacity: 0.24;
    }}
    .deboss-ring {{
      position: absolute; inset: 0; border-radius: 50%;
      border: 1px solid rgba(154, 141, 124, 0.28);
      box-shadow:
        inset 1.5px 1.5px 2px rgba(124, 110, 92, 0.26),
        inset -1.5px -1.5px 2px rgba(255, 255, 255, 0.92);
    }}
    .deboss-cap {{
      position: absolute; bottom: -18px; left: 0; right: 0; text-align: center;
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.16em; color: var(--muted-light); text-transform: uppercase;
    }}
    .folio-botanical {{
      width: 185px; text-align: right; color: var(--ink);
    }}
    .folio-botanical svg {{
      width: 162px; height: auto; display: inline-block; color: var(--ink);
    }}
    .folio-botanical span {{
      display: block; margin-top: 6px;
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.16em; color: var(--muted-light);
    }}
    .folio-colophon {{
      margin-top: 26px; padding-top: 10px; border-top: 2px solid var(--ink);
      display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.14em; color: var(--muted); text-transform: uppercase;
    }}

    /* Right Column: 3-tier Coordinated Stationery System */
    .right-col {{
      display: grid;
      grid-template-rows: 368px 232px 1fr;
      gap: 22px;
      min-height: 0;
    }}
    .top-duo {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 22px;
      min-height: 0;
    }}
    .photo-card {{
      background: var(--cotton); padding: 12px 12px 12px; border-radius: 2px;
      display: flex; flex-direction: column; min-height: 0; overflow: hidden;
    }}
    .photo-window {{
      flex: 1; min-height: 0; overflow: hidden; border: 1px solid #D8D0C3; background: #DDD5C7;
    }}
    .photo-window img {{
      width: 100%; height: 100%; object-fit: cover; object-position: center 54%; display: block;
    }}
    .mini-cap {{
      margin-top: 9px; display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.14em; color: var(--muted); text-transform: uppercase;
      flex-shrink: 0;
    }}

    .seal-card {{
      border-radius: 2px; padding: 14px;
      display: flex; flex-direction: column; position: relative;
      min-height: 0; overflow: hidden;
    }}
    .seal-card-inner {{
      flex: 1; min-height: 0; display: flex; flex-direction: column; align-items: center;
      justify-content: center; padding: 14px; position: relative;
    }}
    .seal-card-inner img {{
      width: 212px; height: 212px; display: block; flex-shrink: 0;
    }}
    .tick {{
      position: absolute; width: 10px; height: 10px;
      border-color: rgba(158, 90, 3, 0.55); border-style: solid; border-width: 0;
    }}
    .tick.tl {{ top: 8px; left: 8px; border-top-width: 1.5px; border-left-width: 1.5px; }}
    .tick.tr {{ top: 8px; right: 8px; border-top-width: 1.5px; border-right-width: 1.5px; }}
    .tick.bl {{ bottom: 8px; left: 8px; border-bottom-width: 1.5px; border-left-width: 1.5px; }}
    .tick.br {{ bottom: 8px; right: 8px; border-bottom-width: 1.5px; border-right-width: 1.5px; }}
    .seal-card-lbl {{
      margin-top: 12px; font-family: 'JetBrains Mono', monospace;
      font-size: 8.5px; letter-spacing: 0.18em; color: var(--muted);
      text-transform: uppercase; flex-shrink: 0;
    }}

    /* Middle row: 90x50mm Studio Identity Cards (Front & Reverse) */
    .cards-duo {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 22px;
      min-height: 0;
    }}
    .studio-card {{
      border-radius: 3px; padding: 13px; display: flex; flex-direction: column;
      min-height: 0; overflow: hidden;
    }}
    .studio-card-front-inner {{
      flex: 1; padding: 18px 20px 14px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .card-top-row {{
      display: flex; justify-content: space-between; align-items: center;
    }}
    .card-micro-seal {{ width: 46px; height: 46px; display: block; }}
    .card-tag {{
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.18em; color: var(--amber); text-transform: uppercase; font-weight: 600;
    }}
    .card-brand-block {{ margin-top: 6px; }}
    .card-brand-name {{
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 26px; font-weight: 700; letter-spacing: 0.14em; color: var(--ink);
      line-height: 1.1;
    }}
    .card-brand-role {{
      margin-top: 4px; font-family: 'JetBrains Mono', monospace;
      font-size: 8.5px; letter-spacing: 0.16em; color: var(--muted);
      text-transform: uppercase;
    }}
    .card-bottom-line {{
      padding-top: 9px; border-top: 1px solid var(--hairline);
      display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.14em; color: var(--muted-light); text-transform: uppercase;
    }}

    .studio-card-back {{
      background-color: var(--forest);
      border: 1px solid #13221A;
      color: var(--cotton);
      box-shadow:
        0 1px 0 rgba(0, 0, 0, 0.25),
        0 12px 24px -14px rgba(14, 24, 18, 0.45);
    }}
    .studio-card-back-inner {{
      flex: 1; border: 1px solid rgba(212, 180, 124, 0.34);
      padding: 16px 20px; display: flex; flex-direction: column;
      align-items: center; justify-content: center; position: relative;
    }}
    .card-back-motif {{
      width: 92px; color: var(--cotton); opacity: 0.94;
    }}
    .card-back-motif svg {{ width: 100%; height: auto; display: block; }}
    .card-back-rule {{
      width: 34px; height: 2px; background: var(--brass); margin: 12px 0 9px;
    }}
    .card-back-txt {{
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.22em; color: var(--brass); text-transform: uppercase;
    }}

    /* Bottom Row: Horizontal Lockup Envelope / Folio Band */
    .lockup-band {{
      flex: 1; border-radius: 3px; padding: 14px;
      display: flex; flex-direction: column; min-height: 0;
    }}
    .lockup-band-inner {{
      flex: 1; padding: 18px 26px; display: flex; flex-direction: column;
      justify-content: space-between; align-items: center;
    }}
    .lockup-band-top {{
      width: 100%; display: flex; justify-content: space-between; align-items: center;
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.16em; color: var(--muted-light); text-transform: uppercase;
    }}
    .lockup-wrap {{
      flex: 1; display: flex; align-items: center; justify-content: center; width: 100%;
      padding: 8px 0;
    }}
    .lockup-wrap img {{
      max-height: 118px; width: auto; max-width: 92%; display: block;
    }}
    .lockup-band-foot {{
      width: 100%; padding-top: 10px; border-top: 1px solid var(--hairline);
      display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.14em; color: var(--muted); text-transform: uppercase;
    }}
    """

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>{pretendard_font_css()}{BASE_TYPO_CSS}{extra_css}</style></head>
<body>
  {header_html}
  <div class="exhibit-mat linen-mat">
    <!-- Left: A5 Studio Specification Folio -->
    <div class="folio-sheet cotton-grain paper-sheet">
      <div class="folio-inner deboss-frame">
        <div class="folio-double-rule"></div>
        <div class="folio-meta-bar">
          <span>MINDULLE STUDIO</span>
          <span>FOLIO 01 · PRESS SPECIMEN</span>
          <span>EST. 2026</span>
        </div>

        <div class="folio-header">
          <div class="folio-kicker">DESIGN &amp; EDITORIAL ARCHIVE</div>
          <div class="folio-title">Mindulle Studio</div>
          <div class="folio-sub">Soul &amp; Harness · Print &amp; Vector System</div>
        </div>

        <p class="folio-lead">
          Rooted in broadsheet letterpress modernism and restrained single-ink botanical etching.
          Every printed touchpoint upholds a 2px structural stem, unbleached cotton tactility,
          and disciplined neutral typography.
        </p>

        <div class="folio-grid">
          <div class="folio-cell">
            <label>01 · ARCHITECTURE</label>
            <p>85:15 Broadsheet Modernism &amp; Botanical Woodcut Etching</p>
          </div>
          <div class="folio-cell">
            <label>02 · PAPER WEIGHT</label>
            <p>350 gsm Wild Cotton Cards · 160 gsm Archive Folio Sheet</p>
          </div>
          <div class="folio-cell">
            <label>03 · INK SEPARATION</label>
            <p>Pure K100 Text &amp; Hairlines · Spot Amber 7563 U Accent</p>
          </div>
          <div class="folio-cell">
            <label>04 · IMPRESSION</label>
            <p>Blind-Debossed Perimeter Frame &amp; Circular Studio Seal</p>
          </div>
        </div>

        <div class="folio-bottom">
          <div class="deboss-impression">
            <div class="deboss-ring"></div>
            <img src="{master_seal_uri}" alt="Blind Debossed Master Seal"/>
            <span class="deboss-cap">BLIND-DEBOSSED SEAL</span>
          </div>
          <div class="folio-botanical">
            {pappus_svg}
            <span>FIG. 03 · WOODCUT PAPPUS</span>
          </div>
        </div>

        <div class="folio-colophon">
          <span>MINDULLE STUDIO · DESIGN &amp; EDITORIAL ARCHIVE</span>
          <span>K100 · EDITION 01</span>
        </div>
      </div>
    </div>

    <!-- Right Column -->
    <div class="right-col">
      <!-- Top Row: Desk Atmosphere + Square Letterpress Seal Card -->
      <div class="top-duo">
        <div class="photo-card paper-sheet">
          <div class="photo-window">
            <img src="{desk_photo_uri}" alt="Editorial Studio Desk Still Life"/>
          </div>
          <div class="mini-cap">
            <span>STUDIO MATERIALITY</span>
            <span>COTTON · INK · DAYLIGHT</span>
          </div>
        </div>

        <div class="seal-card cotton-grain paper-sheet">
          <div class="seal-card-inner deboss-frame">
            <span class="tick tl"></span><span class="tick tr"></span>
            <span class="tick bl"></span><span class="tick br"></span>
            <img src="{woodcut_seal_uri}" alt="Classic Woodcut Seal Card"/>
            <span class="seal-card-lbl">100×100MM · LETTERPRESS SEAL CARD</span>
          </div>
        </div>
      </div>

      <!-- Middle Row: 90x50mm Studio Identity Cards (Front & Reverse) -->
      <div class="cards-duo">
        <div class="studio-card cotton-grain paper-sheet">
          <div class="studio-card-front-inner deboss-frame">
            <div class="card-top-row">
              <img class="card-micro-seal" src="{master_seal_uri}" alt="Master Seal"/>
              <span class="card-tag">90×50MM · FRONT</span>
            </div>
            <div class="card-brand-block">
              <div class="card-brand-name">MINDULLE STUDIO</div>
              <div class="card-brand-role">DESIGN &amp; EDITORIAL ARCHIVE</div>
            </div>
            <div class="card-bottom-line">
              <span>SOUL &amp; HARNESS</span>
              <span>350 GSM COTTON · EST. 2026</span>
            </div>
          </div>
        </div>

        <div class="studio-card studio-card-back bookcloth">
          <div class="studio-card-back-inner">
            <div class="card-back-motif">{sprout_svg}</div>
            <div class="card-back-rule"></div>
            <div class="card-back-txt">MINDULLE STUDIO · ARCHIVE</div>
          </div>
        </div>
      </div>

      <!-- Bottom Row: Archival Folio Band / Lockup Presentation -->
      <div class="lockup-band cotton-grain paper-sheet">
        <div class="lockup-band-inner deboss-frame">
          <div class="lockup-band-top">
            <span>PRIMARY HORIZONTAL LOCKUP · ARCHIVAL FOLIO BAND</span>
            <span>1X CLEARSPACE · 2PX STEM</span>
          </div>
          <div class="lockup-wrap">
            <img src="{lockup_uri}" alt="Mindulle Studio Horizontal Lockup"/>
          </div>
          <div class="lockup-band-foot">
            <span>MINDULLE STUDIO · DESIGN &amp; EDITORIAL ARCHIVE</span>
            <span>NO. 01 · PRESS PROOF</span>
          </div>
        </div>
      </div>
    </div>
  </div>
  {footer_html}
</body>
</html>"""


def build_touchpoint_b_html(stage_only: bool = False) -> str:
    """Build Touchpoint B: Botanical Archive Slipcase & Label Packaging."""
    clock_svg = read_svg_inline(WOODCUT_DIR / "motif-clock.svg", "woodcut-svg")
    sprout_svg = read_svg_inline(WOODCUT_DIR / "motif-sprout.svg", "woodcut-svg")
    pappus_svg = read_svg_inline(WOODCUT_DIR / "motif-pappus.svg", "woodcut-svg")
    full_etching_svg = read_svg_inline(WOODCUT_DIR / "garden-botanical-etching.svg", "woodcut-svg")
    woodcut_seal_uri = (SEALS_DIR / "pilot-option2-classic-woodcut.svg").as_uri()

    w, h = (1460, 1000) if stage_only else (1600, 1200)
    pad = "24px" if stage_only else "42px 56px 36px"

    header_html = "" if stage_only else """
      <div class="plate-rule"></div>
      <div class="plate-top">
        <span>PLATE <b>02</b> · TOUCHPOINT B</span>
        <span>BOTANICAL ARCHIVE SLIPCASE &amp; LABEL PACKAGING</span>
        <span>MINDULLE STUDIO</span>
      </div>
      <div class="plate-rule"></div>
    """
    footer_html = "" if stage_only else """
      <div class="plate-foot">
        <span>STRUCTURE<b>Forest Bookcloth Slipcase · 180 gsm Cotton Belly-Band</b></span>
        <span>ILLUSTRATION<b>Single-Ink Woodcut Botanical Etching (Sprout · Clock · Pappus)</b></span>
        <span>PALETTE<b>Forest #1F362B · Cotton #F7F3EA · Amber #9E5A03</b></span>
        <span>PREPRESS<b>3mm Bleed · K100 Separation · 2026</b></span>
      </div>
    """

    extra_css = f"""
    body {{
      width: {w}px; height: {h}px;
      background: {'#E9E3D8' if stage_only else '#FBF9F5'};
      padding: {pad};
      display: flex; flex-direction: column;
    }}
    .plate-rule {{ height: 2px; background: #161616; flex-shrink: 0; }}
    .plate-top {{
      display: flex; justify-content: space-between; align-items: baseline;
      margin: 10px 0; font-family: 'JetBrains Mono', monospace;
      font-size: 11px; letter-spacing: 0.16em; color: var(--muted); text-transform: uppercase;
    }}
    .plate-top b {{ color: var(--amber); font-weight: 700; }}
    .plate-foot {{
      margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--hairline);
      display: flex; gap: 44px; font-family: 'JetBrains Mono', monospace;
      font-size: 10px; letter-spacing: 0.12em; color: var(--muted-light); text-transform: uppercase;
    }}
    .plate-foot span b {{
      display: block; margin-top: 4px; font-family: 'Pretendard', sans-serif;
      font-size: 12.5px; font-weight: 600; letter-spacing: 0; color: var(--ink); text-transform: none;
    }}

    .exhibit-mat {{
      flex: 1;
      margin-top: {'0px' if stage_only else '18px'};
      border: {'none' if stage_only else '1px solid #CFC6B8'};
      border-radius: {'0px' if stage_only else '4px'};
      padding: {'22px' if stage_only else '34px 38px'};
      display: grid;
      grid-template-columns: 790px 1fr;
      gap: 32px;
      align-items: stretch;
      min-height: 0;
    }}

    /* Left Hero: Architectural Bookcloth Slipcase + Cotton Belly-Band */
    .slipcase-stage {{
      display: flex; flex-direction: column; justify-content: center;
      position: relative;
    }}
    .slipcase-assembly {{
      flex: 1;
      display: grid;
      grid-template-columns: 1fr 118px;
      border-radius: 3px;
      overflow: hidden;
      border: 1px solid #132119;
      box-shadow:
        0 2px 0 rgba(16, 26, 20, 0.35),
        0 18px 34px -16px rgba(18, 28, 22, 0.45);
    }}
    .slipcase-front {{
      display: flex; flex-direction: column; justify-content: space-between;
      position: relative;
      border-right: 1px solid rgba(0, 0, 0, 0.35);
    }}
    .slipcase-top-cloth {{
      padding: 28px 36px 24px;
      display: flex; justify-content: space-between; align-items: center;
    }}
    .cloth-stamp {{
      font-family: 'JetBrains Mono', monospace; font-size: 10px;
      letter-spacing: 0.24em; color: var(--brass); text-transform: uppercase;
    }}
    .cloth-rule {{
      flex: 1; height: 1px; background: rgba(212, 180, 124, 0.32); margin: 0 18px;
    }}

    /* Unbleached Cotton Belly-Band Wrap */
    .belly-band {{
      margin: 0;
      background-color: #F7F3EA;
      background-image:
        radial-gradient(rgba(110, 96, 78, 0.05) 0.7px, transparent 0.7px),
        linear-gradient(180deg, rgba(255,255,255,0.4) 0%, rgba(235,226,210,0.22) 100%);
      background-size: 14px 14px, 100% 100%;
      border-top: 2px solid #101E17;
      border-bottom: 2px solid #101E17;
      box-shadow:
        0 -4px 10px rgba(0, 0, 0, 0.16),
        0 6px 14px rgba(0, 0, 0, 0.18);
      padding: 0;
      flex: 1;
      display: flex;
      flex-direction: column;
    }}
    .band-accent-bar {{
      height: 5px;
      background: linear-gradient(90deg, var(--forest) 0%, var(--forest) 72%, var(--amber) 72%, var(--amber) 100%);
    }}
    .band-body {{
      flex: 1;
      padding: 28px 32px 24px;
      display: grid;
      grid-template-columns: 248px 1fr;
      gap: 26px;
      align-items: stretch;
    }}
    .band-etching-box {{
      border: 1px solid #D6CEC0;
      background: #FAF7F1;
      padding: 18px 14px 14px;
      display: flex; flex-direction: column; align-items: center; justify-content: space-between;
      position: relative;
    }}
    .band-etching-art {{
      flex: 1; width: 100%; display: flex; align-items: center; justify-content: center;
      padding: 10px 0;
    }}
    .band-etching-art svg {{
      width: 214px; height: auto; max-height: 460px; color: var(--ink); display: block;
    }}
    .band-etching-cap {{
      width: 100%; padding-top: 10px; border-top: 1px solid #E2DACD;
      display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.14em; color: var(--muted-light); text-transform: uppercase;
    }}
    .band-typo {{
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .band-colophon-box {{
      margin-top: 22px; padding: 14px 16px;
      border: 1px solid #DCD4C6; background: #FAF7F1;
      display: flex; flex-direction: column; gap: 6px;
    }}
    .band-colophon-box span {{
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.16em; color: var(--amber); text-transform: uppercase; font-weight: 700;
    }}
    .band-colophon-box p {{
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 16.5px; line-height: 1.48; color: var(--ink-soft); font-style: italic;
    }}
    .band-kicker {{
      font-family: 'JetBrains Mono', monospace; font-size: 9.5px;
      letter-spacing: 0.2em; color: var(--amber); font-weight: 700; text-transform: uppercase;
    }}
    .band-title {{
      margin-top: 10px;
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 46px; font-weight: 700; line-height: 0.98; letter-spacing: -0.01em;
      color: var(--ink);
    }}
    .band-subtitle {{
      margin-top: 8px;
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-style: italic; font-size: 21px; color: var(--forest);
    }}
    .band-divider {{
      margin: 18px 0 16px;
      height: 2px; background: var(--ink);
      position: relative;
    }}
    .band-divider::after {{
      content: ""; position: absolute; right: 0; top: 0;
      width: 68px; height: 2px; background: var(--amber);
    }}
    .spec-grid {{
      display: grid; grid-template-columns: 1fr 1fr;
      border-top: 1px solid #D5CDC0; border-left: 1px solid #D5CDC0;
    }}
    .spec-cell {{
      padding: 11px 12px;
      border-right: 1px solid #D5CDC0; border-bottom: 1px solid #D5CDC0;
      background: rgba(255, 255, 255, 0.45);
    }}
    .spec-cell label {{
      display: block; font-family: 'JetBrains Mono', monospace;
      font-size: 8px; letter-spacing: 0.16em; color: var(--muted-light);
      text-transform: uppercase; margin-bottom: 4px;
    }}
    .spec-cell b {{
      font-family: 'JetBrains Mono', monospace; font-size: 11px;
      font-weight: 600; color: var(--ink); letter-spacing: 0.04em;
    }}
    .band-note {{
      margin-top: 14px; font-size: 12px; line-height: 1.55; color: var(--muted);
    }}
    .band-foot {{
      margin-top: 14px; padding-top: 10px; border-top: 1px solid #D5CDC0;
      display: flex; justify-content: space-between; align-items: center;
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.14em; color: var(--muted); text-transform: uppercase;
    }}
    .band-foot-icon svg {{ width: 32px; height: auto; color: var(--forest); display: block; }}

    .slipcase-bottom-cloth {{
      padding: 24px 36px 28px;
      display: flex; justify-content: space-between; align-items: center;
    }}
    .slipcase-bottom-cloth span {{
      font-family: 'JetBrains Mono', monospace; font-size: 9px;
      letter-spacing: 0.2em; color: rgba(247, 243, 234, 0.72); text-transform: uppercase;
    }}

    /* Spine Gusset */
    .slipcase-spine {{
      background-color: var(--forest-dark);
      background-image:
        linear-gradient(90deg, rgba(0,0,0,0.28) 0%, rgba(255,255,255,0.04) 18%, rgba(0,0,0,0.12) 100%),
        repeating-linear-gradient(0deg, rgba(255,255,255,0.02) 0px, rgba(255,255,255,0.02) 1px, transparent 1px, transparent 4px);
      display: flex; flex-direction: column; justify-content: space-between;
      align-items: center;
    }}
    .spine-top {{
      padding: 28px 0 24px;
      font-family: 'JetBrains Mono', monospace; font-size: 9px;
      letter-spacing: 0.22em; color: var(--brass);
    }}
    .spine-band {{
      width: 100%; flex: 1;
      background: linear-gradient(90deg, #E5DDD0 0%, #EFE9DD 26%, #E8E0D2 100%);
      border-top: 2px solid #0E1A14; border-bottom: 2px solid #0E1A14;
      display: flex; flex-direction: column; align-items: center; justify-content: space-between;
      padding: 24px 10px;
    }}
    .spine-vertical {{
      writing-mode: vertical-rl;
      transform: rotate(180deg);
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 20px; font-weight: 700; letter-spacing: 0.22em;
      color: var(--ink); text-transform: uppercase;
    }}
    .spine-idx {{
      font-family: 'JetBrains Mono', monospace; font-size: 11px;
      font-weight: 700; color: var(--amber); letter-spacing: 0.14em;
    }}
    .spine-pappus svg {{ width: 42px; height: auto; color: var(--forest); display: block; }}
    .spine-bottom {{
      padding: 24px 0 28px;
      font-family: 'JetBrains Mono', monospace; font-size: 8.5px;
      letter-spacing: 0.18em; color: rgba(212, 180, 124, 0.72);
    }}

    /* Right Column: Archival Hang Tag + Full Etching Card + Prepress Spec */
    .right-pack {{
      display: flex; flex-direction: column; gap: 22px; min-height: 0;
    }}
    .tag-row {{
      display: grid; grid-template-columns: 232px 1fr; gap: 20px;
      flex: 1; min-height: 0;
    }}

    /* Die-cut Hang Tag */
    .hang-tag {{
      border-radius: 4px;
      padding: 16px 18px 18px;
      display: flex; flex-direction: column; align-items: center;
      position: relative;
    }}
    .tag-string {{
      position: absolute; top: -18px; left: 50%; transform: translateX(-50%);
      width: 2px; height: 34px; background: #9C8A70;
    }}
    .tag-eyelet {{
      width: 20px; height: 20px; border-radius: 50%;
      background: var(--mat);
      border: 3px solid var(--amber);
      box-shadow: inset 0 1px 2px rgba(0,0,0,0.35);
      margin-bottom: 14px; flex-shrink: 0;
    }}
    .tag-inner {{
      flex: 1; width: 100%; padding: 14px 14px 12px;
      display: flex; flex-direction: column; align-items: center; justify-content: space-between;
      text-align: center;
    }}
    .tag-kicker {{
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.18em; color: var(--muted); text-transform: uppercase;
    }}
    .tag-sprout svg {{ width: 118px; height: auto; color: var(--ink); display: block; }}
    .tag-rule {{ width: 32px; height: 2px; background: var(--amber); }}
    .tag-title {{
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 23px; font-weight: 700; color: var(--ink); line-height: 1.1;
    }}
    .tag-sub {{
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.14em; color: var(--muted-light); text-transform: uppercase;
    }}
    .tag-seal {{ width: 58px; height: 58px; display: block; }}

    /* Full 3-stage Woodcut Sleeve Card */
    .etching-card {{
      border-radius: 3px; overflow: hidden;
      display: flex; flex-direction: column;
      border: 1px solid #CFC6B8;
      box-shadow: 0 1px 0 rgba(22,22,22,0.08), 0 12px 24px -14px rgba(24,18,12,0.24);
    }}
    .etching-top {{
      flex: 1; padding: 24px 22px 18px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .etching-top-lbl {{
      display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.16em; color: var(--brass); text-transform: uppercase;
    }}
    .etching-art {{
      flex: 1; display: flex; align-items: center; justify-content: center;
      padding: 12px 0;
    }}
    .etching-art svg {{
      width: 100%; max-height: 230px; height: auto; color: #F7F3EA; display: block;
    }}
    .etching-foot {{
      background: var(--cotton); padding: 14px 18px;
      border-top: 2px solid var(--amber);
    }}
    .etching-foot h4 {{
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 20px; font-weight: 700; color: var(--ink);
    }}
    .etching-foot p {{
      margin-top: 3px; font-family: 'JetBrains Mono', monospace;
      font-size: 8.5px; letter-spacing: 0.12em; color: var(--muted); text-transform: uppercase;
    }}

    /* Bottom Panel: Prepress Spec & Material Swatches */
    .prepress-card {{
      height: 286px; background: #FFFFFF; border-radius: 3px;
      padding: 18px 22px 16px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .prepress-head {{
      display: flex; justify-content: space-between; align-items: baseline;
      padding-bottom: 10px; border-bottom: 1px solid var(--hairline);
    }}
    .prepress-head span {{
      font-family: 'JetBrains Mono', monospace; font-size: 9px;
      letter-spacing: 0.16em; color: var(--muted); text-transform: uppercase;
    }}
    .prepress-head b {{
      font-family: 'JetBrains Mono', monospace; font-size: 9px;
      letter-spacing: 0.14em; color: var(--amber); text-transform: uppercase;
    }}
    .dieline {{
      margin: 10px 0;
      border: 1px dashed #D9468F;
      background: #FCFBF9;
      padding: 10px 12px;
      position: relative;
    }}
    .dieline-inner {{
      border: 1px solid #161616;
      display: grid; grid-template-columns: 1.55fr 0.45fr 1.55fr;
      height: 82px;
    }}
    .dl-panel {{
      padding: 8px 10px; display: flex; flex-direction: column; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8px;
      letter-spacing: 0.12em; color: var(--muted);
    }}
    .dl-spine {{
      border-left: 1px dashed #0284C7; border-right: 1px dashed #0284C7;
      background: #F4F0E8; align-items: center; justify-content: center;
      color: var(--forest); font-weight: 600;
    }}
    .dl-tag {{
      font-family: 'JetBrains Mono', monospace; font-size: 7.5px;
      letter-spacing: 0.12em; color: #BE185D;
    }}
    .swatches {{
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;
    }}
    .sw-chip {{
      border: 1px solid #DED7CC; padding: 7px 8px; border-radius: 2px;
      display: flex; align-items: center; gap: 8px; background: #FAF8F5;
    }}
    .sw-dot {{
      width: 24px; height: 24px; border-radius: 2px; border: 1px solid rgba(0,0,0,0.14); flex-shrink: 0;
    }}
    .sw-meta {{
      font-family: 'JetBrains Mono', monospace; font-size: 7.8px; line-height: 1.35; color: var(--muted);
    }}
    .sw-meta b {{ display: block; color: var(--ink); font-size: 8.5px; }}
    """

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>{pretendard_font_css()}{BASE_TYPO_CSS}{extra_css}</style></head>
<body>
  {header_html}
  <div class="exhibit-mat linen-mat">
    <!-- Left Hero: Bookcloth Archival Slipcase with Cotton Belly-Band -->
    <div class="slipcase-stage">
      <div class="slipcase-assembly">
        <div class="slipcase-front bookcloth">
          <div class="slipcase-top-cloth">
            <span class="cloth-stamp">MINDULLE STUDIO</span>
            <div class="cloth-rule"></div>
            <span class="cloth-stamp">ARCHIVE EDITION 01</span>
          </div>

          <div class="belly-band">
            <div class="band-accent-bar"></div>
            <div class="band-body">
              <div class="band-etching-box">
                <div class="band-etching-art">{clock_svg}</div>
                <div class="band-etching-cap">
                  <span>FIG. 02 · CLOCK</span>
                  <span>K100 ETCHING</span>
                </div>
              </div>

              <div class="band-typo">
                <div>
                  <div class="band-kicker">ARCHIVAL PACKAGING · NO. 01</div>
                  <div class="band-title">Winter&rsquo;s End</div>
                  <div class="band-subtitle">Botanical Reserve &amp; Print Folio</div>
                  <div class="band-divider"></div>

                  <div class="spec-grid">
                    <div class="spec-cell">
                      <label>PAPER WRAP</label>
                      <b>180 GSM COTTON</b>
                    </div>
                    <div class="spec-cell">
                      <label>SLIPCASE</label>
                      <b>FOREST CLOTH</b>
                    </div>
                    <div class="spec-cell">
                      <label>INK CHANNEL</label>
                      <b>K100 · PMS 7563U</b>
                    </div>
                    <div class="spec-cell">
                      <label>FORMAT</label>
                      <b>165 × 235 × 32MM</b>
                    </div>
                  </div>

                  <p class="band-note">
                    Single-ink botanical woodcut printed directly on unbleached cotton wrap over a
                    forest bookcloth slipcase, anchored by a 2px structural rule and spot amber accent.
                  </p>

                  <div class="band-colophon-box">
                    <span>PRESS SPECIFICATION · EDITION NOTE</span>
                    <p>
                      Set in Cormorant Garamond and JetBrains Mono. Cut with 3mm bleed and 4mm safe
                      margins for crisp press registration on textured natural cotton stock.
                    </p>
                  </div>
                </div>

                <div class="band-foot">
                  <span>MINDULLE STUDIO · DESIGN &amp; EDITORIAL ARCHIVE</span>
                  <span class="band-foot-icon">{pappus_svg}</span>
                </div>
              </div>
            </div>
          </div>

          <div class="slipcase-bottom-cloth">
            <span>SOUL &amp; HARNESS · HAND-FINISHED EDITION</span>
            <span>EST. 2026</span>
          </div>
        </div>

        <div class="slipcase-spine">
          <div class="spine-top">ED. 01</div>
          <div class="spine-band">
            <span class="spine-idx">01</span>
            <span class="spine-vertical">Mindulle Archive</span>
            <span class="spine-pappus">{pappus_svg}</span>
          </div>
          <div class="spine-bottom">2026</div>
        </div>
      </div>
    </div>

    <!-- Right Column: Hang Tag + Etching Sleeve + Prepress Spec -->
    <div class="right-pack">
      <div class="tag-row">
        <div class="hang-tag cotton-grain paper-sheet">
          <div class="tag-string"></div>
          <div class="tag-eyelet"></div>
          <div class="tag-inner deboss-frame">
            <span class="tag-kicker">ARCHIVAL TAG · 01</span>
            <div class="tag-sprout">{sprout_svg}</div>
            <div class="tag-rule"></div>
            <div>
              <div class="tag-title">Mindulle<br/>Studio</div>
              <div class="tag-sub" style="margin-top:6px;">350 GSM COTTON</div>
            </div>
            <img class="tag-seal" src="{woodcut_seal_uri}" alt="Woodcut Seal"/>
          </div>
        </div>

        <div class="etching-card">
          <div class="etching-top bookcloth">
            <div class="etching-top-lbl">
              <span>INNER SLEEVE PLATE</span>
              <span>3-STAGE WOODCUT</span>
            </div>
            <div class="etching-art">{full_etching_svg}</div>
          </div>
          <div class="etching-foot">
            <h4>Botanical Life-Cycle Sleeve</h4>
            <p>SPROUT · CLOCK · PAPPUS · CREAM ON FOREST</p>
          </div>
        </div>
      </div>

      <div class="prepress-card paper-sheet">
        <div class="prepress-head">
          <span>PREPRESS DIE-LINE · WRAPAROUND BELLY-BAND</span>
          <b>3MM BLEED · CROP &amp; FOLD MARKS</b>
        </div>
        <div class="dieline">
          <div class="dieline-inner">
            <div class="dl-panel">
              <span>FRONT WRAP · 165MM</span>
              <span class="dl-tag">BLEED +3MM · SAFE 4MM</span>
            </div>
            <div class="dl-panel dl-spine">
              <span>SPINE<br/>32MM</span>
            </div>
            <div class="dl-panel">
              <span>BACK WRAP · 165MM</span>
              <span>COLOPHON · SEAL ZONE</span>
            </div>
          </div>
        </div>
        <div class="swatches">
          <div class="sw-chip">
            <i class="sw-dot" style="background:#1F362B;"></i>
            <div class="sw-meta"><b>FOREST</b>#1F362B</div>
          </div>
          <div class="sw-chip">
            <i class="sw-dot" style="background:#F7F3EA;"></i>
            <div class="sw-meta"><b>COTTON</b>#F7F3EA</div>
          </div>
          <div class="sw-chip">
            <i class="sw-dot" style="background:#161616;"></i>
            <div class="sw-meta"><b>K100 INK</b>#161616</div>
          </div>
          <div class="sw-chip">
            <i class="sw-dot" style="background:#9E5A03;"></i>
            <div class="sw-meta"><b>AMBER</b>#9E5A03</div>
          </div>
        </div>
      </div>
    </div>
  </div>
  {footer_html}
</body>
</html>"""


def build_sheet_06_html(touchpoint_a_stage: Path, touchpoint_b_stage: Path) -> str:
    """Build Touchpoint C: Refreshed 99designs Showcase Sheet 06 (1200x1500)."""
    master_seal_uri = (SEALS_DIR / "master-seal-light.svg").as_uri()
    woodcut_seal_uri = (SEALS_DIR / "pilot-option2-classic-woodcut.svg").as_uri()
    lockup_uri = (SEALS_DIR / "lockup-horizontal-light.svg").as_uri()

    sprout_svg = read_svg_inline(WOODCUT_DIR / "motif-sprout.svg", "motif-svg")
    clock_svg = read_svg_inline(WOODCUT_DIR / "motif-clock.svg", "motif-svg")
    pappus_svg = read_svg_inline(WOODCUT_DIR / "motif-pappus.svg", "motif-svg")

    extra_css = """
    body {
      width: 1200px; height: 1500px; overflow: hidden;
      background: #FBF9F5; color: #161616;
      padding: 52px 68px 44px;
      display: flex; flex-direction: column;
    }
    .rule { height: 2px; background: #161616; flex-shrink: 0; }
    .topbar {
      display: flex; justify-content: space-between; align-items: baseline;
      margin: 11px 0; font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px; letter-spacing: 0.16em; color: #57534E; text-transform: uppercase;
    }
    .topbar b { color: #9E5A03; font-weight: 700; }
    .head { margin-top: 26px; }
    h1 {
      font-family: 'Cormorant Garamond', Georgia, serif;
      font-size: 52px; font-weight: 700; line-height: 1.04; letter-spacing: -0.02em; color: #161616;
    }
    .subtitle {
      margin-top: 8px; font-size: 18px; font-weight: 500; color: #57534E; letter-spacing: -0.01em;
    }
    .desc {
      margin-top: 12px; font-size: 15px; line-height: 1.62; color: #383431; max-width: 980px;
    }
    .stage {
      margin-top: 22px; flex: 1; display: flex; flex-direction: column; gap: 15px; min-height: 0;
    }
    .plate {
      border: 1px solid #D6D3CD; background: #FFFFFF; border-radius: 4px;
      padding: 13px 16px 14px; display: flex; flex-direction: column; min-height: 0;
    }
    .plate.paper { background: #FAF8F5; }
    .plate-lbl {
      font-family: 'JetBrains Mono', monospace; font-size: 9.5px; letter-spacing: 0.14em;
      color: #6B665E; margin-bottom: 10px; flex-shrink: 0; text-transform: uppercase;
      display: flex; justify-content: space-between;
    }
    .plate-media {
      flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center;
    }
    .plate-media img {
      max-width: 100%; max-height: 100%; width: auto; height: auto; display: block;
    }

    /* Tier 1: Seals + Horizontal Lockup */
    .tier-identity {
      display: grid; grid-template-columns: 224px 224px 1fr; gap: 14px;
      height: 248px;
    }
    .tier-identity .plate-media img.seal-img { width: 184px; height: 184px; }
    .tier-identity .plate-media img.lockup-img { width: 95%; max-height: 144px; object-fit: contain; }

    /* Tier 2: Woodcut Botanical Motifs */
    .tier-motifs {
      height: 318px;
    }
    .motifs-grid {
      flex: 1; min-height: 0; display: grid; grid-template-columns: 1fr 1.15fr 1fr;
      align-items: stretch;
    }
    .motif-cell {
      display: flex; flex-direction: column; align-items: center; justify-content: space-between;
      padding: 6px 18px 2px;
    }
    .motif-cell + .motif-cell { border-left: 1px solid #E5DFD5; }
    .motif-art {
      flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center;
      width: 100%; color: #161616;
    }
    .motif-art svg { max-height: 214px; max-width: 100%; width: auto; height: auto; display: block; }
    .motif-cap {
      margin-top: 8px; font-family: 'JetBrains Mono', monospace;
      font-size: 9px; letter-spacing: 0.16em; color: #716B62; text-transform: uppercase;
    }

    /* Tier 3: Tactile Print Touchpoints A & B */
    .tier-touchpoints {
      height: 416px;
      display: grid; grid-template-columns: 1fr 1fr; gap: 15px;
    }
    .tp-plate {
      border: 1px solid #D6D3CD; background: #FFFFFF; border-radius: 4px;
      padding: 13px 14px 12px; display: flex; flex-direction: column; min-height: 0;
    }
    .tp-shot {
      flex: 1; min-height: 0; border: 1px solid #DDD6C9; border-radius: 2px;
      overflow: hidden; background: #E9E3D8;
      display: flex; align-items: center; justify-content: center;
    }
    .tp-shot img {
      width: 100%; height: 100%; object-fit: contain; display: block;
    }
    .tp-foot {
      margin-top: 9px; display: flex; justify-content: space-between;
      font-family: 'JetBrains Mono', monospace; font-size: 8.8px;
      letter-spacing: 0.12em; color: #716B62; text-transform: uppercase;
    }

    .meta {
      margin-top: 18px; padding-top: 18px; border-top: 1px solid #D6D3CD;
      display: flex; gap: 48px; font-family: 'JetBrains Mono', monospace;
      font-size: 10.5px; letter-spacing: 0.12em; color: #71717A; text-transform: uppercase;
      flex-shrink: 0;
    }
    .meta span b {
      display: block; margin-top: 5px; font-family: 'Pretendard', sans-serif;
      font-size: 13.5px; font-weight: 600; letter-spacing: 0; color: #161616; text-transform: none;
    }
    """

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>{pretendard_font_css()}{BASE_TYPO_CSS}{extra_css}</style></head>
<body>
  <div class="rule"></div>
  <div class="topbar">
    <span>WORK SAMPLE <b>06</b> / 06</span>
    <span>BRAND IDENTITY · PRINT TOUCHPOINTS</span>
    <span>MINDULLE STUDIO</span>
  </div>
  <div class="rule"></div>

  <div class="head">
    <h1>Mindulle Studio — Identity &amp; Touchpoints</h1>
    <div class="subtitle">Vector seals, woodcut botanical motifs &amp; tactile print applications</div>
    <p class="desc">
      A unified brand identity built on a 2px structural stem, single-ink woodcut dandelion etchings,
      and museum-grade physical applications — spanning blind-debossed 350 gsm cotton stationery
      and a forest bookcloth archival packaging system.
    </p>
  </div>

  <div class="stage">
    <!-- Tier 1: Canonical Vector Identity -->
    <div class="tier-identity">
      <div class="plate paper">
        <span class="plate-lbl"><span>01 · MASTER SEAL</span></span>
        <div class="plate-media"><img class="seal-img" src="{master_seal_uri}" alt="Master Seal"/></div>
      </div>
      <div class="plate paper">
        <span class="plate-lbl"><span>02 · WOODCUT SEAL</span></span>
        <div class="plate-media"><img class="seal-img" src="{woodcut_seal_uri}" alt="Classic Woodcut Seal"/></div>
      </div>
      <div class="plate paper">
        <span class="plate-lbl"><span>03 · HORIZONTAL WORDMARK LOCKUP</span><span>2PX STEM</span></span>
        <div class="plate-media"><img class="lockup-img" src="{lockup_uri}" alt="Horizontal Lockup"/></div>
      </div>
    </div>

    <!-- Tier 2: Upgraded Woodcut Botanical Motifs -->
    <div class="plate paper tier-motifs">
      <span class="plate-lbl">
        <span>04 · WOODCUT BOTANICAL ETCHING MOTIFS (SPROUT · CLOCK · PAPPUS)</span>
        <span>CURRENTCOLOR SVG · K100 SINGLE-INK</span>
      </span>
      <div class="motifs-grid">
        <div class="motif-cell">
          <div class="motif-art">{sprout_svg}</div>
          <div class="motif-cap">FIG. 01 · SPROUT</div>
        </div>
        <div class="motif-cell">
          <div class="motif-art">{clock_svg}</div>
          <div class="motif-cap">FIG. 02 · DANDELION CLOCK</div>
        </div>
        <div class="motif-cell">
          <div class="motif-art">{pappus_svg}</div>
          <div class="motif-cap">FIG. 03 · DRIFTING PAPPUS</div>
        </div>
      </div>
    </div>

    <!-- Tier 3: Tactile Stationery & Packaging Applications -->
    <div class="tier-touchpoints">
      <div class="tp-plate">
        <span class="plate-lbl">
          <span>05 · STUDIO STATIONERY &amp; SEAL SUITE</span>
          <span>350 GSM COTTON</span>
        </span>
        <div class="tp-shot">
          <img src="{touchpoint_a_stage.as_uri()}" alt="Touchpoint A Studio Stationery Suite"/>
        </div>
        <div class="tp-foot">
          <span>A5 FOLIO · BLIND-DEBOSSED SEAL · 90×50MM CARDS</span>
          <span>K100 LETTERPRESS</span>
        </div>
      </div>

      <div class="tp-plate">
        <span class="plate-lbl">
          <span>06 · BOTANICAL ARCHIVE PACKAGING</span>
          <span>FOREST · COTTON · AMBER</span>
        </span>
        <div class="tp-shot">
          <img src="{touchpoint_b_stage.as_uri()}" alt="Touchpoint B Botanical Archive Packaging"/>
        </div>
        <div class="tp-foot">
          <span>BOOKCLOTH SLIPCASE · COTTON WRAP · DIE-CUT TAG</span>
          <span>3MM BLEED</span>
        </div>
      </div>
    </div>
  </div>

  <div class="meta">
    <span>Role<b>Identity &amp; Print Craft</b></span>
    <span>Construction<b>2px Stem · Woodcut Vector SVG</b></span>
    <span>Touchpoints<b>Seals · Motifs · Stationery · Packaging</b></span>
    <span>Year<b>2026</b></span>
  </div>
</body>
</html>"""


def render_page(browser: Any, html: str, html_path: Path, png_path: Path, width: int, height: int) -> dict[str, Any]:
    html_path.write_text(html, encoding="utf-8")
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    page = ctx.new_page()
    page.goto(html_path.as_uri(), wait_until="load")
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(450)
    dom_metrics = page.evaluate(
        """() => {
            const de = document.documentElement;
            const body = document.body;
            return {
                viewport_width: window.innerWidth,
                viewport_height: window.innerHeight,
                scroll_width: Math.max(de.scrollWidth, body.scrollWidth),
                scroll_height: Math.max(de.scrollHeight, body.scrollHeight),
                clipped: (body.scrollWidth > window.innerWidth) || (body.scrollHeight > window.innerHeight)
            };
        }"""
    )
    page.screenshot(path=str(png_path), full_page=False)
    ctx.close()
    return dom_metrics


def verify_rendered_png(path: Path, width: int, height: int, dom_metrics: dict[str, Any] | None = None) -> dict[str, Any]:
    if m_adapter is None:
        im = Image.open(path)
        assert im.size == (width, height), f"Expected {(width, height)}, got {im.size}"
        return {"ok": True, "checks": [], "stats": {"width": im.width, "height": im.height, "stddev": 0.0}}

    res = m_adapter.verify_png(
        path,
        {
            "width": width,
            "height": height,
            "min_bytes": 20000,
            "min_stddev": 10.0,
            "min_colors": 32,
            "min_content": 0.08,
            "max_content": 0.995,
            "border_bg_ratio": 0.0,
            "corner_tolerance": 8,
        },
        dom_metrics=dom_metrics,
    )
    core_names = {"bytes", "dimensions", "stddev", "colors", "content_ratio", "no_dom_overflow"}
    failed = [c for c in res["checks"] if c["name"] in core_names and not c["ok"]]
    sz_kb = path.stat().st_size / 1024
    print(
        f"VERIFY {path.name:42s} ok={len(failed) == 0} "
        f"size={sz_kb:6.1f}KB dims={res['stats'].get('width')}x{res['stats'].get('height')} "
        f"std={res['stats'].get('stddev', 0.0):.1f}"
    )
    if failed:
        raise RuntimeError(f"verify_png failed for {path.name}: {failed}")
    return res


def build_contact_sheets(proof_dir: Path) -> None:
    """Build contact sheets in /tmp/brand-stage2-verify/ for visual QA."""
    font_bold_path = PRETENDARD_DIR / "Pretendard-Bold.ttf"
    font_med_path = PRETENDARD_DIR / "Pretendard-Medium.ttf"
    if font_bold_path.exists():
        f_b = ImageFont.truetype(str(font_bold_path), 24)
        f_m = ImageFont.truetype(str(font_med_path), 14)
    else:
        f_b = ImageFont.load_default()
        f_m = ImageFont.load_default()

    # 1. 99designs 6-sheet overview (3x2)
    sheets = [
        APP_OUT / "01-atelier-monolith-cinema.png",
        APP_OUT / "02-design-system-specimen.png",
        APP_OUT / "03-garden-editorial-web.png",
        APP_OUT / "04-factcheck-workbench-ui.png",
        APP_OUT / "05-maumgyeol-wellness-web.png",
        APP_OUT / "06-mindulle-identity-motifs.png",
    ]
    tw, th, pad = 420, 525, 28
    cw = pad * 4 + tw * 3
    ch = pad * 3 + th * 2 + 88
    ov = Image.new("RGB", (cw, ch), (238, 233, 224))
    dr = ImageDraw.Draw(ov)
    dr.text((pad, 20), "99designs Application — Stage 2 Refreshed 6-Sheet Showcase (1200×1500 PNG)", fill=(22, 22, 22), font=f_b)
    dr.text((pad, 52), "Dec 2026 live products (01–05) + upgraded Identity, Woodcut Motifs & Tactile Touchpoints (06)", fill=(90, 86, 80), font=f_m)
    for idx, pth in enumerate(sheets):
        r, c = divmod(idx, 3)
        x = pad + c * (tw + pad)
        y = 92 + r * (th + pad)
        im = Image.open(pth).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        ov.paste(im, (x, y))
        dr.rectangle([x, y, x + tw, y + th], outline=(185, 178, 166), width=1)
    ov_path = proof_dir / "00-99designs-application-overview.png"
    ov.save(ov_path)
    print(f"SAVED OVERVIEW: {ov_path} {ov.size}")


def main() -> int:
    TOUCHPOINTS_OUT.mkdir(parents=True, exist_ok=True)
    APP_OUT.mkdir(parents=True, exist_ok=True)
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    html_dir = VERIFY_DIR / "html"
    html_dir.mkdir(parents=True, exist_ok=True)

    tp_a_out = TOUCHPOINTS_OUT / "touchpoint-a-stationery-suite.png"
    tp_b_out = TOUCHPOINTS_OUT / "touchpoint-b-botanical-packaging.png"
    tp_a_stage = VERIFY_DIR / "touchpoint-a-stage.png"
    tp_b_stage = VERIFY_DIR / "touchpoint-b-stage.png"
    sheet_06_out = APP_OUT / "06-mindulle-identity-motifs.png"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])

        # 1. Touchpoint A (full 1600x1200 + stage-only 1460x1000 for Sheet 06)
        dm_a = render_page(browser, build_touchpoint_a_html(stage_only=False), html_dir / "touchpoint-a.html", tp_a_out, 1600, 1200)
        verify_rendered_png(tp_a_out, 1600, 1200, dm_a)

        dm_a_st = render_page(browser, build_touchpoint_a_html(stage_only=True), html_dir / "touchpoint-a-stage.html", tp_a_stage, 1460, 1000)
        verify_rendered_png(tp_a_stage, 1460, 1000, dm_a_st)

        # 2. Touchpoint B (full 1600x1200 + stage-only 1460x1000 for Sheet 06)
        dm_b = render_page(browser, build_touchpoint_b_html(stage_only=False), html_dir / "touchpoint-b.html", tp_b_out, 1600, 1200)
        verify_rendered_png(tp_b_out, 1600, 1200, dm_b)

        dm_b_st = render_page(browser, build_touchpoint_b_html(stage_only=True), html_dir / "touchpoint-b-stage.html", tp_b_stage, 1460, 1000)
        verify_rendered_png(tp_b_stage, 1460, 1000, dm_b_st)

        # 3. Touchpoint C / Updated 99designs Sheet 06 (1200x1500)
        dm_06 = render_page(browser, build_sheet_06_html(tp_a_stage, tp_b_stage), html_dir / "06-mindulle-identity-motifs.html", sheet_06_out, 1200, 1500)
        verify_rendered_png(sheet_06_out, 1200, 1500, dm_06)

        browser.close()

    # Copy visual proofs into /tmp/brand-stage2-verify/
    for src in [tp_a_out, tp_b_out, sheet_06_out]:
        shutil.copy2(src, VERIFY_DIR / src.name)

    # Also verify synced 01-05 sheets with verify_png
    for idx in range(1, 6):
        matches = sorted(APP_OUT.glob(f"0{idx}-*.png"))
        if not matches:
            raise RuntimeError(f"Missing synced sheet 0{idx} in {APP_OUT}")
        verify_rendered_png(matches[0], 1200, 1500)

    build_contact_sheets(VERIFY_DIR)
    print(f"DONE: all touchpoints and proofs generated in {VERIFY_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
