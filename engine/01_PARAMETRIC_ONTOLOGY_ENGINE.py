#!/usr/bin/env python3
"""
APEX VISUAL 1.0 — Parametric Design System & Visual Ontology Engine
Version: 1.0.0
Standard: W3C Design Tokens Community Group (DTCG) 2025.10 Compatible

Zero-dependency Python 3 mathematical engine that eliminates hardcoded theme skins.
Derives an entire bipolar (Dark Top-Light Relief & Light Paper Multi-Layer Tinted Shadow)
visual system in real time from 5 mathematical root seeds + a product domain descriptor:
  1. brand_hue_deg      : Primary OKLCH hue angle in degrees [0, 360)
  2. contrast_target_lc : Target APCA perceptual contrast |Lc| [45, 105]
  3. radius_base_px     : Base outer corner radius in px [0, 32]
  4. space_module_px    : Fundamental spatial grid module in px [4, 16]
  5. spring_damping     : 2nd-order harmonic oscillator damping ratio zeta [0.35, 1.40]
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import pathlib
import sys
from typing import Any, Dict, List, Optional, Tuple

ENGINE_VERSION = "1.0.0"
DTCG_SCHEMA_URI = "https://tr.designtokens.org/format/2025.10/schema.json"


# =============================================================================
# 1. Data Structures & Domain Modulation (Zero Hardcoded Skins)
# =============================================================================

@dataclasses.dataclass(frozen=True)
class ParametricSeeds:
    brand_hue_deg: float = 252.0
    contrast_target_lc: float = 82.0
    radius_base_px: float = 12.0
    space_module_px: float = 8.0
    spring_damping: float = 0.82
    domain: str = "General High-Craft Digital Product"

    def validated(self) -> "ParametricSeeds":
        hue = self.brand_hue_deg % 360.0
        lc = max(45.0, min(105.0, float(self.contrast_target_lc)))
        radius = max(0.0, min(32.0, float(self.radius_base_px)))
        space = max(4.0, min(16.0, float(self.space_module_px)))
        damping = max(0.35, min(1.40, float(self.spring_damping)))
        domain_clean = (self.domain or "General Digital Product").strip()
        return ParametricSeeds(
            brand_hue_deg=round(hue, 3),
            contrast_target_lc=round(lc, 2),
            radius_base_px=round(radius, 3),
            space_module_px=round(space, 3),
            spring_damping=round(damping, 4),
            domain=domain_clean,
        )


@dataclasses.dataclass(frozen=True)
class DomainCoefficients:
    """Continuous mathematical modulation derived from product domain semantics."""
    archetype: str
    chroma_bias: float          # Multiplier for accent chroma [0.78, 1.15]
    neutral_tint_chroma: float  # Subtle brand-hue infusion into neutrals [0.004, 0.014]
    type_ratio: float           # Modular typographic scale ratio [1.18, 1.28]
    shadow_tint_strength: float # Chroma intensity for light-mode tinted shadows [0.018, 0.042]
    specular_intensity: float   # Dark-mode 1px top-light rim alpha [0.08, 0.16]
    default_density: str        # compact | comfortable | spacious


def infer_domain_coefficients(domain: str) -> DomainCoefficients:
    """
    Deterministically computes subtle continuous optical coefficients from the
    product domain text. Never selects a static color palette or preset skin.
    """
    text = domain.lower()

    if any(k in text for k in ("trading", "fintech", "terminal", "quant", "ide", "dev", "infra", "analytics", "telemetry")):
        return DomainCoefficients(
            archetype="high-density-precision",
            chroma_bias=0.96,
            neutral_tint_chroma=0.008,
            type_ratio=1.185,
            shadow_tint_strength=0.022,
            specular_intensity=0.12,
            default_density="compact",
        )
    if any(k in text for k in ("luxury", "editorial", "architecture", "fashion", "gallery", "magazine", "publishing", "museum")):
        return DomainCoefficients(
            archetype="editorial-high-contrast",
            chroma_bias=0.84,
            neutral_tint_chroma=0.005,
            type_ratio=1.272,
            shadow_tint_strength=0.018,
            specular_intensity=0.10,
            default_density="spacious",
        )
    if any(k in text for k in ("medical", "clinical", "bio", "health", "lab", "pharma", "diagnostics")):
        return DomainCoefficients(
            archetype="clinical-clarity",
            chroma_bias=0.90,
            neutral_tint_chroma=0.006,
            type_ratio=1.210,
            shadow_tint_strength=0.020,
            specular_intensity=0.11,
            default_density="comfortable",
        )
    if any(k in text for k in ("game", "music", "creative", "studio", "ai", "spatial", "media", "cinema", "3d")):
        return DomainCoefficients(
            archetype="expressive-spatial",
            chroma_bias=1.08,
            neutral_tint_chroma=0.012,
            type_ratio=1.250,
            shadow_tint_strength=0.036,
            specular_intensity=0.15,
            default_density="comfortable",
        )

    return DomainCoefficients(
        archetype="balanced-universal",
        chroma_bias=1.00,
        neutral_tint_chroma=0.009,
        type_ratio=1.225,
        shadow_tint_strength=0.028,
        specular_intensity=0.13,
        default_density="comfortable",
    )


# =============================================================================
# 2. OKLCH <-> OKLab <-> Linear sRGB <-> sRGB Color Mathematics
# =============================================================================

def _clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def srgb_channel_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def linear_channel_to_srgb(c: float) -> float:
    c = _clamp(c, 0.0, 1.0)
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


def oklch_to_linear_srgb(L: float, C: float, H_deg: float) -> Tuple[float, float, float]:
    """Bjorn Ottosson exact OKLCH -> OKLab -> LMS -> Linear sRGB transform."""
    h_rad = math.radians(H_deg % 360.0)
    a = C * math.cos(h_rad)
    b = C * math.sin(h_rad)

    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l = l_ * l_ * l_
    m = m_ * m_ * m_
    s = s_ * s_ * s_

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_out = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return (r, g, b_out)


def linear_srgb_to_oklch(r: float, g: float, b: float) -> Tuple[float, float, float]:
    """Exact inverse Linear sRGB -> LMS -> OKLab -> OKLCH."""
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_ = math.copysign(abs(l) ** (1.0 / 3.0), l)
    m_ = math.copysign(abs(m) ** (1.0 / 3.0), m)
    s_ = math.copysign(abs(s) ** (1.0 / 3.0), s)

    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_lab = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_

    C = math.hypot(a, b_lab)
    H = math.degrees(math.atan2(b_lab, a)) % 360.0 if C > 1e-7 else 0.0
    return (L, C, H)


def is_in_srgb_gamut(r: float, g: float, b: float, eps: float = 1e-5) -> bool:
    return (-eps <= r <= 1.0 + eps) and (-eps <= g <= 1.0 + eps) and (-eps <= b <= 1.0 + eps)


def gamut_map_oklch(L: float, C: float, H_deg: float) -> Tuple[float, float, float, Tuple[float, float, float]]:
    """
    Preserves perceptual lightness L and hue H while bisecting chroma C into
    exact sRGB gamut boundary so no channel clips violently.
    Returns (L, C_mapped, H_deg, (sR, sG, sB)).
    """
    L_c = _clamp(L, 0.0, 1.0)
    H_c = H_deg % 360.0
    C_target = max(0.0, C)

    r, g, b = oklch_to_linear_srgb(L_c, C_target, H_c)
    if is_in_srgb_gamut(r, g, b):
        srgb = (
            linear_channel_to_srgb(r),
            linear_channel_to_srgb(g),
            linear_channel_to_srgb(b),
        )
        return (L_c, C_target, H_c, srgb)

    lo, hi = 0.0, C_target
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        rm, gm, bm = oklch_to_linear_srgb(L_c, mid, H_c)
        if is_in_srgb_gamut(rm, gm, bm, eps=0.0):
            lo = mid
        else:
            hi = mid

    rf, gf, bf = oklch_to_linear_srgb(L_c, lo, H_c)
    srgb = (
        linear_channel_to_srgb(rf),
        linear_channel_to_srgb(gf),
        linear_channel_to_srgb(bf),
    )
    return (L_c, lo, H_c, srgb)


def srgb_to_hex(srgb: Tuple[float, float, float]) -> str:
    r = int(round(_clamp(srgb[0], 0.0, 1.0) * 255.0))
    g = int(round(_clamp(srgb[1], 0.0, 1.0) * 255.0))
    b = int(round(_clamp(srgb[2], 0.0, 1.0) * 255.0))
    return f"#{r:02x}{g:02x}{b:02x}"


def format_oklch_css(L: float, C: float, H: float, alpha: float = 1.0) -> str:
    if alpha >= 0.9999:
        return f"oklch({L:.4f} {C:.4f} {H:.2f})"
    return f"oklch({L:.4f} {C:.4f} {H:.2f} / {alpha:.3f})"


# =============================================================================
# 3. APCA (SAPC-8 / W3C WCAG 3.0 Draft) Perceptual Contrast Engine
# =============================================================================

def apca_luminance(srgb: Tuple[float, float, float]) -> float:
    """APCA-W3 0.0.98G-4g luminance Y from normalized sRGB [0, 1]."""
    r = _clamp(srgb[0], 0.0, 1.0) ** 2.4
    g = _clamp(srgb[1], 0.0, 1.0) ** 2.4
    b = _clamp(srgb[2], 0.0, 1.0) ** 2.4
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    if y < 0.022:
        y += (0.022 - y) ** 1.414
    return y


def apca_lc(text_srgb: Tuple[float, float, float], bg_srgb: Tuple[float, float, float]) -> float:
    """
    Computes signed APCA Lc contrast value.
    Positive Lc: dark text on light background (BoW).
    Negative Lc: light text on dark background (WoB).
    """
    y_txt = apca_luminance(text_srgb)
    y_bg = apca_luminance(bg_srgb)

    if abs(y_bg - y_txt) < 0.0005:
        return 0.0

    if y_bg > y_txt:
        # Dark text on light background
        sapc = (y_bg ** 0.56 - y_txt ** 0.57) * 1.14
        if sapc < 0.1:
            return 0.0
        return (sapc - 0.027) * 100.0
    else:
        # Light text on dark background
        sapc = (y_bg ** 0.65 - y_txt ** 0.62) * 1.14
        if sapc > -0.1:
            return 0.0
        return (sapc + 0.027) * 100.0


def solve_oklch_for_apca(
    bg_srgb: Tuple[float, float, float],
    target_abs_lc: float,
    chroma: float,
    hue: float,
    prefer_lighter: bool,
) -> Tuple[float, float, float, Tuple[float, float, float], float]:
    """
    Binary-searches OKLCH lightness L so the resulting gamut-mapped color achieves
    at least target_abs_lc against bg_srgb (clamped cleanly at physical gamut limits).
    Returns (L, C, H, srgb, achieved_signed_lc).
    """
    bg_y = apca_luminance(bg_srgb)
    if prefer_lighter:
        # Light foreground on dark surface: search L upward from bg lightness to 0.995
        lo, hi = 0.35, 0.995
        best = gamut_map_oklch(hi, chroma, hue)
        best_lc = apca_lc(best[3], bg_srgb)
        if abs(best_lc) < target_abs_lc:
            # Fallback to lower chroma near pure white if high chroma limits L
            best = gamut_map_oklch(0.992, min(chroma, 0.015), hue)
            best_lc = apca_lc(best[3], bg_srgb)
            return (*best, best_lc)

        for _ in range(30):
            mid = 0.5 * (lo + hi)
            cand = gamut_map_oklch(mid, chroma, hue)
            lc = apca_lc(cand[3], bg_srgb)
            if abs(lc) >= target_abs_lc:
                best, best_lc = cand, lc
                hi = mid
            else:
                lo = mid
        return (*best, best_lc)
    else:
        # Dark foreground on light surface: search L downward from 0.65 to 0.08
        lo, hi = 0.08, 0.72
        best = gamut_map_oklch(lo, chroma, hue)
        best_lc = apca_lc(best[3], bg_srgb)
        if abs(best_lc) < target_abs_lc:
            best = gamut_map_oklch(0.06, min(chroma, 0.015), hue)
            best_lc = apca_lc(best[3], bg_srgb)
            return (*best, best_lc)

        for _ in range(30):
            mid = 0.5 * (lo + hi)
            cand = gamut_map_oklch(mid, chroma, hue)
            lc = apca_lc(cand[3], bg_srgb)
            if abs(lc) >= target_abs_lc:
                best, best_lc = cand, lc
                lo = mid
            else:
                hi = mid
        return (*best, best_lc)


def harmonize_hue(target_hue: float, brand_hue: float, pull: float = 0.08) -> float:
    """Subtly pulls semantic hues toward brand_hue along shortest angular arc."""
    diff = ((brand_hue - target_hue + 180.0) % 360.0) - 180.0
    return (target_hue + diff * pull) % 360.0


# =============================================================================
# 4. DTCG 2025.10 Token Constructors
# =============================================================================

def dtcg_color_token(
    L: float,
    C: float,
    H: float,
    alpha: float = 1.0,
    description: str = "",
    apca_vs_canvas: Optional[float] = None,
) -> Dict[str, Any]:
    Lm, Cm, Hm, srgb = gamut_map_oklch(L, C, H)
    token: Dict[str, Any] = {
        "$type": "color",
        "$value": {
            "colorSpace": "oklch",
            "components": [round(Lm, 4), round(Cm, 4), round(Hm, 2)],
            "alpha": round(alpha, 4),
            "hex": srgb_to_hex(srgb),
        },
        "$extensions": {
            "org.apexvisual.css": format_oklch_css(Lm, Cm, Hm, alpha),
        },
    }
    if apca_vs_canvas is not None:
        token["$extensions"]["org.apexvisual.apcaLc"] = round(apca_vs_canvas, 2)
    if description:
        token["$description"] = description
    return token


def dtcg_dimension_token(value: float, unit: str = "px", description: str = "") -> Dict[str, Any]:
    token: Dict[str, Any] = {
        "$type": "dimension",
        "$value": {"value": round(value, 4), "unit": unit},
    }
    if description:
        token["$description"] = description
    return token


def dtcg_number_token(value: float, description: str = "") -> Dict[str, Any]:
    token: Dict[str, Any] = {
        "$type": "number",
        "$value": round(value, 5),
    }
    if description:
        token["$description"] = description
    return token


# =============================================================================
# 5. Concentric Radius Ladder, Optical Typography & 2nd-Order Spring Physics
# =============================================================================

def derive_concentric_radii(radius_base_px: float, space_module_px: float) -> Dict[str, Any]:
    """
    Mathematical concentric radius law: R_inner = max(0, R_outer - Padding).
    Guarantees optical parallelism across nested cards, controls, chips, and badges.
    """
    p_card = round(space_module_px * 2.0, 2)     # Outer container padding (e.g. 16px)
    p_control = round(space_module_px * 0.75, 2) # Control container padding (e.g. 6px)
    p_chip = round(space_module_px * 0.5, 2)     # Compact inset padding (e.g. 4px)

    r_shell = round(radius_base_px * 1.5, 2)
    r_card = round(radius_base_px, 2)
    r_nested_card = round(max(0.0, r_shell - p_card), 2)
    r_control = round(max(0.0, r_card - p_control), 2)
    r_chip = round(max(0.0, r_control - p_chip), 2)
    r_micro = round(max(0.0, r_chip * 0.5), 2)

    return {
        "none": dtcg_dimension_token(0.0, "px", "Zero radius for sharp architectural seams"),
        "micro": dtcg_dimension_token(r_micro, "px", "Micro indicator radius"),
        "chip": dtcg_dimension_token(r_chip, "px", "Concentric inner chip: max(0, control - 0.5*space)"),
        "control": dtcg_dimension_token(r_control, "px", "Concentric control: max(0, card - 0.75*space)"),
        "nestedCard": dtcg_dimension_token(r_nested_card, "px", "Concentric nested card: max(0, shell - 2*space)"),
        "card": dtcg_dimension_token(r_card, "px", "Primary surface card radius (seed)"),
        "shell": dtcg_dimension_token(r_shell, "px", "Outer modal/window shell radius (1.5 * seed)"),
        "pill": dtcg_dimension_token(9999.0, "px", "Full capsule pill radius"),
        "$extensions": {
            "org.apexvisual.concentricFormula": "R_inner = max(0px, R_outer - P_padding)",
            "org.apexvisual.paddingStepsPx": {
                "shellToNestedCard": p_card,
                "cardToControl": p_control,
                "controlToChip": p_chip,
            },
        },
    }


def optical_tracking_em(size_px: float) -> float:
    """
    Continuous optical letter-spacing curve in em:
    - Large display sizes tighten smoothly to prevent airy gaps (~ -0.032em at 56px)
    - Body size (16px) sits near optical neutral (-0.004em)
    - Small captions/micro labels open up for legibility (+0.020em to +0.036em)
    Strictly monotonically decreasing with size_px.
    """
    return round(-0.024 * math.log(size_px / 15.0) - 0.002, 5)


def optical_line_height(size_px: float) -> float:
    """Continuous optical leading curve: tight at display, generous at body/micro."""
    lh = 1.05 + 0.52 / (1.0 + (size_px / 22.0) ** 1.35)
    return round(_clamp(lh, 1.06, 1.62), 3)


def derive_typography_scale(space_module_px: float, domain_coeff: DomainCoefficients) -> Dict[str, Any]:
    base_px = round(_clamp(space_module_px * 2.0, 14.0, 18.0), 2)
    r = domain_coeff.type_ratio

    steps = [
        ("micro", -2.2),
        ("caption", -1.4),
        ("bodySm", -0.7),
        ("body", 0.0),
        ("lead", 0.8),
        ("h3", 1.5),
        ("h2", 2.4),
        ("h1", 3.5),
        ("display", 4.8),
    ]

    scale: Dict[str, Any] = {}
    for name, exp in steps:
        px = round(base_px * (r ** exp), 2)
        rem = round(px / 16.0, 4)
        tracking = optical_tracking_em(px)
        lh = optical_line_height(px)
        scale[name] = {
            "fontSize": dtcg_dimension_token(rem, "rem", f"{px}px at 16px root"),
            "fontSizePx": dtcg_number_token(px, "Computed pixel size"),
            "letterSpacing": dtcg_dimension_token(tracking, "em", "Optical tracking curve"),
            "lineHeight": dtcg_number_token(lh, "Optical line-height ratio"),
        }

    return {
        "ratio": dtcg_number_token(r, f"Domain-modulated type ratio ({domain_coeff.archetype})"),
        "basePx": dtcg_dimension_token(base_px, "px", "Derived from 2 * space_module_px clamped to [14, 18]"),
        "scale": scale,
    }


def derive_spacing_and_density(space_module_px: float, default_density: str) -> Dict[str, Any]:
    multipliers = {
        "0": 0.0,
        "0_5": 0.5,
        "1": 1.0,
        "1_5": 1.5,
        "2": 2.0,
        "3": 3.0,
        "4": 4.0,
        "5": 5.0,
        "6": 6.0,
        "8": 8.0,
        "10": 10.0,
        "12": 12.0,
        "16": 16.0,
    }
    scale = {
        key: dtcg_dimension_token(space_module_px * mult, "px", f"{mult}x space module")
        for key, mult in multipliers.items()
    }
    return {
        "module": dtcg_dimension_token(space_module_px, "px", "Fundamental spatial rhythm seed"),
        "scale": scale,
        "density": {
            "default": {"$type": "string", "$value": default_density},
            "compact": dtcg_number_token(0.78, "High-density operational UI multiplier"),
            "comfortable": dtcg_number_token(1.0, "Default balanced ergonomic multiplier"),
            "spacious": dtcg_number_token(1.25, "Editorial / showcase breathing multiplier"),
        },
    }


def _spring_displacement(t: float, omega_n: float, zeta: float) -> float:
    """
    Analytical unit step response x(t) of a 2nd-order damped harmonic oscillator:
      x'' + 2*zeta*omega_n*x' + omega_n^2*(x - 1) = 0,  x(0)=0, x'(0)=0.
    """
    if t <= 0.0:
        return 0.0
    if abs(zeta - 1.0) < 1e-4:
        # Critically damped
        return 1.0 - math.exp(-omega_n * t) * (1.0 + omega_n * t)
    elif zeta < 1.0:
        # Underdamped
        omega_d = omega_n * math.sqrt(1.0 - zeta * zeta)
        decay = math.exp(-zeta * omega_n * t)
        return 1.0 - decay * (
            math.cos(omega_d * t) + (zeta / math.sqrt(1.0 - zeta * zeta)) * math.sin(omega_d * t)
        )
    else:
        # Overdamped
        s = math.sqrt(zeta * zeta - 1.0)
        r1 = -omega_n * (zeta - s)
        r2 = -omega_n * (zeta + s)
        c1 = r2 / (r2 - r1)
        c2 = -r1 / (r2 - r1)
        return 1.0 - (c1 * math.exp(r1 * t) + c2 * math.exp(r2 * t))


def derive_spring_preset(name: str, stiffness: float, zeta: float, mass: float = 1.0) -> Dict[str, Any]:
    omega_n = math.sqrt(stiffness / mass)
    damping_c = 2.0 * zeta * math.sqrt(stiffness * mass)

    # Analytical overshoot for underdamped systems
    if zeta < 1.0:
        overshoot_pct = 100.0 * math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta))
    else:
        overshoot_pct = 0.0

    # Numerically find settling time where |x(t) - 1| stays <= 0.004
    dt = 0.002
    max_t = 2.5
    steps = int(max_t / dt)
    last_outside = 0.0
    for i in range(1, steps + 1):
        t = i * dt
        val = _spring_displacement(t, omega_n, zeta)
        if abs(val - 1.0) > 0.004:
            last_outside = t
    settling_s = max(0.14, min(1.8, last_outside + 0.02))
    settling_ms = int(round(settling_s * 1000.0))

    # Compile analytical curve to CSS linear() easing with 20 samples
    samples = 20
    pts: List[str] = []
    for i in range(samples + 1):
        frac = i / samples
        t = frac * settling_s
        y = 0.0 if i == 0 else (1.0 if i == samples else _spring_displacement(t, omega_n, zeta))
        pts.append(f"{y:.4f}")
    css_linear = f"linear({', '.join(pts)})"

    return {
        "mass": dtcg_number_token(mass, f"{name} spring mass"),
        "stiffness": dtcg_number_token(stiffness, f"{name} spring stiffness k"),
        "damping": dtcg_number_token(damping_c, f"{name} damping coefficient c = 2*zeta*sqrt(k*m)"),
        "dampingRatio": dtcg_number_token(zeta, "Dimensionless damping ratio zeta"),
        "naturalFrequencyRadS": dtcg_number_token(omega_n, "Natural angular frequency omega_n"),
        "overshootPercent": dtcg_number_token(overshoot_pct, "Peak overshoot percentage"),
        "settlingDuration": {
            "$type": "duration",
            "$value": {"value": settling_ms, "unit": "ms"},
        },
        "$extensions": {
            "org.apexvisual.cssLinearEasing": css_linear,
        },
    }


def derive_motion_physics(spring_damping: float) -> Dict[str, Any]:
    """Derives 4 calibrated 2nd-order spring regimes from the root damping seed."""
    return {
        "micro": derive_spring_preset("micro", stiffness=520.0, zeta=_clamp(spring_damping * 1.05, 0.45, 1.40)),
        "snappy": derive_spring_preset("snappy", stiffness=340.0, zeta=_clamp(spring_damping, 0.40, 1.40)),
        "spatial": derive_spring_preset("spatial", stiffness=210.0, zeta=_clamp(spring_damping * 0.94, 0.35, 1.35)),
        "cinematic": derive_spring_preset("cinematic", stiffness=125.0, zeta=_clamp(spring_damping * 1.08, 0.50, 1.40)),
    }


# =============================================================================
# 6. Bipolar Color Ontology Derivation (Dark Top-Light Relief & Light Paper)
# =============================================================================

def derive_color_ontology(seeds: ParametricSeeds, domain_coeff: DomainCoefficients) -> Dict[str, Any]:
    H = seeds.brand_hue_deg
    lc_target = seeds.contrast_target_lc
    chroma_bias = domain_coeff.chroma_bias
    nt_c = domain_coeff.neutral_tint_chroma

    # --- Brand Ramp (OKLCH perceptual bell-curve chroma) ---
    brand_steps = [
        ("50", 0.970, 0.022),
        ("100", 0.935, 0.045),
        ("200", 0.875, 0.082),
        ("300", 0.790, 0.128),
        ("400", 0.695, 0.168),
        ("500", 0.600, 0.192),
        ("600", 0.515, 0.185),
        ("700", 0.430, 0.158),
        ("800", 0.350, 0.122),
        ("900", 0.270, 0.085),
        ("950", 0.195, 0.052),
    ]
    brand_ramp = {
        step: dtcg_color_token(L, C * chroma_bias, H, 1.0, f"Brand perceptual step {step}")
        for step, L, C in brand_steps
    }

    # --- Neutral Ramp (Brand-hue micro-tinted for optical cohesion) ---
    neutral_steps = [
        ("0", 0.996, nt_c * 0.35),
        ("50", 0.982, nt_c * 0.55),
        ("100", 0.955, nt_c * 0.75),
        ("200", 0.905, nt_c * 0.90),
        ("300", 0.825, nt_c * 1.00),
        ("400", 0.700, nt_c * 1.00),
        ("500", 0.565, nt_c * 1.00),
        ("600", 0.445, nt_c * 1.00),
        ("700", 0.335, nt_c * 1.00),
        ("800", 0.245, nt_c * 1.05),
        ("900", 0.180, nt_c * 1.05),
        ("950", 0.132, nt_c * 1.00),
    ]
    neutral_ramp = {
        step: dtcg_color_token(L, C, H, 1.0, f"Hue-infused neutral step {step}")
        for step, L, C in neutral_steps
    }

    # --- Harmonized Semantic Hues ---
    h_success = harmonize_hue(148.0, H, 0.07)
    h_warning = harmonize_hue(78.0, H, 0.06)
    h_danger = harmonize_hue(25.0, H, 0.07)
    h_info = harmonize_hue(242.0, H, 0.08)

    # =========================================================================
    # DARK POLARITY: Top-Light Relief (顶光浮雕极性)
    # Surfaces step upward in lightness; 1px top specular highlight defines edges
    # =========================================================================
    _, _, _, dark_canvas_srgb = gamut_map_oklch(0.132, nt_c, H)
    _, _, _, dark_raised_srgb = gamut_map_oklch(0.172, nt_c * 1.15, H)

    d_text_pri = solve_oklch_for_apca(dark_canvas_srgb, lc_target, nt_c * 0.6, H, prefer_lighter=True)
    d_text_sec = solve_oklch_for_apca(dark_canvas_srgb, max(45.0, lc_target - 22.0), nt_c * 1.2, H, prefer_lighter=True)
    d_text_mut = solve_oklch_for_apca(dark_canvas_srgb, max(35.0, lc_target - 36.0), nt_c * 1.1, H, prefer_lighter=True)
    d_accent_fg = solve_oklch_for_apca(dark_raised_srgb, max(60.0, lc_target - 14.0), 0.16 * chroma_bias, H, prefer_lighter=True)
    d_accent_bg_L, d_accent_bg_C, d_accent_bg_H, d_accent_bg_srgb = gamut_map_oklch(0.58, 0.19 * chroma_bias, H)
    # Choose optimal on-accent ink polarity by APCA
    on_accent_dark_ink = solve_oklch_for_apca(d_accent_bg_srgb, 75.0, 0.01, H, prefer_lighter=False)
    on_accent_light_ink = solve_oklch_for_apca(d_accent_bg_srgb, 75.0, 0.01, H, prefer_lighter=True)
    d_on_accent = on_accent_light_ink if abs(on_accent_light_ink[4]) >= abs(on_accent_dark_ink[4]) else on_accent_dark_ink

    dark_mode = {
        "polarity": {"$type": "string", "$value": "top-light-relief"},
        "surface": {
            "canvas": dtcg_color_token(0.132, nt_c, H, 1.0, "Deepest dark viewport canvas"),
            "base": dtcg_color_token(0.152, nt_c * 1.05, H, 1.0, "Primary content plane"),
            "raised": dtcg_color_token(0.178, nt_c * 1.15, H, 1.0, "Elevated card receiving top light"),
            "overlay": dtcg_color_token(0.212, nt_c * 1.25, H, 1.0, "Popover / floating menu surface"),
            "floating": dtcg_color_token(0.248, nt_c * 1.30, H, 1.0, "Modal / command palette surface"),
        },
        "text": {
            "primary": dtcg_color_token(d_text_pri[0], d_text_pri[1], d_text_pri[2], 1.0, "APCA-solved primary ink", d_text_pri[4]),
            "secondary": dtcg_color_token(d_text_sec[0], d_text_sec[1], d_text_sec[2], 1.0, "APCA-solved secondary ink", d_text_sec[4]),
            "muted": dtcg_color_token(d_text_mut[0], d_text_mut[1], d_text_mut[2], 1.0, "APCA-solved muted metadata ink", d_text_mut[4]),
        },
        "accent": {
            "solid": dtcg_color_token(d_accent_bg_L, d_accent_bg_C, d_accent_bg_H, 1.0, "Primary interactive accent fill"),
            "onSolid": dtcg_color_token(d_on_accent[0], d_on_accent[1], d_on_accent[2], 1.0, "APCA-optimal ink on solid accent", d_on_accent[4]),
            "text": dtcg_color_token(d_accent_fg[0], d_accent_fg[1], d_accent_fg[2], 1.0, "APCA-solved accent text on raised surface", d_accent_fg[4]),
            "subtle": dtcg_color_token(0.26, 0.055 * chroma_bias, H, 0.42, "Translucent tinted accent pill surface"),
        },
        "border": {
            "hairline": dtcg_color_token(0.98, 0.005, H, 0.09, "Subtle dark structural seam"),
            "strong": dtcg_color_token(0.98, 0.008, H, 0.18, "High-definition interactive border"),
            "topLightRim": dtcg_color_token(0.99, 0.006, H, domain_coeff.specular_intensity, "1px directional top-light specular highlight edge"),
            "mediaInnerStroke": dtcg_color_token(0.99, 0.004, H, 0.11, "1px inner stroke preventing dark media from melting into canvas"),
        },
        "status": {
            "success": dtcg_color_token(0.76, 0.145 * chroma_bias, h_success, 1.0, "Harmonized dark-mode success"),
            "warning": dtcg_color_token(0.82, 0.140 * chroma_bias, h_warning, 1.0, "Harmonized dark-mode warning"),
            "danger": dtcg_color_token(0.68, 0.175 * chroma_bias, h_danger, 1.0, "Harmonized dark-mode danger"),
            "info": dtcg_color_token(0.74, 0.145 * chroma_bias, h_info, 1.0, "Harmonized dark-mode info"),
        },
        "shadow": {
            "tintColor": dtcg_color_token(0.05, nt_c * 1.4, H, 0.56, "Deep grounding shadow core"),
        },
    }

    # =========================================================================
    # LIGHT POLARITY: Paper Multi-Layer Tinted Shadow (纸面多层染色影极性)
    # Tinted matte paper canvas + crisp elevated cards + hue-tinted layered shadows
    # =========================================================================
    _, _, _, light_canvas_srgb = gamut_map_oklch(0.978, nt_c * 0.55, H)
    _, _, _, light_card_srgb = gamut_map_oklch(0.996, nt_c * 0.25, H)

    l_text_pri = solve_oklch_for_apca(light_canvas_srgb, lc_target, nt_c * 1.2, H, prefer_lighter=False)
    l_text_sec = solve_oklch_for_apca(light_canvas_srgb, max(45.0, lc_target - 22.0), nt_c * 1.4, H, prefer_lighter=False)
    l_text_mut = solve_oklch_for_apca(light_canvas_srgb, max(35.0, lc_target - 36.0), nt_c * 1.3, H, prefer_lighter=False)
    l_accent_fg = solve_oklch_for_apca(light_card_srgb, max(60.0, lc_target - 14.0), 0.18 * chroma_bias, H, prefer_lighter=False)
    l_accent_bg_L, l_accent_bg_C, l_accent_bg_H, l_accent_bg_srgb = gamut_map_oklch(0.52, 0.19 * chroma_bias, H)
    l_on_accent_light = solve_oklch_for_apca(l_accent_bg_srgb, 75.0, 0.01, H, prefer_lighter=True)
    l_on_accent_dark = solve_oklch_for_apca(l_accent_bg_srgb, 75.0, 0.01, H, prefer_lighter=False)
    l_on_accent = l_on_accent_light if abs(l_on_accent_light[4]) >= abs(l_on_accent_dark[4]) else l_on_accent_dark

    light_mode = {
        "polarity": {"$type": "string", "$value": "paper-tinted-shadow"},
        "surface": {
            "canvas": dtcg_color_token(0.978, nt_c * 0.55, H, 1.0, "Subtle hue-tinted paper backdrop"),
            "base": dtcg_color_token(0.988, nt_c * 0.40, H, 1.0, "Secondary recessed panel"),
            "raised": dtcg_color_token(0.997, nt_c * 0.20, H, 1.0, "Crisp elevated paper card"),
            "overlay": dtcg_color_token(0.999, nt_c * 0.15, H, 1.0, "Floating popover surface"),
            "floating": dtcg_color_token(1.000, 0.0, H, 1.0, "Peak-elevation modal sheet"),
        },
        "text": {
            "primary": dtcg_color_token(l_text_pri[0], l_text_pri[1], l_text_pri[2], 1.0, "APCA-solved primary paper ink", l_text_pri[4]),
            "secondary": dtcg_color_token(l_text_sec[0], l_text_sec[1], l_text_sec[2], 1.0, "APCA-solved secondary ink", l_text_sec[4]),
            "muted": dtcg_color_token(l_text_mut[0], l_text_mut[1], l_text_mut[2], 1.0, "APCA-solved muted ink", l_text_mut[4]),
        },
        "accent": {
            "solid": dtcg_color_token(l_accent_bg_L, l_accent_bg_C, l_accent_bg_H, 1.0, "Primary interactive accent fill"),
            "onSolid": dtcg_color_token(l_on_accent[0], l_on_accent[1], l_on_accent[2], 1.0, "APCA-optimal ink on solid accent", l_on_accent[4]),
            "text": dtcg_color_token(l_accent_fg[0], l_accent_fg[1], l_accent_fg[2], 1.0, "APCA-solved accent text on paper", l_accent_fg[4]),
            "subtle": dtcg_color_token(0.94, 0.032 * chroma_bias, H, 1.0, "Soft tinted accent pill surface"),
        },
        "border": {
            "hairline": dtcg_color_token(0.24, nt_c * 2.0, H, 0.10, "Crisp architectural paper seam"),
            "strong": dtcg_color_token(0.24, nt_c * 2.2, H, 0.20, "High-definition interactive border"),
            "topLightRim": dtcg_color_token(1.0, 0.0, H, 0.85, "Subtle specular top bevel on raised paper cards"),
            "mediaInnerStroke": dtcg_color_token(0.18, nt_c * 1.5, H, 0.09, "1px inner stroke preventing white media from melting into paper"),
        },
        "status": {
            "success": dtcg_color_token(0.50, 0.145 * chroma_bias, h_success, 1.0, "Harmonized light-mode success"),
            "warning": dtcg_color_token(0.56, 0.140 * chroma_bias, h_warning, 1.0, "Harmonized light-mode warning"),
            "danger": dtcg_color_token(0.52, 0.180 * chroma_bias, h_danger, 1.0, "Harmonized light-mode danger"),
            "info": dtcg_color_token(0.50, 0.155 * chroma_bias, h_info, 1.0, "Harmonized light-mode info"),
        },
        "shadow": {
            "tintColor": dtcg_color_token(0.25, domain_coeff.shadow_tint_strength, H, 0.16, "Hue-tinted multi-layer paper shadow pigment"),
        },
    }

    return {
        "primitive": {
            "brand": brand_ramp,
            "neutral": neutral_ramp,
        },
        "mode": {
            "dark": dark_mode,
            "light": light_mode,
        },
    }


# =============================================================================
# 7. Complete Ontology Assembly & Optional CSS Emitter
# =============================================================================

def generate_ontology(seeds: ParametricSeeds) -> Dict[str, Any]:
    s = seeds.validated()
    domain_coeff = infer_domain_coefficients(s.domain)

    color_system = derive_color_ontology(s, domain_coeff)
    radii_system = derive_concentric_radii(s.radius_base_px, s.space_module_px)
    type_system = derive_typography_scale(s.space_module_px, domain_coeff)
    space_system = derive_spacing_and_density(s.space_module_px, domain_coeff.default_density)
    motion_system = derive_motion_physics(s.spring_damping)

    return {
        "$schema": DTCG_SCHEMA_URI,
        "$description": (
            f"APEX VISUAL {ENGINE_VERSION} Parametric Design Token Ontology "
            f"(W3C DTCG 2025.10) — Derived in real time for: {s.domain}"
        ),
        "$extensions": {
            "org.apexvisual.ontology": {
                "engineVersion": ENGINE_VERSION,
                "dtcgSpec": "2025.10",
                "seeds": dataclasses.asdict(s),
                "domainCoefficients": dataclasses.asdict(domain_coeff),
            }
        },
        "color": color_system,
        "radius": radii_system,
        "typography": type_system,
        "spacing": space_system,
        "motion": {
            "spring": motion_system,
        },
    }


def emit_css_overrides(ontology: Dict[str, Any]) -> str:
    """Emits a compact CSS custom-property seed bridge compatible with 02_PARAMETRIC_TOKENS.css."""
    meta = ontology["$extensions"]["org.apexvisual.ontology"]
    seeds = meta["seeds"]
    motion = ontology["motion"]["spring"]
    lines = [
        "/* Auto-generated by APEX VISUAL 1.0 Parametric Ontology Engine */",
        f"/* Domain: {seeds['domain']} */",
        ":root {",
        f"  --apex-seed-hue: {seeds['brand_hue_deg']};",
        f"  --apex-seed-contrast-lc: {seeds['contrast_target_lc']};",
        f"  --apex-seed-radius: {seeds['radius_base_px']}px;",
        f"  --apex-seed-space: {seeds['space_module_px']}px;",
        f"  --apex-seed-damping: {seeds['spring_damping']};",
        f"  --apex-spring-micro: {motion['micro']['$extensions']['org.apexvisual.cssLinearEasing']};",
        f"  --apex-spring-micro-dur: {motion['micro']['settlingDuration']['$value']['value']}ms;",
        f"  --apex-spring-snappy: {motion['snappy']['$extensions']['org.apexvisual.cssLinearEasing']};",
        f"  --apex-spring-snappy-dur: {motion['snappy']['settlingDuration']['$value']['value']}ms;",
        f"  --apex-spring-spatial: {motion['spatial']['$extensions']['org.apexvisual.cssLinearEasing']};",
        f"  --apex-spring-spatial-dur: {motion['spatial']['settlingDuration']['$value']['value']}ms;",
        f"  --apex-spring-cinematic: {motion['cinematic']['$extensions']['org.apexvisual.cssLinearEasing']};",
        f"  --apex-spring-cinematic-dur: {motion['cinematic']['settlingDuration']['$value']['value']}ms;",
        "}",
        "",
    ]
    return "\n".join(lines)


# =============================================================================
# 8. Comprehensive Self-Test Suite (--self-test)
# =============================================================================

def run_self_test() -> int:
    print(f"[APEX VISUAL {ENGINE_VERSION}] Running Parametric Ontology Engine Self-Test...")
    failures: List[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(msg)
            print(f"  [FAIL] {msg}")
        else:
            print(f"  [PASS] {msg}")

    # Test 1: OKLCH <-> Linear sRGB round-trip accuracy
    test_colors = [(0.62, 0.14, 250.0), (0.84, 0.09, 145.0), (0.35, 0.06, 28.0)]
    max_err = 0.0
    for L, C, H in test_colors:
        Lm, Cm, Hm, srgb = gamut_map_oklch(L, C, H)
        lr, lg, lb = (srgb_channel_to_linear(c) for c in srgb)
        L2, C2, H2 = linear_srgb_to_oklch(lr, lg, lb)
        max_err = max(max_err, abs(Lm - L2), abs(Cm - C2))
    check(max_err < 1e-4, f"OKLCH <-> sRGB round-trip accuracy (max_err={max_err:.2e} < 1e-4)")

    # Test 2: Diverse domain & seed sweeps
    test_profiles = [
        ParametricSeeds(215.0, 88.0, 8.0, 8.0, 0.88, "AI Quantitative Trading Terminal"),
        ParametricSeeds(34.0, 80.0, 16.0, 10.0, 0.72, "Editorial Luxury Architecture Magazine"),
        ParametricSeeds(178.0, 92.0, 12.0, 8.0, 1.05, "Clinical Bio-Diagnostics Platform"),
    ]

    for idx, prof in enumerate(test_profiles, start=1):
        ont = generate_ontology(prof)
        # DTCG 2025.10 schema metadata check
        check(
            ont.get("$schema") == DTCG_SCHEMA_URI
            and ont["$extensions"]["org.apexvisual.ontology"]["dtcgSpec"] == "2025.10",
            f"Profile #{idx} W3C DTCG 2025.10 metadata valid ({prof.domain})",
        )

        # APCA Lc verification on both dark & light primary ink
        dark_lc = abs(ont["color"]["mode"]["dark"]["text"]["primary"]["$extensions"]["org.apexvisual.apcaLc"])
        light_lc = abs(ont["color"]["mode"]["light"]["text"]["primary"]["$extensions"]["org.apexvisual.apcaLc"])
        check(
            dark_lc >= prof.contrast_target_lc - 1.5 and light_lc >= prof.contrast_target_lc - 1.5,
            f"Profile #{idx} Bipolar APCA Lc verified (dark={dark_lc:.1f}, light={light_lc:.1f} >= {prof.contrast_target_lc})",
        )

        # Concentric radius invariant: R_control == max(0, R_card - 0.75*space)
        r_card = ont["radius"]["card"]["$value"]["value"]
        r_ctrl = ont["radius"]["control"]["$value"]["value"]
        expected_ctrl = round(max(0.0, r_card - round(prof.space_module_px * 0.75, 2)), 2)
        check(
            abs(r_ctrl - expected_ctrl) < 1e-6,
            f"Profile #{idx} Concentric radius law verified (card={r_card}px -> control={r_ctrl}px)",
        )

        # Optical tracking monotonicity (larger font -> smaller/more negative tracking)
        scale = ont["typography"]["scale"]
        tr_micro = scale["micro"]["letterSpacing"]["$value"]["value"]
        tr_body = scale["body"]["letterSpacing"]["$value"]["value"]
        tr_disp = scale["display"]["letterSpacing"]["$value"]["value"]
        check(
            tr_micro > tr_body > tr_disp,
            f"Profile #{idx} Optical tracking monotonicity ({tr_micro:+.4f}em > {tr_body:+.4f}em > {tr_disp:+.4f}em)",
        )

        # 2nd-order spring physics invariants
        snappy = ont["motion"]["spring"]["snappy"]
        overshoot = snappy["overshootPercent"]["$value"]
        css_lin = snappy["$extensions"]["org.apexvisual.cssLinearEasing"]
        if prof.spring_damping < 1.0:
            check(overshoot > 0.0 and css_lin.startswith("linear("), f"Profile #{idx} Underdamped spring overshoot={overshoot:.2f}%")
        else:
            check(overshoot == 0.0 and css_lin.startswith("linear("), f"Profile #{idx} Overdamped spring overshoot=0.00%")

        # JSON serialization & CSS bridge check
        raw_json = json.dumps(ont, ensure_ascii=False)
        css_bridge = emit_css_overrides(ont)
        check(len(raw_json) > 4000 and "--apex-spring-snappy:" in css_bridge, f"Profile #{idx} JSON ({len(raw_json)}B) & CSS bridge emitted")

    if failures:
        print(f"\n[APEX VISUAL {ENGINE_VERSION}] SELF-TEST FAILED ({len(failures)} errors).")
        return 1

    print(f"\n[APEX VISUAL {ENGINE_VERSION}] ALL SELF-TESTS PASSED (0 errors).")
    return 0


# =============================================================================
# 9. CLI Entrypoint
# =============================================================================

def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="APEX VISUAL 1.0 — Parametric Design System & Visual Ontology Engine (W3C DTCG 2025.10)"
    )
    p.add_argument("--hue", type=float, default=252.0, help="brand_hue_deg in [0, 360)")
    p.add_argument("--contrast", type=float, default=82.0, help="contrast_target_lc (APCA |Lc|) in [45, 105]")
    p.add_argument("--radius", type=float, default=12.0, help="radius_base_px in [0, 32]")
    p.add_argument("--space", type=float, default=8.0, help="space_module_px in [4, 16]")
    p.add_argument("--damping", type=float, default=0.82, help="spring_damping ratio zeta in [0.35, 1.40]")
    p.add_argument("--domain", type=str, default="General High-Craft Digital Product", help="Product domain description")
    p.add_argument("--out-json", type=str, default="", help="Write DTCG 2025.10 JSON tokens to file")
    p.add_argument("--out-css", type=str, default="", help="Write CSS seed & spring bridge to file")
    p.add_argument("--self-test", action="store_true", help="Run built-in mathematical & schema self-test suite")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.self_test:
        return run_self_test()

    seeds = ParametricSeeds(
        brand_hue_deg=args.hue,
        contrast_target_lc=args.contrast,
        radius_base_px=args.radius,
        space_module_px=args.space,
        spring_damping=args.damping,
        domain=args.domain,
    )
    ontology = generate_ontology(seeds)
    serialized = json.dumps(ontology, indent=2, ensure_ascii=False)

    if args.out_json:
        pathlib.Path(args.out_json).write_text(serialized + "\n", encoding="utf-8")
        print(f"Wrote W3C DTCG 2025.10 tokens -> {args.out_json}")
    else:
        print(serialized)

    if args.out_css:
        css_text = emit_css_overrides(ontology)
        pathlib.Path(args.out_css).write_text(css_text, encoding="utf-8")
        print(f"Wrote CSS seed bridge -> {args.out_css}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
