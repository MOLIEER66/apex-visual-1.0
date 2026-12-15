#!/usr/bin/env python3
"""
APEX VISUAL 1.0 — Layer 1 + Layer 2 Pixel Saliency & Bloom Auditor
==================================================================
"长了眼睛的视觉验收引擎" (Vision-Enabled Visual Acceptance Engine)

Layer 1: Static 5-Expert Visual Gate
  - OKLCH perceptual color tokens
  - Bipolar light/dark theme physics
  - Top-lit specular edge highlights
  - Concentric border-radius math
  - Optical letter-spacing & typographic rhythm
  - 2nd-order damped spring physics integrator
  - Zero AI purple-blue slop gradients (hard veto)
  - Zero muddy pure-black glow/halo shadows (hard veto)
  - Zero native browser dialogs: alert/confirm/prompt (hard veto)

Layer 2: Headless Chromium Rendering + Pillow/NumPy Pixel CV
  - Auto-detects /usr/bin/chromium via Playwright
  - Renders target HTML at Desktop (1440x900) and Mobile (390x844)
  - Computes Visual Center-of-Mass Offset %
  - Computes Whitespace / Background Breathing Ratio
  - Measures live DOM card overlaps, viewport overflowX, and same-row baselineDriftPx
  - Generates a viewable saliency edge + luminance energy heatmap PNG (saliency_heatmap.png)

Verdict & Exit Codes:
  - 0: "BLOOM 1.0 (ALL GATES PASSED)"
  - 2: "WILT (REJECTED — ROOT REWORK REQUIRED)"
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

VERDICT_BLOOM = "BLOOM 1.0 (ALL GATES PASSED)"
VERDICT_WILT = "WILT (REJECTED — ROOT REWORK REQUIRED)"

# Thresholds for Layer 2 Pixel CV & DOM Telemetry
THRESHOLDS = {
    "desktop": {
        "max_com_offset_pct": 18.0,
        "min_whitespace_ratio": 0.25,
        "max_whitespace_ratio": 0.90,
        "max_overlaps": 0,
        "max_overflow_x_px": 0,
        "max_baseline_drift_px": 4.0,
    },
    "mobile": {
        "max_com_offset_pct": 22.0,
        "min_whitespace_ratio": 0.20,
        "max_whitespace_ratio": 0.92,
        "max_overlaps": 0,
        "max_overflow_x_px": 0,
        "max_baseline_drift_px": 4.0,
    },
}


@dataclass
class GateResult:
    gate_id: str
    expert: str
    name: str
    passed: bool
    severity: str  # "veto" | "major"
    evidence: List[str] = field(default_factory=list)
    remediation: str = ""


# ---------------------------------------------------------------------------
# Layer 1: Static 5-Expert Visual Gate
# ---------------------------------------------------------------------------

def _strip_comments(source: str) -> str:
    """Remove HTML, CSS, and JS comments so comment text doesn't cause false positives."""
    no_html = re.sub(r"<!--[\s\S]*?-->", " ", source)
    no_block = re.sub(r"/\*[\s\S]*?\*/", " ", no_html)
    # Remove JS single-line comments carefully (avoid stripping http:// or https://)
    no_line = re.sub(r"(?<!:)//[^\n]*", " ", no_block)
    return no_line


def run_layer1_static_gates(html_path: Path) -> Dict[str, Any]:
    raw = html_path.read_text(encoding="utf-8", errors="replace")
    clean = _strip_comments(raw)
    gates: List[GateResult] = []

    # 1. OKLCH Color System
    oklch_matches = re.findall(r"oklch\(\s*[\d.]+%?\s+[\d.]+\s+[\d.]+(?:deg)?(?:\s*/\s*[\d.%]+)?\s*\)", clean, re.I)
    gates.append(GateResult(
        gate_id="L1_OKLCH",
        expert="Color & Lighting Optics",
        name="OKLCH Perceptual Color System",
        passed=len(oklch_matches) >= 3,
        severity="veto",
        evidence=oklch_matches[:5],
        remediation="Define core surface, ink, and accent palette tokens in perceptual oklch(L C H) space (>= 3 declarations).",
    ))

    # 2. Bipolar Light/Dark Physics
    dark_signals = re.findall(
        r"(prefers-color-scheme\s*:\s*(?:dark|light)|\[data-theme\s*=\s*['\"](?:dark|light)['\"]\]|\.(?:theme-dark|theme-light|dark-mode|light-mode)\b)",
        clean,
        re.I,
    )
    has_light_and_dark = (
        len(set(s.lower() for s in dark_signals)) >= 2
        or (
            bool(re.search(r"prefers-color-scheme\s*:\s*(?:dark|light)", clean, re.I))
            and bool(re.search(r":root\s*\{", clean, re.I))
        )
    )
    gates.append(GateResult(
        gate_id="L1_BIPOLAR_LIGHT_DARK",
        expert="Color & Lighting Optics",
        name="Bipolar Light/Dark Theme Physics",
        passed=has_light_and_dark,
        severity="veto",
        evidence=list(dict.fromkeys(dark_signals))[:5],
        remediation="Implement dual-polarity light/dark physics via :root + @media (prefers-color-scheme) or [data-theme='light'/'dark'] token sets.",
    ))

    # 3. Top-Lit Specular Edge
    top_lit_matches = re.findall(
        r"(inset\s+0\s+(?:0\.5px|1px|1\.5px)\s+0(?:\s+0)?\s+[^;,\n]+|border-top\s*:\s*1px\s+solid\s+(?:oklch|rgba|hsla|var\(--[^)]*(?:highlight|specular|edge|top))[^;\n]*)",
        clean,
        re.I,
    )
    gates.append(GateResult(
        gate_id="L1_TOP_LIT_EDGE",
        expert="Color & Lighting Optics",
        name="Top-Lit Specular Edge Physics",
        passed=len(top_lit_matches) >= 1,
        severity="veto",
        evidence=top_lit_matches[:4],
        remediation="Add top-edge specular lighting (e.g. box-shadow: inset 0 1px 0 oklch(1 0 0 / 0.14) or top specular border) to elevated surfaces.",
    ))

    # 4. Concentric Border Radius
    concentric_matches = re.findall(
        r"(border-radius\s*:\s*calc\([^;]*var\(--[^)]*radius[^)]*\)[^;]*-[^;]+\)|--radius-(?:inner|outer|card|nest)\s*:)",
        clean,
        re.I,
    )
    has_concentric = (
        any("calc(" in m.lower() for m in concentric_matches)
        or (
            bool(re.search(r"--radius-outer\b", clean, re.I))
            and bool(re.search(r"--radius-inner\b", clean, re.I))
        )
    )
    gates.append(GateResult(
        gate_id="L1_CONCENTRIC_RADIUS",
        expert="Geometry & Micro-Composition",
        name="Concentric Border-Radius Math",
        passed=has_concentric,
        severity="veto",
        evidence=concentric_matches[:4],
        remediation="Enforce concentric curvature (R_inner = R_outer - padding) via calc(var(--radius-outer) - var(--pad)) or paired --radius-outer/--radius-inner tokens.",
    ))

    # 5. Optical Letter Spacing
    optical_ls_matches = re.findall(
        r"(letter-spacing\s*:\s*-[0-9.]+(?:em|rem|px)|font-optical-sizing\s*:\s*auto)",
        clean,
        re.I,
    )
    gates.append(GateResult(
        gate_id="L1_OPTICAL_TRACKING",
        expert="Typography & Optical Rhythm",
        name="Optical Letter-Spacing & Tracking",
        passed=len(optical_ls_matches) >= 1,
        severity="veto",
        evidence=optical_ls_matches[:5],
        remediation="Apply negative optical tracking on display headings (e.g. letter-spacing: -0.03em) and/or font-optical-sizing: auto.",
    ))

    # 6. 2nd-Order Spring Physics Integrator
    has_spring_ode = (
        bool(re.search(r"\b(stiffness|kSpring|springK)\b", clean, re.I))
        and bool(re.search(r"\b(damping|cDamp|springDamping)\b", clean, re.I))
        and bool(re.search(r"\b(velocity|vel|vy|vx)\b", clean, re.I))
        and bool(re.search(r"requestAnimationFrame", clean))
    )
    spring_evidence: List[str] = []
    if has_spring_ode:
        spring_evidence = ["Found 2nd-order spring integrator (stiffness + damping + velocity + requestAnimationFrame)"]
    gates.append(GateResult(
        gate_id="L1_SPRING_INTEGRATOR",
        expert="Interaction & Spring Physics",
        name="2nd-Order Damped Spring Integrator",
        passed=has_spring_ode,
        severity="veto",
        evidence=spring_evidence,
        remediation="Implement a real 2nd-order spring integrator (F = -k*(x-target) - c*v; v += a*dt; x += v*dt) driven by requestAnimationFrame.",
    ))

    # 7. Zero AI Purple-Blue Slop Gradients (Hard Veto)
    ai_slop_patterns = [
        r"(?:linear|radial|conic)-gradient\([^;{}]*(?:#(?:6366f1|4f46e5|7c3aed|8b5cf6|a855f7|9333ea|6d28d9|5b21b6)|purple|indigo|violet)[^;{}]*(?:#(?:3b82f6|2563eb|06b6d4|38bdf8|0ea5e9|ec4899|6366f1|8b5cf6)|blue|cyan|indigo|magenta|pink)[^;{}]*\)",
        r"(?:linear|radial|conic)-gradient\([^;{}]*(?:#(?:3b82f6|2563eb|06b6d4|38bdf8)|blue|cyan)[^;{}]*(?:#(?:6366f1|7c3aed|8b5cf6|a855f7|9333ea)|purple|indigo|violet)[^;{}]*\)",
        r"\bfrom-(?:indigo|purple|violet)-\d+\b[^\"'>]*\bto-(?:blue|cyan|purple|indigo|pink|fuchsia)-\d+\b",
        r"\bfrom-(?:blue|cyan)-\d+\b[^\"'>]*\bto-(?:purple|indigo|violet)-\d+\b",
    ]
    slop_hits: List[str] = []
    for pat in ai_slop_patterns:
        slop_hits.extend(re.findall(pat, clean, re.I))
    gates.append(GateResult(
        gate_id="L1_ZERO_AI_SLOP_GRADIENT",
        expert="Color & Lighting Optics",
        name="Zero AI Purple-Blue Slop Gradients",
        passed=len(slop_hits) == 0,
        severity="veto",
        evidence=slop_hits[:5],
        remediation="Eliminate cliché AI purple/indigo-to-blue/cyan gradients; use calibrated OKLCH editorial/physical materials.",
    ))

    # 8. Zero Pure-Black Muddy Glow / Halo (Hard Veto)
    black_glow_hits: List[str] = []
    for shadow_match in re.finditer(r"(?:box-shadow\s*:([^;{}]+)|drop-shadow\(([^;{}]+)\))", clean, re.I):
        val = shadow_match.group(1) or shadow_match.group(2) or ""
        # Flag pure #000 / #000000 / rgb(0,0,0) or high-opacity rgba(0,0,0, >=0.35)
        if re.search(r"(#000(?:000)?\b|rgb\(\s*0\s*,\s*0\s*,\s*0\s*\)|black\b)", val, re.I):
            black_glow_hits.append(shadow_match.group(0).strip()[:100])
            continue
        for rgba_m in re.finditer(r"rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*([0-9.]+)\s*\)", val, re.I):
            try:
                if float(rgba_m.group(1)) >= 0.35:
                    black_glow_hits.append(shadow_match.group(0).strip()[:100])
                    break
            except ValueError:
                pass
    gates.append(GateResult(
        gate_id="L1_ZERO_PURE_BLACK_GLOW",
        expert="Color & Lighting Optics",
        name="Zero Muddy Pure-Black Glow/Shadows",
        passed=len(black_glow_hits) == 0,
        severity="veto",
        evidence=black_glow_hits[:5],
        remediation="Replace pure #000 / heavy rgba(0,0,0,>=0.35) shadows with hue-tinted OKLCH ambient occlusion shadows.",
    ))

    # 9. Zero Native Browser Dialogs (Hard Veto)
    dialog_hits = re.findall(r"(?<![.\w$])(?:window\.)?(?:alert|confirm|prompt)\s*\(", clean)
    gates.append(GateResult(
        gate_id="L1_ZERO_NATIVE_DIALOGS",
        expert="System Purity & Native Contract",
        name="Zero Native Browser Dialogs (alert/confirm/prompt)",
        passed=len(dialog_hits) == 0,
        severity="veto",
        evidence=dialog_hits[:5],
        remediation="Remove all native alert()/confirm()/prompt() calls and replace with bespoke in-canvas toast/modal components.",
    ))

    passed_count = sum(1 for g in gates if g.passed)
    return {
        "passed": all(g.passed for g in gates),
        "score": f"{passed_count}/{len(gates)}",
        "failed_gates": [g.gate_id for g in gates if not g.passed],
        "gates": [asdict(g) for g in gates],
    }


# ---------------------------------------------------------------------------
# Layer 2: Headless Chromium + Pillow/NumPy Pixel Computer Vision
# ---------------------------------------------------------------------------

def detect_chromium_executable() -> Optional[str]:
    candidates = [
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("google-chrome"),
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


DOM_TELEMETRY_JS = """
() => {
  const vw = window.innerWidth;
  const scrollW = document.documentElement.scrollWidth;
  const overflowX = Math.max(0, Math.round(scrollW - vw));

  // Find offending overflowing elements if overflowX > 0
  const overflowElements = [];
  if (overflowX > 0) {
    for (const el of document.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > vw + 1) {
        overflowElements.push({
          tag: el.tagName.toLowerCase(),
          className: (el.className || '').toString().slice(0, 60),
          right: Math.round(r.right),
          viewportWidth: vw
        });
        if (overflowElements.length >= 5) break;
      }
    }
  }

  // Collect candidate card/panel elements (deduplicated, leaf-level containers)
  const selector = '[data-card], .card, .bento-card, .metric-card, .panel, article, [role="article"], .grid > *, .cards > *';
  const rawNodes = Array.from(document.querySelectorAll(selector)).filter(el => {
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width >= 40 && r.height >= 24;
  });

  // Keep only non-nested cards (skip ancestors that contain another matched card)
  const cards = rawNodes.filter(el => !rawNodes.some(other => other !== el && el.contains(other)));
  const rects = cards.map((el, idx) => {
    const r = el.getBoundingClientRect();
    return {
      idx,
      tag: el.tagName.toLowerCase(),
      id: el.id || '',
      className: (el.className || '').toString().slice(0, 40),
      bentoSpan: el.hasAttribute('data-bento-span'),
      left: r.left,
      top: r.top,
      right: r.right,
      bottom: r.bottom,
      width: r.width,
      height: r.height
    };
  });

  // 1. Pairwise card overlaps (> 2px intersection in both axes)
  const overlapPairs = [];
  for (let i = 0; i < rects.length; i++) {
    for (let j = i + 1; j < rects.length; j++) {
      const a = rects[i], b = rects[j];
      const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (ox > 2.0 && oy > 2.0) {
        overlapPairs.push({
          a: a.id || a.className || `${a.tag}#${a.idx}`,
          b: b.id || b.className || `${b.tag}#${b.idx}`,
          overlapPx: [Math.round(ox), Math.round(oy)]
        });
      }
    }
  }

  // 2. Same-row baseline drift (cards sharing top within <= 24px, excluding explicit multi-row bento spans)
  const rowCandidates = rects.filter(r => !r.bentoSpan).sort((a, b) => a.top - b.top);
  const rows = [];
  for (const r of rowCandidates) {
    let placed = false;
    for (const row of rows) {
      if (Math.abs(row[0].top - r.top) <= 24.0) {
        row.push(r);
        placed = true;
        break;
      }
    }
    if (!placed) rows.push([r]);
  }

  let maxBaselineDriftPx = 0;
  const rowDrifts = [];
  for (const row of rows) {
    if (row.length < 2) continue;
    const bottoms = row.map(c => c.bottom);
    const drift = Math.max(...bottoms) - Math.min(...bottoms);
    if (drift > maxBaselineDriftPx) maxBaselineDriftPx = drift;
    rowDrifts.push({
      rowTop: Math.round(row[0].top),
      cardCount: row.length,
      driftPx: Number(drift.toFixed(2))
    });
  }

  return {
    viewportWidth: vw,
    viewportHeight: window.innerHeight,
    scrollWidth: scrollW,
    overflowX,
    overflowElements,
    cardCount: rects.length,
    overlaps: overlapPairs.length,
    overlapPairs: overlapPairs.slice(0, 5),
    baselineDriftPx: Number(maxBaselineDriftPx.toFixed(2)),
    rowDrifts
  };
}
"""


def _sobel_magnitude(lum: np.ndarray) -> np.ndarray:
    """Fast vectorized 3x3 Sobel gradient magnitude on a 2D float32 luminance array."""
    p = np.pad(lum, 1, mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
    )
    return np.hypot(gx, gy)


def _inferno_colormap(norm_map: np.ndarray) -> np.ndarray:
    """Map [0, 1] scalar field to perceptual Inferno-inspired RGB uint8 image."""
    # Anchor stops: black -> deep violet-indigo -> crimson -> bright amber -> warm white
    stops = np.array([0.0, 0.22, 0.50, 0.78, 1.0], dtype=np.float32)
    colors = np.array([
        [10, 8, 22],
        [72, 24, 106],
        [196, 56, 62],
        [248, 165, 36],
        [252, 250, 210],
    ], dtype=np.float32)

    flat = np.clip(norm_map.ravel(), 0.0, 1.0)
    rgb = np.empty((flat.size, 3), dtype=np.float32)
    for ch in range(3):
        rgb[:, ch] = np.interp(flat, stops, colors[:, ch])
    return rgb.reshape((*norm_map.shape, 3)).astype(np.uint8)


def analyze_screenshot_pixels(img_path: Path) -> Tuple[Dict[str, Any], np.ndarray, Image.Image]:
    """Compute saliency map, Visual Center-of-Mass offset %, and Whitespace ratio."""
    img = Image.open(img_path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape

    # Perceptual luminance (Rec. 709)
    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]

    # 1. Edge energy via Sobel gradient
    grad = _sobel_magnitude(lum)
    grad_p99 = float(np.percentile(grad, 99.5)) + 1e-6
    grad_norm = np.clip(grad / grad_p99, 0.0, 1.0)

    # 2. Multi-scale center-surround luminance contrast via Gaussian blur
    lum_u8 = Image.fromarray((np.clip(lum, 0.0, 1.0) * 255.0).astype(np.uint8), mode="L")
    blurred = np.asarray(lum_u8.filter(ImageFilter.GaussianBlur(radius=14)), dtype=np.float32) / 255.0
    contrast = np.abs(lum - blurred)
    contrast_p99 = float(np.percentile(contrast, 99.5)) + 1e-6
    contrast_norm = np.clip(contrast / contrast_p99, 0.0, 1.0)

    # 3. Dominant background estimation from 8px perimeter border
    border_pixels = np.concatenate([
        arr[:8, :, :].reshape(-1, 3),
        arr[-8:, :, :].reshape(-1, 3),
        arr[:, :8, :].reshape(-1, 3),
        arr[:, -8:, :].reshape(-1, 3),
    ], axis=0)
    bg_rgb = np.median(border_pixels, axis=0)
    bg_dist = np.linalg.norm(arr - bg_rgb[None, None, :], axis=2)
    chroma_p99 = float(np.percentile(bg_dist, 99.0)) + 1e-6
    chroma_norm = np.clip(bg_dist / chroma_p99, 0.0, 1.0)

    # Combined Saliency Energy Map
    saliency = 0.45 * grad_norm + 0.35 * contrast_norm + 0.20 * chroma_norm
    s_max = float(saliency.max()) + 1e-6
    saliency = np.clip(saliency / s_max, 0.0, 1.0)

    # Visual Center-of-Mass (weighted by saliency^1.5 to emphasize strong focal anchors)
    weights = np.power(saliency, 1.5)
    total_w = float(weights.sum())
    if total_w > 1e-6:
        ys, xs = np.indices((h, w), dtype=np.float32)
        cx = float((xs * weights).sum() / total_w)
        cy = float((ys * weights).sum() / total_w)
    else:
        cx, cy = w / 2.0, h / 2.0

    dx_pct = abs(cx - w / 2.0) / (w / 2.0) * 100.0
    dy_pct = abs(cy - h / 2.0) / (h / 2.0) * 100.0
    radial_offset_pct = math.hypot(cx - w / 2.0, cy - h / 2.0) / math.hypot(w / 2.0, h / 2.0) * 100.0

    # Whitespace / Background Breathing Ratio
    whitespace_mask = (bg_dist < 0.055) & (grad < 0.045)
    whitespace_ratio = float(whitespace_mask.mean())

    metrics = {
        "resolution": f"{w}x{h}",
        "dominantBackgroundHex": "#{:02x}{:02x}{:02x}".format(
            int(round(bg_rgb[0] * 255)),
            int(round(bg_rgb[1] * 255)),
            int(round(bg_rgb[2] * 255)),
        ),
        "visualCenterOfMassPx": [round(cx, 1), round(cy, 1)],
        "geometricCenterPx": [round(w / 2.0, 1), round(h / 2.0, 1)],
        "visualCenterOfMassOffsetX_Pct": round(dx_pct, 2),
        "visualCenterOfMassOffsetY_Pct": round(dy_pct, 2),
        "visualCenterOfMassOffsetPct": round(radial_offset_pct, 2),
        "whitespaceRatio": round(whitespace_ratio, 4),
        "whitespacePct": round(whitespace_ratio * 100.0, 2),
        "meanSaliencyEnergy": round(float(saliency.mean()), 4),
    }
    return metrics, saliency, img


def render_saliency_heatmap(
    base_img: Image.Image,
    saliency: np.ndarray,
    desktop_metrics: Dict[str, Any],
    desktop_dom: Dict[str, Any],
    verdict: str,
    out_path: Path,
) -> None:
    """Save a viewable saliency edge & luminance energy heatmap PNG with CoM reticle and HUD."""
    w, h = base_img.size
    # Dimmed grayscale structural base so the heatmap stays legible against actual UI
    gray = np.asarray(base_img.convert("L"), dtype=np.float32)
    base_rgb = np.stack([gray, gray, gray], axis=-1) * 0.42

    # Smooth saliency slightly for readable thermal contours while preserving crisp edges
    sal_img = Image.fromarray((np.clip(saliency, 0.0, 1.0) * 255.0).astype(np.uint8), mode="L")
    sal_smooth = np.asarray(sal_img.filter(ImageFilter.GaussianBlur(radius=3)), dtype=np.float32) / 255.0
    combined_heat = np.clip(0.65 * sal_smooth + 0.35 * saliency, 0.0, 1.0)

    heat_rgb = _inferno_colormap(combined_heat).astype(np.float32)
    blended = np.clip(base_rgb + 0.68 * heat_rgb, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(blended, mode="RGB")
    draw = ImageDraw.Draw(canvas)

    # Geometric center crosshair (subtle cyan-white)
    gx, gy = w / 2.0, h / 2.0
    draw.line([(gx - 20, gy), (gx + 20, gy)], fill=(180, 225, 255), width=2)
    draw.line([(gx, gy - 20), (gx, gy + 20)], fill=(180, 225, 255), width=2)

    # Visual Center-of-Mass reticle & vector arrow
    cx, cy = desktop_metrics["visualCenterOfMassPx"]
    draw.line([(gx, gy), (cx, cy)], fill=(255, 240, 120), width=2)
    r_outer, r_inner = 18, 6
    draw.ellipse([(cx - r_outer, cy - r_outer), (cx + r_outer, cy + r_outer)], outline=(255, 240, 120), width=3)
    draw.ellipse([(cx - r_inner, cy - r_inner), (cx + r_inner, cy + r_inner)], fill=(255, 95, 65), outline=(255, 255, 255), width=2)

    # Bottom HUD bar with exact quantitative telemetry
    hud_h = 44
    draw.rectangle([(0, h - hud_h), (w, h)], fill=(12, 12, 18))
    draw.line([(0, h - hud_h), (w, h - hud_h)], fill=(255, 255, 255), width=1)
    is_bloom = verdict == VERDICT_BLOOM
    badge_color = (74, 222, 128) if is_bloom else (248, 113, 113)
    hud_text = (
        f"APEX VISUAL 1.0 SALIENCY HEATMAP  |  "
        f"CoM Offset: {desktop_metrics['visualCenterOfMassOffsetPct']}%  |  "
        f"Whitespace: {desktop_metrics['whitespacePct']}%  |  "
        f"Overlaps: {desktop_dom['overlaps']}  |  "
        f"OverflowX: {desktop_dom['overflowX']}px  |  "
        f"BaselineDrift: {desktop_dom['baselineDriftPx']}px  |  "
        f"{verdict}"
    )
    font = ImageFont.load_default()
    draw.ellipse([(14, h - hud_h + 15), (28, h - hud_h + 29)], fill=badge_color)
    draw.text((38, h - hud_h + 16), hud_text, fill=(242, 244, 248), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)


def run_layer2_chromium_cv(
    html_path: Path,
    out_dir: Path,
    keep_screenshots: bool = True,
) -> Tuple[Dict[str, Any], Optional[Image.Image], Optional[np.ndarray]]:
    chromium_path = detect_chromium_executable()
    target_url = html_path.resolve().as_uri()
    out_dir.mkdir(parents=True, exist_ok=True)

    desktop_png = out_dir / "desktop_1440x900.png"
    mobile_png = out_dir / "mobile_390x844.png"

    viewports = [
        ("desktop", 1440, 900, False, desktop_png),
        ("mobile", 390, 844, True, mobile_png),
    ]

    results: Dict[str, Any] = {
        "chromiumExecutable": chromium_path or "playwright-bundled",
        "targetUrl": target_url,
        "viewports": {},
        "violations": [],
        "passed": True,
    }

    desktop_img_obj: Optional[Image.Image] = None
    desktop_saliency: Optional[np.ndarray] = None

    launch_kwargs: Dict[str, Any] = {
        "headless": True,
        "args": [
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--font-render-hinting=none",
        ],
    }
    if chromium_path:
        launch_kwargs["executable_path"] = chromium_path

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        try:
            for name, vw, vh, is_mobile, shot_path in viewports:
                context = browser.new_context(
                    viewport={"width": vw, "height": vh},
                    device_scale_factor=1,
                    is_mobile=is_mobile,
                    has_touch=is_mobile,
                )
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(target_url, wait_until="networkidle", timeout=20000)
                page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
                page.wait_for_timeout(300)

                dom_metrics = page.evaluate(DOM_TELEMETRY_JS)
                page.screenshot(path=str(shot_path), full_page=False)
                context.close()

                pixel_metrics, saliency, img_obj = analyze_screenshot_pixels(shot_path)
                if name == "desktop":
                    desktop_img_obj = img_obj
                    desktop_saliency = saliency

                if not keep_screenshots and shot_path.exists():
                    shot_path.unlink()

                # Evaluate Layer 2 thresholds
                th = THRESHOLDS[name]
                vp_violations: List[str] = []
                if dom_metrics["overflowX"] > th["max_overflow_x_px"]:
                    vp_violations.append(f"{name}: overflowX={dom_metrics['overflowX']}px > {th['max_overflow_x_px']}px")
                if dom_metrics["overlaps"] > th["max_overlaps"]:
                    vp_violations.append(f"{name}: overlaps={dom_metrics['overlaps']} > {th['max_overlaps']}")
                if dom_metrics["baselineDriftPx"] > th["max_baseline_drift_px"]:
                    vp_violations.append(f"{name}: baselineDriftPx={dom_metrics['baselineDriftPx']}px > {th['max_baseline_drift_px']}px")
                if pixel_metrics["visualCenterOfMassOffsetPct"] > th["max_com_offset_pct"]:
                    vp_violations.append(
                        f"{name}: visualCenterOfMassOffsetPct={pixel_metrics['visualCenterOfMassOffsetPct']}% > {th['max_com_offset_pct']}%"
                    )
                ws = pixel_metrics["whitespaceRatio"]
                if ws < th["min_whitespace_ratio"] or ws > th["max_whitespace_ratio"]:
                    vp_violations.append(
                        f"{name}: whitespaceRatio={ws} outside [{th['min_whitespace_ratio']}, {th['max_whitespace_ratio']}]"
                    )
                if page_errors:
                    vp_violations.append(f"{name}: {len(page_errors)} runtime pageErrors")

                results["violations"].extend(vp_violations)
                results["viewports"][name] = {
                    "passed": len(vp_violations) == 0,
                    "screenshotPath": str(shot_path) if keep_screenshots else None,
                    "dom": dom_metrics,
                    "pixel": pixel_metrics,
                    "consoleErrors": console_errors,
                    "pageErrors": page_errors,
                    "violations": vp_violations,
                }
        finally:
            browser.close()

    results["passed"] = len(results["violations"]) == 0
    return results, desktop_img_obj, desktop_saliency


# ---------------------------------------------------------------------------
# Main Orchestrator
# ---------------------------------------------------------------------------

def audit_html(
    html_path: Path,
    out_dir: Path,
    keep_screenshots: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if not html_path.is_file():
        raise FileNotFoundError(f"Target HTML not found: {html_path}")

    layer1 = run_layer1_static_gates(html_path)
    layer2, desktop_img, desktop_saliency = run_layer2_chromium_cv(
        html_path=html_path,
        out_dir=out_dir,
        keep_screenshots=keep_screenshots,
    )

    all_passed = bool(layer1["passed"] and layer2["passed"])
    verdict = VERDICT_BLOOM if all_passed else VERDICT_WILT
    exit_code = 0 if all_passed else 2

    heatmap_path = out_dir / "saliency_heatmap.png"
    if desktop_img is not None and desktop_saliency is not None:
        render_saliency_heatmap(
            base_img=desktop_img,
            saliency=desktop_saliency,
            desktop_metrics=layer2["viewports"]["desktop"]["pixel"],
            desktop_dom=layer2["viewports"]["desktop"]["dom"],
            verdict=verdict,
            out_path=heatmap_path,
        )
        layer2["saliencyHeatmapPath"] = str(heatmap_path)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {
        "engine": "APEX VISUAL 1.0 — Pixel Saliency & Bloom Auditor",
        "targetHtml": str(html_path.resolve()),
        "elapsedMs": elapsed_ms,
        "verdict": verdict,
        "exitCode": exit_code,
        "layer1_static_gates": layer1,
        "layer2_chromium_pixel_cv": layer2,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="APEX VISUAL 1.0 — Layer 1 Static + Layer 2 Headless Chromium Pixel Saliency Auditor"
    )
    parser.add_argument("html_file", help="Path to target HTML file to audit")
    parser.add_argument(
        "--out-dir",
        default=None,
        help="Output directory for saliency_heatmap.png and screenshots (default: <html_dir>/bloom_audit_artifacts)",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help="Optional file path to write the JSON verdict report",
    )
    parser.add_argument(
        "--discard-screenshots",
        action="store_true",
        help="Delete raw viewport PNGs after generating saliency_heatmap.png",
    )
    args = parser.parse_args()

    html_path = Path(args.html_file).resolve()
    out_dir = Path(args.out_dir).resolve() if args.out_dir else (html_path.parent / "bloom_audit_artifacts")

    report = audit_html(
        html_path=html_path,
        out_dir=out_dir,
        keep_screenshots=not args.discard_screenshots,
    )

    payload = json.dumps(report, ensure_ascii=False, indent=2)
    print(payload)

    if args.json_out:
        json_path = Path(args.json_out).resolve()
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(payload + "\n", encoding="utf-8")

    return int(report["exitCode"])


if __name__ == "__main__":
    sys.exit(main())
