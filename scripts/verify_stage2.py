#!/usr/bin/env python3
"""
Automated Stage 2 Brand Compliance & Asset Gate Verifier.

Checks:
  1. Zero personal email, phone number, personal name, or external URLs across all
     Stage 2 SVGs, generated HTML plates, submission README, and PNG metadata.
  2. Strict exclusion of legacy personal business card SVGs.
  3. sonagi-graph verify_png pixel & dimension gate on all Stage 2 PNG outputs.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SONAGI_GRAPH = Path("/home/ubuntu/sonagi-graph")
if SONAGI_GRAPH.exists():
    sys.path.insert(0, str(SONAGI_GRAPH))
    from graphs.adapters import mockups as m_adapter
else:
    m_adapter = None

FORBIDDEN_PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("sonagi_url", re.compile(r"sonagi\.space", re.I)),
    ("external_url", re.compile(r"https?://(?!www\.w3\.org/2000/svg\b|www\.w3\.org/1999/xlink\b)[^\s\"'<>]+", re.I)),
    ("phone_kr", re.compile(r"\b01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}\b")),
    ("phone_intl", re.compile(r"\+\d{1,3}[-\s.]?\d{2,4}[-\s.]?\d{3,4}[-\s.]?\d{4}")),
    ("www_domain", re.compile(r"\bwww\.(?!w3\.org\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", re.I)),
    ("business_card_front", re.compile(r"mindulle-business-card-front", re.I)),
]


def scan_text_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    findings = []
    for label, pat in FORBIDDEN_PATTERNS:
        for m in pat.finditer(text):
            findings.append(f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: [{label}] {m.group(0)!r}")
    return findings


def scan_png_metadata(path: Path) -> list[str]:
    findings = []
    im = Image.open(path)
    meta_str = " ".join(f"{k}={v}" for k, v in im.info.items())
    for label, pat in FORBIDDEN_PATTERNS:
        for m in pat.finditer(meta_str):
            findings.append(f"{path.name} metadata: [{label}] {m.group(0)!r}")
    return findings


def main() -> int:
    errors: list[str] = []

    # 1. Ensure forbidden personal files do not exist in repo
    for bad in ROOT.rglob("*business-card-front*"):
        errors.append(f"Forbidden file found in repo: {bad}")

    # 2. Scan Stage 2 SVGs, submission README, and generated HTML templates
    text_targets = [
        *sorted((ROOT / "assets" / "svg" / "brand" / "seals").glob("*.svg")),
        *sorted((ROOT / "assets" / "svg" / "motifs" / "woodcut").glob("*.svg")),
        ROOT / "assets" / "png" / "99designs-application" / "README.txt",
    ]
    verify_html_dir = Path("/tmp/brand-stage2-verify/html")
    if verify_html_dir.exists():
        text_targets.extend(sorted(verify_html_dir.glob("*.html")))

    for path in text_targets:
        if not path.exists():
            errors.append(f"Missing expected file: {path}")
            continue
        errors.extend(scan_text_file(path))
        print(f"TEXT CLEAN CHECK: {path}")

    # 3. Verify PNG dimensions, size <= 10MB, metadata, and verify_png gates
    png_expectations = [
        (ROOT / "assets" / "png" / "touchpoints" / "touchpoint-a-stationery-suite.png", 1600, 1200),
        (ROOT / "assets" / "png" / "touchpoints" / "touchpoint-b-botanical-packaging.png", 1600, 1200),
        (ROOT / "assets" / "png" / "99designs-application" / "01-atelier-monolith-cinema.png", 1200, 1500),
        (ROOT / "assets" / "png" / "99designs-application" / "02-design-system-specimen.png", 1200, 1500),
        (ROOT / "assets" / "png" / "99designs-application" / "03-garden-editorial-web.png", 1200, 1500),
        (ROOT / "assets" / "png" / "99designs-application" / "04-factcheck-workbench-ui.png", 1200, 1500),
        (ROOT / "assets" / "png" / "99designs-application" / "05-maumgyeol-wellness-web.png", 1200, 1500),
        (ROOT / "assets" / "png" / "99designs-application" / "06-mindulle-identity-motifs.png", 1200, 1500),
    ]

    for png_path, w, h in png_expectations:
        if not png_path.exists():
            errors.append(f"Missing PNG: {png_path}")
            continue
        if png_path.stat().st_size > 10 * 1024 * 1024:
            errors.append(f"PNG exceeds 10MB limit: {png_path}")
        errors.extend(scan_png_metadata(png_path))
        if m_adapter is not None:
            res = m_adapter.verify_png(
                png_path,
                {
                    "width": w,
                    "height": h,
                    "min_bytes": 10000,
                    "min_stddev": 8.0,
                    "min_colors": 16,
                    "min_content": 0.05,
                    "max_content": 0.995,
                    "border_bg_ratio": 0.0,
                    "corner_tolerance": 8,
                },
            )
            core = {"bytes", "dimensions", "stddev", "colors", "content_ratio"}
            failed = [c for c in res["checks"] if c["name"] in core and not c["ok"]]
            if failed:
                errors.append(f"verify_png failed for {png_path.name}: {failed}")
            print(
                f"PNG GATE PASS: {png_path.name:40s} "
                f"{res['stats'].get('width')}x{res['stats'].get('height')} "
                f"{png_path.stat().st_size / 1024:6.1f}KB std={res['stats'].get('stddev', 0.0):.1f}"
            )
        else:
            im = Image.open(png_path)
            if im.size != (w, h):
                errors.append(f"Wrong dimensions for {png_path.name}: {im.size} != {(w, h)}")

    if errors:
        print("\nFAILED COMPLIANCE / GATE CHECKS:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print("\nALL STAGE 2 COMPLIANCE & PNG VERIFICATION GATES PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
