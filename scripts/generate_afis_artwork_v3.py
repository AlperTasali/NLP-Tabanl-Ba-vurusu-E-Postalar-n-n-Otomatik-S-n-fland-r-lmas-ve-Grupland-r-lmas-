#!/usr/bin/env python3
"""TASNİF afiş saf vektör illüstrasyon üreticisi (v3.7).

Sadece Python stdlib ile iki saf inline SVG üretir:
  - portrait  : 1000x1414 (full-bleed A2)
  - landscape : 1200x840  (klasik düzen yatay sanat bandı)

v3.7 Temel Mimarisi:
  - Altın oran (φ = 1.61803398875) radyal ve şerit modül sistemi (R0 = 160)
  - 360° çift eksen (yatay + dikey) ayna simetrik 16 sektörlü gül pencere + simetrik badem göz
  - Faz kilitli 32 loblu (cos 32θ) çift eksen simetrik op-art dalga halkaları
  - Sol üstte dış köşede kaotik (savruk dönüşler, yanal salınım, kısmi örtüşme, kırmızı/halftone
    hayalet zarflar, kırık ECG zigzaglar, ikili hız çizgileri ve konstrüktivist kırıklar), göze
    yaklaştıkça 3 yakınsayan hüzmede sıkışıp düzene giren kontrollü giriş hunisi
  - Sağ altta TEK ortak merkez çizgisi + TEK ortak kesit kırılım hattı + SERT 3B yelpaze (fan-out):
    göz kenarından ortak kırılım hattına kadar yan yana paralel gelen 9 palindrom bant,
    kırılım hattında keskin katlanma düzlemi (crease highlight + hemen ardından başlayan risograf
    tram/gölge düzlemi) ile merkez bant (i=4) köşeye düz, sağ grup keskin yataya, sol grup
    keskin dike/sola açılarak kâğıttan izleyiciye fırlayan 3B derinlik üretir (bant/gutter = φ).

Çıktılar:
  docs/afis/afis-artwork-v2-portrait.svg
  docs/afis/afis-artwork-v2-landscape.svg
"""
import math
from pathlib import Path

PAPER = "#F4F0E6"
INK = "#171410"
RED = "#D92B1F"
GOLD = "#E0A800"
NAVY = "#16233F"

PHI = (1.0 + math.sqrt(5.0)) / 2.0  # 1.61803398875

# Altın oran radyal kademeleri (R0 = 160 tabanlı)
R0 = 160.0
R_PUPIL = R0 / (PHI ** 3)           # 37.77
R_IRIS = R0 / (PHI ** 1.5)          # 77.74
R_EYE_H = R_IRIS * (PHI ** 0.25)    # 87.68
R_ROSE_MID = R_EYE_H + (R0 - R_EYE_H) / (PHI ** 2)  # 115.32 -> (160-115.32)/(115.32-87.68) = φ
R_ROSE_RING = R0 * (PHI ** 0.27)    # 182.16
R_ROSE_OUT = R0 * (PHI ** 0.40)     # 193.92
R_WAVE_IN = R0 * (PHI ** 0.5)       # 203.52
R_WAVE_OUT = R0 * (PHI ** 1.6)      # 345.49
R_HALO_MAX = R0 * (PHI ** 2.0)      # 418.89

# 9 bantlı palindrom şerit sistemi (ortalama bant genişliği / gutter = φ)
RIBBON_GUTTER = 1.0 / PHI           # 0.618034
RIBBON_WEIGHTS = [0.88, 0.96, 1.02, 1.08, 1.12, 1.08, 1.02, 0.96, 0.88]  # ort = 1.000
RIBBON_PALETTE = [
    (INK, None),
    (RED, "ht-ink-soft"),
    (GOLD, "ht-ink-med"),
    (NAVY, "ht-paper-soft"),
    (RED, "ht-ink-soft"),
    (NAVY, "ht-paper-soft"),
    (GOLD, "ht-ink-med"),
    (RED, "ht-ink-soft"),
    (INK, None),
]

# Deterministik sol-üst huni kaos tablosu: (d_ang_deg, d_dist_frac, d_rot_deg, scale_mul)
# Dış köşede (di=0..2) savruk dönüş, yanal salınım ve kısmi örtüşme; göze yaklaştıkça (di=4..5) sönümlenir.
ENV_CHAOS = {
    (0, 0): (-3.8, -0.04, -18.0, 1.08),
    (0, 1): (+5.4, +0.06, +16.5, 0.92),
    (0, 2): (-4.6, -0.05, -14.0, 1.11),
    (0, 3): (+3.6, +0.04, +11.5, 0.94),
    (0, 4): (-2.2, -0.02, -7.5, 1.03),
    (0, 5): (+1.0, +0.01, +4.0, 0.98),
    (1, 0): (+4.8, +0.05, +21.0, 1.06),
    (1, 1): (-6.2, -0.06, -19.5, 0.91),
    (1, 2): (+5.2, +0.07, +15.0, 1.09),
    (1, 3): (-3.8, -0.04, -12.0, 0.95),
    (1, 4): (+2.4, +0.02, +7.0, 1.04),
    (1, 5): (-1.2, -0.01, -4.5, 0.98),
    (2, 0): (+3.2, -0.05, -22.0, 1.05),
    (2, 1): (-5.8, +0.07, +18.0, 0.93),
    (2, 2): (+4.4, -0.05, -15.5, 1.12),
    (2, 3): (-3.4, +0.04, +10.5, 0.93),
    (2, 4): (+2.0, -0.02, -6.5, 1.03),
    (2, 5): (-1.0, +0.01, +4.0, 0.99),
}


# v3.8 Merkez Renk & Odak temaları — geometri, dizgi ve QR kilitli; yalnızca merkez renkleri değişir.
THEMES = {
    "v37_original": {
        "label": "Referans v3.7",
        "funnel_mono": False,
        "wave_fill_color": GOLD,
        "wave_fill_pattern": None,
        "wave_fill_pattern_opacity": 0.0,
        "wave_fill_extra_pattern": "ht-ink-med",
        "wave_fill_extra_opacity": 0.28,
        "wave_navy": NAVY,
        "wave_red": RED,
        "rose_keystone": {0: NAVY, 1: GOLD, 2: NAVY, 3: PAPER, 4: GOLD},
        "rose_petal": {0: PAPER, 1: PAPER, 2: RED, 3: GOLD, 4: RED},
        "rose_inter": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med"},
        "iris_mode": "split",
    },
    "v1": {
        "label": "V1 · Dönüşüm Merceği",
        "funnel_mono": False,
        "funnel_restrict": True,
        "rose_keystone_opacity": 0.38,
        "iris_fiber_opacity": 1.0,
        "iris_pupil_stroke": 2.6,
        "wave_fill_color": PAPER,
        "wave_fill_pattern": "ht-ink-soft",
        "wave_fill_pattern_opacity": 0.58,
        "wave_fill_extra_pattern": None,
        "wave_fill_extra_opacity": 0.0,
        "wave_navy": None,
        "wave_red": None,
        "rose_keystone": {0: "ht-ink-med", 1: "ht-ink-soft", 2: "ht-ink-med", 3: PAPER, 4: "ht-ink-soft"},
        "rose_petal": {0: PAPER, 1: "ht-ink-soft", 2: PAPER, 3: "ht-ink-soft", 4: PAPER},
        "rose_inter": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med"},
        "iris_mode": "split",
    },
    "v2": {
        "label": "V2 · Bauhaus Kırmızı Odak",
        "funnel_mono": False,
        "wave_fill_color": None,
        "wave_fill_pattern": None,
        "wave_fill_pattern_opacity": 0.0,
        "wave_fill_extra_pattern": None,
        "wave_fill_extra_opacity": 0.0,
        "wave_navy": None,
        "wave_red": None,
        "rose_keystone": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med", 4: "ht-ink-dense"},
        "rose_petal": {0: PAPER, 1: PAPER, 2: "ht-ink-med", 3: "ht-ink-soft", 4: "ht-ink-med"},
        "rose_inter": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med"},
        "iris_mode": "red",
    },
    "v3": {
        "label": "V3 · Soğuk Analitik Göz",
        "funnel_mono": False,
        "iris_fiber_opacity": 1.0,
        "iris_pupil_stroke": 2.6,
        "wave_fill_color": None,
        "wave_fill_pattern": None,
        "wave_fill_pattern_opacity": 0.0,
        "wave_fill_extra_pattern": None,
        "wave_fill_extra_opacity": 0.0,
        "wave_navy": None,
        "wave_red": None,
        "rose_keystone": {0: "ht-ink-dense", 1: PAPER, 2: "ht-ink-med", 3: PAPER, 4: "ht-ink-soft"},
        "rose_petal": {0: PAPER, 1: "ht-ink-soft", 2: PAPER, 3: "ht-ink-med", 4: PAPER},
        "rose_inter": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med"},
        "iris_mode": "navy",
    },
    "v4": {
        "label": "V4 · Kısılmış Çekirdek",
        "funnel_mono": False,
        "wave_fill_color": None,
        "wave_fill_pattern": None,
        "wave_fill_pattern_opacity": 0.0,
        "wave_fill_extra_pattern": None,
        "wave_fill_extra_opacity": 0.0,
        "wave_navy": None,
        "wave_red": None,
        "rose_keystone": {0: NAVY, 1: PAPER, 2: NAVY, 3: PAPER, 4: NAVY},
        "rose_petal": {0: PAPER, 1: PAPER, 2: "ht-ink-soft", 3: PAPER, 4: PAPER},
        "rose_inter": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med"},
        "iris_mode": "split",
    },
    "v5": {
        "label": "V5 · Saf Prizma",
        "funnel_mono": True,
        "wave_fill_color": None,
        "wave_fill_pattern": None,
        "wave_fill_pattern_opacity": 0.0,
        "wave_fill_extra_pattern": None,
        "wave_fill_extra_opacity": 0.0,
        "wave_navy": None,
        "wave_red": None,
        "rose_keystone": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med", 4: "ht-ink-dense"},
        "rose_petal": {0: PAPER, 1: PAPER, 2: "ht-ink-med", 3: "ht-ink-soft", 4: "ht-ink-med"},
        "rose_inter": {0: PAPER, 1: "ht-ink-dense", 2: PAPER, 3: "ht-ink-med"},
        "iris_mode": "navy",
    },
}


def f(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s or "0"


def pol(cx, cy, r, a):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def polar_deg(cx, cy, r, deg):
    return pol(cx, cy, r, math.radians(deg))


def eye_path(cx, cy, halfW=R0, halfH=R_EYE_H):
    """Yatay ve dikey eksende tam simetrik Vesica Piscis badem göz eğrisi."""
    lx, rx = cx - halfW, cx + halfW
    kx = halfW * 0.44
    ky = halfH * (4.0 / 3.0)
    return (
        f"M {f(lx)} {f(cy)} "
        f"C {f(cx - kx)} {f(cy - ky)} {f(cx + kx)} {f(cy - ky)} {f(rx)} {f(cy)} "
        f"C {f(cx + kx)} {f(cy + ky)} {f(cx - kx)} {f(cy + ky)} {f(lx)} {f(cy)} Z"
    )


def wave_path(cx, cy, radius, amp=9.2, N=32, samples=640):
    """cos(32θ) tabanlı çift eksen ayna simetrik, faz kilitli dalga halkası."""
    pts = []
    for i in range(samples):
        a = 2.0 * math.pi * i / samples
        r = radius + amp * math.cos(N * a)
        pts.append(pol(cx, cy, r, a))
    return "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in pts) + " Z"


def wave_arc_path(cx, cy, radius, amp, deg0, deg1, N=32, samples=120):
    pts = []
    for i in range(samples + 1):
        deg = deg0 + (deg1 - deg0) * i / samples
        a = math.radians(deg)
        t = i / samples
        env = math.sin(math.pi * t)
        r = radius + amp * env * math.cos(N * a)
        pts.append(pol(cx, cy, r, a))
    return "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in pts)


def zigzag_d(x0, y0, x1, y1, segs, amp, pulse=False):
    """Keskin konstrüktivist zigzag; pulse=True ile ECG/sinyal patlama zarfı üretir."""
    pts = []
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    for i in range(segs + 1):
        t = i / segs
        if 0 < i < segs:
            gain = (0.45 + 1.15 * (math.sin(math.pi * t) ** 1.4)) if pulse else 1.0
            off = (1 if i % 2 else -1) * amp * gain
        else:
            off = 0.0
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    return "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in pts)


def funnel_polygon(vx, vy, deg0, deg1, R=1800.0):
    """Huni ekseni etrafında tam simetrik kesim poligonu."""
    p0 = polar_deg(vx, vy, R, deg0)
    pm = polar_deg(vx, vy, R * 1.35, 0.5 * (deg0 + deg1))
    p1 = polar_deg(vx, vy, R, deg1)
    return f"{f(vx)},{f(vy)} {f(p0[0])},{f(p0[1])} {f(pm[0])},{f(pm[1])} {f(p1[0])},{f(p1[1])}"


def compute_fan_bundle(c):
    """Ortak merkez çizgisi + ortak kesit kırılım hattı + SERT 3B yelpaze (fan-out) açılımı.

    Matematiksel Model (v3.6):
      1. Kırılım öncesi (P0 -> PK):
         9 bant göz kenarından ortak kırılım merkezine (PK) kadar tek demet halinde
         d_in = (cos th_in, sin th_in) ekseni boyunca yan yana paralel ilerler;
         kesit ölçeği s0 -> sK ile perspektifte büyür.
      2. Ortak kesit kırılım hattı:
         Tüm 9 bandın kırılım noktaları K(e) = PK + (e * sK) * n_in doğrusu (n_in ⊥ d_in)
         üzerinde yer alır; bağımsız dirsek yoktur.
      3. Sert kırılım sonrası yelpaze (fan-out) ve iki düzlemli 3B katlanma:
         Her normalize kenar ofseti e ∈ [-half_u, +half_u] için çıkış açısı:
             alpha(e) = th_center - beta * e   (beta > 0)
         - Merkez bant (i=4, e_mid=0): doğrudan (W, H) sağ alt köşeye düz gider.
         - Üst/sağ bantlar (i=0..3, e>0): kademeli olarak keskin sağa/yataya döner.
         - Alt/sol bantlar (i=5..8, e<0): kademeli olarak keskin alta/dike (ve sola) döner.
         - alpha(e) kesin monoton azalan olduğundan bantlar asla kesişmez, sıralı kalır ve
           bant/gutter = φ oranını uçlara kadar korur.
         - Her bant için tam poligonun (poly) yanı sıra tam kırılım çizgisinden başlayan
           fan düzlemi poligonu (fan_poly), katlanma gölge şeridi (crease_poly) ve kırılım
           sırt çizgisi (crease_line) ayrı üretilir.
    """
    W, H, CX, CY, s = c["W"], c["H"], c["CX"], c["CY"], c["s"]
    th_in = math.radians(c["rib_ang_in"])
    th_center = c["rib_ang_center"]
    beta = c["rib_fan_beta"]  # derece / normalize birim e

    d_in = (math.cos(th_in), math.sin(th_in))
    n_in = (math.sin(th_in), -math.cos(th_in))  # gidişin soluna (üst-sağa) bakan birim normal

    start_l = c["rib_start_l"] * s
    shift_n = c["rib_shift_n"] * s
    P0 = (
        CX + d_in[0] * start_l + n_in[0] * shift_n,
        CY + d_in[1] * start_l + n_in[1] * shift_n,
    )
    L1 = c["rib_L1"]
    PK = (P0[0] + d_in[0] * L1, P0[1] + d_in[1] * L1)

    s0 = c["rib_s0"] * s
    sK = c["rib_sK"] * s
    far = max(W, H) * 1.45

    total_u = sum(RIBBON_WEIGHTS) + (len(RIBBON_WEIGHTS) - 1) * RIBBON_GUTTER
    half_u = total_u * 0.5

    def edge_pts(e, ang_override=None):
        """e ofsetli kenarın başlangıç (A), ortak kırılım (K), dış uç (E) ve birim yönü (u)."""
        A = (P0[0] + n_in[0] * (e * s0), P0[1] + n_in[1] * (e * s0))
        K = (PK[0] + n_in[0] * (e * sK), PK[1] + n_in[1] * (e * sK))
        ang_deg = (th_center - beta * e) if ang_override is None else ang_override
        ang = math.radians(ang_deg)
        u = (math.cos(ang), math.sin(ang))
        E = (K[0] + u[0] * far, K[1] + u[1] * far)
        return A, K, E, u

    def make_poly(eL, eR, sh=(0.0, 0.0), add_mid=False, angL=None, angR=None):
        AL, KL, EL, _ = edge_pts(eL, angL)
        AR, KR, ER, _ = edge_pts(eR, angR)
        sx, sy = sh
        pts = [
            AL,
            (KL[0] + sx * 0.55, KL[1] + sy * 0.55),
            (EL[0] + sx, EL[1] + sy),
        ]
        if add_mid:
            em = 0.5 * (eL + eR)
            _, KM, _, um = edge_pts(em)
            EM = (
                KM[0] + um[0] * (far * 1.35) + sx,
                KM[1] + um[1] * (far * 1.35) + sy,
            )
            pts.append(EM)
        pts.extend(
            [
                (ER[0] + sx, ER[1] + sy),
                (KR[0] + sx * 0.55, KR[1] + sy * 0.55),
                AR,
            ]
        )
        return " ".join(f"{f(x)},{f(y)}" for x, y in pts)

    cur = half_u
    crease_strip_len = 24.0 * s
    bands = []
    for i, (w_u, (col, hatch)) in enumerate(zip(RIBBON_WEIGHTS, RIBBON_PALETTE)):
        eL = cur
        eR = cur - w_u
        cur = eR - RIBBON_GUTTER
        e_mid = 0.5 * (eL + eR)
        _, KL, EL, uL = edge_pts(eL)
        _, KR, ER, uR = edge_pts(eR)
        CL = (KL[0] + uL[0] * crease_strip_len, KL[1] + uL[1] * crease_strip_len)
        CR = (KR[0] + uR[0] * crease_strip_len, KR[1] + uR[1] * crease_strip_len)
        bands.append(
            dict(
                i=i,
                color=col,
                hatch=hatch,
                theta_deg=th_center - beta * e_mid,
                poly=make_poly(eL, eR),
                fan_poly=" ".join(f"{f(x)},{f(y)}" for x, y in (KL, EL, ER, KR)),
                crease_poly=" ".join(f"{f(x)},{f(y)}" for x, y in (KL, CL, CR, KR)),
                crease_line=(KL, KR),
            )
        )

    # Dış kılıf açıları en dış bant kenarından yalnızca 1.2° ekstra perspektif açılır (QR/halo tam güvenli)
    outer_pad_u = RIBBON_GUTTER * 1.10
    ang_outer_top = (th_center - beta * half_u) - 1.2
    ang_outer_bot = (th_center + beta * half_u) + 1.2
    bed_poly = make_poly(
        half_u + outer_pad_u,
        -(half_u + outer_pad_u),
        add_mid=True,
        angL=ang_outer_top,
        angR=ang_outer_bot,
    )
    mask_poly = make_poly(
        half_u + outer_pad_u * 1.06,
        -(half_u + outer_pad_u * 1.06),
        add_mid=True,
        angL=ang_outer_top,
        angR=ang_outer_bot,
    )
    shadow_poly = make_poly(
        half_u + outer_pad_u * 0.25,
        -(half_u + outer_pad_u * 0.25),
        sh=(-5.5 * s, 10.5 * s),
        add_mid=True,
        angL=th_center - beta * half_u,
        angR=th_center + beta * half_u,
    )

    return dict(
        bands=bands,
        bed_poly=bed_poly,
        mask_poly=mask_poly,
        shadow_poly=shadow_poly,
        P0=P0,
        PK=PK,
    )


def defs(c, bundle):
    W, H, CX, CY, s = c["W"], c["H"], c["CX"], c["CY"], c["s"]
    PKX, PKY = bundle["PK"]
    return f'''  <defs>
    <!-- Halftone / stipple desenleri (yalnızca 5 marka rengi) -->
    <pattern id="ht-ink-dense" width="3.6" height="3.6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <circle cx="0.95" cy="0.95" r="0.98" fill="{INK}"/>
    </pattern>
    <pattern id="ht-ink-med" width="5.0" height="5.0" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <circle cx="1.25" cy="1.25" r="1.08" fill="{INK}"/>
    </pattern>
    <pattern id="ht-ink-soft" width="6.6" height="6.6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <circle cx="1.6" cy="1.6" r="1.08" fill="{INK}"/>
    </pattern>
    <pattern id="ht-paper-soft" width="5.2" height="5.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <circle cx="1.3" cy="1.3" r="0.96" fill="{PAPER}"/>
    </pattern>
    <pattern id="ht-ring" width="3.0" height="3.0" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">
      <circle cx="0.92" cy="0.92" r="0.86" fill="{INK}"/>
    </pattern>
    <pattern id="ht-red" width="4.2" height="4.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <circle cx="1.05" cy="1.05" r="1.0" fill="{RED}"/>
    </pattern>
    <pattern id="hatch-ink" width="5.4" height="5.4" patternUnits="userSpaceOnUse" patternTransform="rotate(48)">
      <line x1="0" y1="0" x2="0" y2="5.4" stroke="{INK}" stroke-width="1.4"/>
    </pattern>
    <pattern id="grain" width="26" height="26" patternUnits="userSpaceOnUse">
      <circle cx="3" cy="6" r="0.85" fill="{INK}" opacity="0.045"/>
      <circle cx="15" cy="4" r="0.65" fill="{INK}" opacity="0.04"/>
      <circle cx="10" cy="18" r="0.9" fill="{INK}" opacity="0.04"/>
      <circle cx="22" cy="14" r="0.7" fill="{RED}" opacity="0.032"/>
      <circle cx="5" cy="23" r="0.65" fill="{GOLD}" opacity="0.042"/>
      <circle cx="20" cy="24" r="0.6" fill="{NAVY}" opacity="0.035"/>
    </pattern>

    <!-- Kırpma maskeleri -->
    <clipPath id="canvas-clip"><rect x="0" y="0" width="{W}" height="{H}"/></clipPath>
    <clipPath id="rose-inner-clip"><circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R0 * s)}"/></clipPath>
    <clipPath id="iris-clip"><circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_IRIS * s)}"/></clipPath>

    <!-- İris sol sıcak kaos ışıması -->
    <linearGradient id="iris-warm" x1="0" y1="0.5" x2="1" y2="0.5">
      <stop offset="0" stop-color="{GOLD}"/>
      <stop offset="0.55" stop-color="{RED}"/>
      <stop offset="1" stop-color="{RED}"/>
    </linearGradient>

    <!-- Huni içi derinlik gradyanı: sol üstten göze doğru yoğunlaşan tram -->
    <linearGradient id="funnel-depth-grad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{f(CX)}" y2="{f(CY)}">
      <stop offset="0" stop-color="#fff" stop-opacity="0.14"/>
      <stop offset="0.58" stop-color="#fff" stop-opacity="0.54"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0.98"/>
    </linearGradient>
    <mask id="funnel-depth-mask">
      <rect x="0" y="0" width="{W}" height="{H}" fill="url(#funnel-depth-grad)"/>
    </mask>

    <!-- Yelpaze (fan-out) düzlemi tram gradyanı: iso-çizgiler tam kırılım hattına (PK) paralel, kırılımda anında basamak yapıp uçlara yoğunlaşır -->
    <linearGradient id="rib-fan-grad" gradientUnits="userSpaceOnUse" x1="{f(PKX)}" y1="{f(PKY)}" x2="{f(W)}" y2="{f(H)}">
      <stop offset="0.0" stop-color="#fff" stop-opacity="0.36"/>
      <stop offset="0.16" stop-color="#fff" stop-opacity="0.56"/>
      <stop offset="0.58" stop-color="#fff" stop-opacity="0.82"/>
      <stop offset="1.0" stop-color="#fff" stop-opacity="1.0"/>
    </linearGradient>
    <mask id="rib-fan-mask">
      <rect x="0" y="0" width="{W}" height="{H}" fill="url(#rib-fan-grad)"/>
    </mask>

    <!-- Çıkış şeritleri kâğıt üstü dökme gölge gradyanı: kırılım hattında keskinleşip dış uçlarda kâğıttan fırlatır -->
    <linearGradient id="rib-shadow-grad" gradientUnits="userSpaceOnUse" x1="{f(CX)}" y1="{f(CY)}" x2="{f(W)}" y2="{f(H)}">
      <stop offset="0.0" stop-color="#fff" stop-opacity="0.0"/>
      <stop offset="0.48" stop-color="#fff" stop-opacity="0.16"/>
      <stop offset="0.59" stop-color="#fff" stop-opacity="0.68"/>
      <stop offset="1.0" stop-color="#fff" stop-opacity="1.0"/>
    </linearGradient>
    <mask id="rib-shadow-mask">
      <rect x="0" y="0" width="{W}" height="{H}" fill="url(#rib-shadow-grad)"/>
    </mask>

    <!-- Göz altından çıkış gölgesi: gözü derinde tutar, şeritlerin kâğıttan yükselmesini vurgular -->
    <radialGradient id="rib-eye-shadow-grad" gradientUnits="userSpaceOnUse" cx="{f(CX)}" cy="{f(CY)}" r="{f(R_ROSE_OUT * s)}">
      <stop offset="0.44" stop-color="#fff" stop-opacity="0.96"/>
      <stop offset="0.74" stop-color="#fff" stop-opacity="0.38"/>
      <stop offset="1.0" stop-color="#fff" stop-opacity="0.0"/>
    </radialGradient>
    <mask id="rib-eye-shadow-mask">
      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_ROSE_OUT * s)}" fill="url(#rib-eye-shadow-grad)"/>
    </mask>

    <!-- Gül pencere iç derinlik gölgesi (gözü çukurda / derinde tutar) -->
    <radialGradient id="rose-depth-grad" cx="50%" cy="50%" r="50%">
      <stop offset="0.52" stop-color="#fff" stop-opacity="0.0"/>
      <stop offset="0.82" stop-color="#fff" stop-opacity="0.40"/>
      <stop offset="1.0" stop-color="#fff" stop-opacity="0.82"/>
    </radialGradient>
    <mask id="rose-depth-mask">
      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R0 * s)}" fill="url(#rose-depth-grad)"/>
    </mask>

    <!-- Tekrar kullanılabilir zarf sembolleri (116x76, halftone gölgeli) -->
    <g id="env-cream">
      <rect x="-51" y="-31" width="116" height="76" fill="url(#ht-ink-dense)" opacity="0.50"/>
      <rect x="-54" y="-34" width="116" height="76" fill="{INK}" opacity="0.22"/>
      <rect x="-58" y="-38" width="116" height="76" fill="{PAPER}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="miter"/>
      <path d="M -58 -38 L 0 9 L 58 -38" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linejoin="miter"/>
      <path d="M -58 38 L -17 -4" fill="none" stroke="{INK}" stroke-width="2.1" opacity="0.6"/>
      <path d="M 58 38 L 17 -4" fill="none" stroke="{INK}" stroke-width="2.1" opacity="0.6"/>
    </g>
    <g id="env-red-ghost">
      <rect x="-53" y="-33" width="116" height="76" fill="url(#ht-red)" opacity="0.32"/>
      <rect x="-58" y="-38" width="116" height="76" fill="{PAPER}" stroke="{RED}" stroke-width="3.8"/>
      <rect x="-58" y="-38" width="116" height="76" fill="url(#ht-red)" opacity="0.24"/>
      <path d="M -58 -38 L 0 9 L 58 -38" fill="none" stroke="{RED}" stroke-width="3.5"/>
    </g>
    <g id="env-ht-ghost">
      <rect x="-53" y="-33" width="116" height="76" fill="url(#ht-ink-dense)" opacity="0.42"/>
      <rect x="-58" y="-38" width="116" height="76" fill="{PAPER}" stroke="{INK}" stroke-width="3.2"/>
      <rect x="-58" y="-38" width="116" height="76" fill="url(#ht-ink-med)" opacity="0.48"/>
      <path d="M -58 -38 L 0 9 L 58 -38" fill="none" stroke="{INK}" stroke-width="3.0"/>
      <path d="M -58 38 L -17 -4" fill="none" stroke="{INK}" stroke-width="1.9" opacity="0.65"/>
      <path d="M 58 38 L 17 -4" fill="none" stroke="{INK}" stroke-width="1.9" opacity="0.65"/>
    </g>
  </defs>'''


def symmetric_wedges(axis_deg, half_span=30.0):
    """Huni ekseni etrafında ritmik ve ayna simetrik kama dizisi."""
    a0 = axis_deg - half_span
    widths = [
        (7.5, INK, None, 1.0),
        (2.5, PAPER, None, 1.0),
        (8.0, RED, "ht-ink-dense", 0.34),
        (2.5, PAPER, None, 1.0),
        (9.5, INK, None, 1.0),
        (9.5, INK, None, 1.0),
        (2.5, PAPER, None, 1.0),
        (8.0, RED, "ht-ink-dense", 0.34),
        (2.5, PAPER, None, 1.0),
        (7.5, INK, "ht-ink-med", 0.44),
    ]
    scale = (2.0 * half_span) / sum(w for w, *_ in widths)
    cur = a0
    res = []
    for w, col, pat, op in widths:
        nxt = cur + w * scale
        res.append((cur, nxt, col, pat, op))
        cur = nxt
    return res


PORTRAIT = dict(
    name="portrait",
    W=1000,
    H=1414,
    CX=496.0,
    CY=668.0,
    s=0.96,
    V=(474.0, 646.0),
    funnel_axis=225.0,          # 45° ana diyagonalin tam 180° karşıtı
    funnel_half_ang=29.5,       # [195.5°, 254.5°] -> masthead x>483 tamamen temiz
    funnel_outer_half_ang=28.0,
    funnel_panels=[
        ("0,110 140,42 346,348 256,422", "ht-ink-dense", 0.46),
        ("148,0 264,0 434,394 374,442", "ht-red", 0.56),
        ("0,282 96,242 356,522 304,570", "ht-ink-med", 0.50),
        ("42,0 132,0 238,202 162,256", "ht-ink-dense", 0.42),
        ("0,178 72,146 168,316 106,356", "ht-red", 0.46),
    ],
    shatter_shapes=[
        ("330,0 386,0 410,118 358,132", "hatch-ink", 0.86),
        ("396,0 440,0 420,54 390,40", INK, 0.90),
        ("404,12 418,8 426,40 412,44", NAVY, 0.92),
        ("418,62 452,36 460,76 426,102", RED, 0.94),
        ("428,118 456,104 462,158 434,172", "ht-red", 0.80),
        ("356,144 374,136 368,162", INK, 0.88),
        ("396,258 424,234 452,374 432,386", RED, 0.88),
        ("0,474 138,542 126,554 0,502", RED, 0.94),
        ("0,518 76,554 68,564 0,536", INK, 0.86),
        ("84,548 148,572 140,584 74,562", "ht-ink-dense", 0.72),
        # Dış/orta huni içi keskin konstrüktivist kırıklar (göz/rose bölgesinden uzak)
        ("148,224 168,214 176,238 156,246", RED, 0.92),
        ("256,274 274,264 280,286 262,294", INK, 0.90),
        ("108,392 126,384 122,406", GOLD, 0.94),
        ("248,118 266,110 272,134 254,142", "ht-ink-dense", 0.82),
        ("302,228 318,220 322,242 306,248", RED, 0.90),
        ("42,418 64,412 58,434", PAPER, 0.90),
    ],
    speed_lines=[
        (202.5, 225, 680, RED, 2.2, "10 8"),
        (206.0, 215, 690, PAPER, 3.1, "16 9"),
        (209.5, 265, 640, PAPER, 1.8, "7 11"),
        (215.5, 240, 650, GOLD, 2.2, "9 10"),
        (221.5, 235, 660, PAPER, 1.9, "20 8 6 8"),
        (225.0, 215, 720, PAPER, 3.3, "16 9"),
        (229.5, 270, 640, RED, 2.0, "12 10"),
        (234.5, 240, 650, GOLD, 2.1, "8 11"),
        (241.0, 235, 660, PAPER, 1.9, "10 8"),
        (244.0, 215, 690, PAPER, 3.1, "15 9"),
        (253.5, 250, 620, RED, 2.0, "14 10"),
        (257.5, 250, 620, INK, 2.4, "16 8"),
    ],
    zigzags=[
        # (x0, y0, x1, y1, segs, amp, color, sw, pulse)
        (26, 254, 224, 388, 10, 15, PAPER, 3.2, True),
        (166, 68, 326, 254, 10, 16, PAPER, 3.2, True),
        (224, 348, 344, 474, 8, 12, PAPER, 2.8, True),
        (366, 86, 444, 144, 8, 14, INK, 2.7, True),
        (92, 164, 212, 266, 7, 11, RED, 2.6, False),
        (14, 372, 148, 456, 7, 12, PAPER, 2.5, False),
        (264, 198, 376, 332, 8, 12, GOLD, 2.3, True),
    ],
    spears=[
        (352, 92, 444, 424, 2.4),
        (378, 68, 452, 364, 1.8),
        (398, 108, 456, 316, 1.5),
    ],
    # 3 yakınsayan zarf hüzmesi + dıştan içe sönümlenen kontrollü kaos (ENV_CHAOS)
    env_lane_offsets=(-18.0, 0.0, 18.0),
    env_d0=665.0,
    env_count=6,
    env_dist_ratio=0.785,
    env_scale0=0.98,
    env_scale_ratio=0.82,
    env_extras=[
        # v3.7: 3 yoğun ekstra krem zarf çıkarıldı -> 18 akış + 4 ekstra = 22 zarf
        # (x, y, rot, scale, kind: "cream" | "red" | "ht")
        (78, 72, 29, 0.96, "cream"),
        (336, 98, 69, 0.56, "red"),
        (146, 444, 19, 0.52, "red"),
        (36, 206, 56, 0.50, "ht"),
    ],
    # v3.6 SERT 3B Yelpaze (Fan-Out) Çıkış Demeti:
    # Göz merkezi (496,668) -> sağ alt köşe (1000,1414) tam 55.96°;
    # Ortak kırılım PK=(796.1, 1112.3) dış halo (r=402) dışında;
    # beta=7.5 ile merkez bant (i=4) 56.0° düz köşeye, sağ uç (i=0) 7.0° yataya,
    # sol uç (i=8) 105.0° keskin dike/sola kırılır. 3. QR gölgesinden (x=607.5) bant #8 +26.6 px temiz.
    rib_ang_in=55.96,
    rib_ang_center=55.96,
    rib_fan_beta=7.5,      # derece/birim e (k ≈ 12.1°/bant)
    rib_start_l=46.0,      # 44.2 px (gözün içinde gizli)
    rib_shift_n=0.0,
    rib_L1=492.0,          # toplam göz merkezinden 536.2 px -> PK=(796.1, 1112.3)
    rib_s0=9.0,            # göz kenarında (l≈96) toplam ~131 px
    rib_sK=16.5,           # kırılım hattında toplam ~221 px; dış çevre 731 px (kord 517 px)
)

LANDSCAPE = dict(
    name="landscape",
    W=1200,
    H=840,
    CX=600.0,
    CY=420.0,
    s=0.84,
    V=(580.0, 404.0),
    funnel_axis=218.0,
    funnel_half_ang=28.0,       # [190°, 246°]
    funnel_outer_half_ang=26.5,
    funnel_panels=[
        ("0,40 165,0 412,235 322,332", "ht-ink-dense", 0.44),
        ("155,0 302,0 498,228 434,292", "ht-red", 0.54),
        ("0,155 108,122 422,332 364,380", "ht-ink-med", 0.48),
        ("62,0 162,0 282,132 198,176", "ht-ink-dense", 0.40),
        ("0,96 84,72 194,192 126,228", "ht-red", 0.44),
    ],
    shatter_shapes=[
        ("404,0 462,0 488,96 434,110", "hatch-ink", 0.86),
        ("474,0 520,0 500,48 468,34", INK, 0.90),
        ("486,10 500,6 508,34 494,38", NAVY, 0.92),
        ("496,52 530,28 538,64 504,88", RED, 0.94),
        ("510,98 538,84 544,132 516,146", "ht-red", 0.80),
        ("446,120 464,114 458,138", INK, 0.88),
        ("484,186 508,166 534,264 516,274", RED, 0.86),
        ("0,266 164,322 154,332 0,290", RED, 0.94),
        ("0,302 92,334 84,344 0,318", INK, 0.86),
        ("102,334 176,356 168,366 92,344", "ht-ink-dense", 0.72),
        # Dış/orta huni içi keskin kırıklar
        ("176,124 198,116 204,138 182,146", RED, 0.92),
        ("312,174 330,166 336,188 318,196", INK, 0.90),
        ("126,238 144,232 140,252", GOLD, 0.94),
        ("314,68 332,62 338,84 320,90", "ht-ink-dense", 0.82),
        ("374,148 390,142 394,162 378,168", RED, 0.90),
        ("48,236 70,230 64,250", PAPER, 0.90),
    ],
    speed_lines=[
        (197.5, 205, 600, RED, 2.0, "10 8"),
        (201.0, 195, 625, PAPER, 2.9, "14 9"),
        (204.5, 240, 580, PAPER, 1.7, "7 10"),
        (209.5, 215, 585, GOLD, 2.0, "9 10"),
        (214.5, 215, 600, PAPER, 1.8, "18 8 6 8"),
        (218.0, 195, 645, PAPER, 3.1, "14 9"),
        (222.5, 245, 575, RED, 1.9, "11 9"),
        (226.5, 215, 585, GOLD, 2.0, "8 10"),
        (232.0, 215, 580, PAPER, 1.8, "10 8"),
        (235.0, 195, 600, PAPER, 2.9, "14 9"),
        (245.5, 220, 520, RED, 1.9, "13 9"),
        (249.5, 210, 515, INK, 2.2, "16 8"),
    ],
    zigzags=[
        (32, 128, 232, 232, 10, 14, PAPER, 3.0, True),
        (206, 24, 382, 156, 10, 14, PAPER, 3.0, True),
        (304, 224, 424, 310, 8, 11, PAPER, 2.6, True),
        (450, 68, 524, 118, 8, 12, INK, 2.5, True),
        (114, 78, 250, 152, 7, 10, RED, 2.4, False),
        (22, 206, 174, 268, 7, 11, PAPER, 2.3, False),
        (334, 124, 452, 218, 8, 10, GOLD, 2.1, True),
    ],
    spears=[
        (430, 62, 530, 290, 2.2),
        (456, 46, 542, 252, 1.7),
        (478, 82, 546, 218, 1.4),
    ],
    # 3 yakınsayan zarf hüzmesi + dıştan içe sönümlenen kontrollü kaos (ENV_CHAOS)
    env_lane_offsets=(-16.5, 0.0, 16.5),
    env_d0=588.0,
    env_count=6,
    env_dist_ratio=0.785,
    env_scale0=0.88,
    env_scale_ratio=0.82,
    env_extras=[
        # v3.7: 3 yoğun ekstra krem zarf çıkarıldı -> 18 akış + 4 ekstra = 22 zarf
        (78, 52, 22, 0.88, "cream"),
        (404, 68, 62, 0.50, "red"),
        (196, 294, 15, 0.46, "red"),
        (38, 128, 48, 0.44, "ht"),
    ],
    # v3.6 SERT 3B Yelpaze (Fan-Out) Çıkış Demeti:
    # Göz merkezi (600,420) -> sağ alt köşe (1200,840) tam 34.99°;
    # Ortak kırılım PK=(926.9, 648.8) dış halo (r=352) dışında (min 61 px temiz);
    # beta=8.0 ile merkez bant (i=4) 35.0° düz köşeye, sağ uç (i=0) -17.3° keskin yatay/yukarıya,
    # sol uç (i=8) 87.3° keskin dike açılır.
    rib_ang_in=34.99,
    rib_ang_center=34.99,
    rib_fan_beta=8.0,      # derece/birim e (k ≈ 12.9°/bant)
    rib_start_l=44.0,      # 37.0 px (gözün içinde gizli)
    rib_shift_n=0.0,
    rib_L1=362.0,          # toplam göz merkezinden 399.0 px -> PK=(926.9, 648.8)
    rib_s0=9.0,            # göz kenarında (l≈101) toplam ~125 px
    rib_sK=18.0,           # kırılım hattında toplam ~211 px; dış çevre 693 px (kord 490 px)
)


def build(c, theme_name="v37_original"):
    t = THEMES[theme_name]
    W, H, CX, CY, s = c["W"], c["H"], c["CX"], c["CY"], c["s"]
    VX, VY = c["V"]
    bundle = compute_fan_bundle(c)

    f_axis = c["funnel_axis"]
    f_wave_cut = funnel_polygon(VX, VY, f_axis - c["funnel_half_ang"], f_axis + c["funnel_half_ang"])
    f_outer_cut = funnel_polygon(VX, VY, f_axis - c["funnel_outer_half_ang"], f_axis + c["funnel_outer_half_ang"])
    wedges = symmetric_wedges(f_axis, c["funnel_half_ang"])

    out = []
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="TASNİF afiş illüstrasyonu: sol üstten kaotik biçimde savrulan zarflar merkezde altın oranlı gül pencere gözde düzene girer, sağ altta sert kırılım hattından 3B yelpaze olarak izleyiciye doğru çıkar">'
    )
    out.append(
        f'  <!-- TASNİF v3.7 {c["name"]} | {W}x{H} pure vector | φ={PHI:.5f} | paper → outer-circles → waves → intake-funnel (chaotic) → rose-window → output-ribbons (sharp fan-out) → eye → grain -->'
    )
    out.append(defs(c, bundle))

    # 1. Kâğıt zemin
    out.append('  <g id="layer-paper">')
    out.append(f'    <rect width="{W}" height="{H}" fill="{PAPER}"/>')
    out.append('  </g>')

    # Tek kesintisiz yelpaze ve simetrik huni maskeleri
    out.append(
        f'  <defs>\n'
        f'    <mask id="outer-cut-mask">\n'
        f'      <rect x="0" y="0" width="{W}" height="{H}" fill="#fff"/>\n'
        f'      <polygon points="{f_outer_cut}" fill="#000"/>\n'
        f'      <polygon points="{bundle["mask_poly"]}" fill="#000"/>\n'
        f'    </mask>\n'
        f'    <mask id="wave-cut-mask">\n'
        f'      <rect x="0" y="0" width="{W}" height="{H}" fill="#fff"/>\n'
        f'      <polygon points="{f_wave_cut}" fill="#000"/>\n'
        f'      <polygon points="{bundle["mask_poly"]}" fill="#000"/>\n'
        f'    </mask>\n'
        f'  </defs>'
    )

    # 2. Dış teknik çemberler (altın oran sınırına R_HALO_MAX=418.89 kadar ritmik kademe)
    out.append('  <g id="layer-outer-circles" mask="url(#outer-cut-mask)">')
    outer_rings = [
        (356.0, INK, 1.8, None, 0.90),
        (365.5, "url(#ht-ring)", 6.2, None, 0.86),
        (376.5, INK, 2.0, None, 0.84),
        (387.5, "url(#ht-ring)", 6.8, None, 0.78),
        (398.5, INK, 1.5, None, 0.78),
        (408.5, "url(#ht-ring)", 5.2, None, 0.70),
        (R_HALO_MAX, INK, 1.5, "1.8 3.6", 0.64),
    ]
    for r, stroke, sw, dash, op in outer_rings:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(
            f'    <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(r * s)}" fill="none" stroke="{stroke}" '
            f'stroke-width="{f(sw * s)}"{da} opacity="{op}"/>'
        )
    # Üst-sağ ve alt-sol 180° simetrik yankı dalgaları (cos 32θ faz kilitli)
    for r_e, a_e, d0, d1, op_e in [
        (356.0, 7.8, -60, -12, 0.68),
        (367.5, 8.6, -54, -18, 0.52),
        (379.0, 8.2, -48, -24, 0.38),
        (356.0, 7.8, 120, 168, 0.68),
        (367.5, 8.6, 126, 162, 0.52),
        (379.0, 8.2, 132, 156, 0.38),
    ]:
        de = wave_arc_path(CX, CY, r_e * s, a_e * s, d0, d1, N=32)
        out.append(
            f'    <path d="{de}" fill="none" stroke="{INK}" stroke-width="{f(1.5 * s)}" opacity="{op_e}"/>'
        )
    out.append('  </g>')

    # 3. Faz kilitli çift eksen simetrik op-art dalga halkaları (11 halka, R_WAVE_IN..R_WAVE_OUT)
    out.append('  <g id="layer-waves" mask="url(#wave-cut-mask)">')
    n_waves = 11
    wave_step = (R_WAVE_OUT - R_WAVE_IN) / (n_waves - 1)
    wave_radii = []
    for k in range(n_waves):
        rk = R_WAVE_IN + k * wave_step
        env = math.sin(math.pi * (k + 1) / (n_waves + 1))
        ak = 7.4 + 3.0 * env
        swk = 4.6 if k == 0 else (3.8 if k == n_waves - 1 else 4.3)
        wave_radii.append((rk, ak, swk))

    # Dalga bant dolgusu (tema kontrollü: renkli / hafif tram / boş)
    fill_color = t["wave_fill_color"]
    if fill_color is not None:
        for idx in (2, 3, 4, 5):
            rm = (wave_radii[idx][0] + wave_radii[idx + 1][0]) * 0.5 * s
            am = (wave_radii[idx][1] + wave_radii[idx + 1][1]) * 0.5 * s
            dm = wave_path(CX, CY, rm, amp=am, N=32)
            out.append(
                f'    <path d="{dm}" fill="none" stroke="{fill_color}" stroke-width="{f(13.0 * s)}" stroke-linejoin="round"/>'
            )
            if t["wave_fill_pattern"]:
                out.append(
                    f'    <path d="{dm}" fill="none" stroke="url(#{t["wave_fill_pattern"]})" '
                    f'stroke-width="{f(13.0 * s)}" opacity="{t["wave_fill_pattern_opacity"]}"/>'
                )
            if t["wave_fill_extra_pattern"] and idx in (2, 5):
                out.append(
                    f'    <path d="{dm}" fill="none" stroke="url(#{t["wave_fill_extra_pattern"]})" '
                    f'stroke-width="{f(11.6 * s)}" opacity="{t["wave_fill_extra_opacity"]}"/>'
                )
    # Dış aksanlar (tema kontrollü; monokrom varyantlarda kapalı)
    if t["wave_navy"]:
        r_nav = (wave_radii[7][0] + wave_radii[8][0]) * 0.5 * s
        a_nav = (wave_radii[7][1] + wave_radii[8][1]) * 0.5 * s
        out.append(
            f'    <path d="{wave_path(CX, CY, r_nav, amp=a_nav, N=32)}" fill="none" stroke="{t["wave_navy"]}" '
            f'stroke-width="{f(3.4 * s)}" stroke-linejoin="round" opacity="0.90"/>'
        )
    if t["wave_red"]:
        r_red = (wave_radii[8][0] + wave_radii[9][0]) * 0.5 * s
        a_red = (wave_radii[8][1] + wave_radii[9][1]) * 0.5 * s
        out.append(
            f'    <path d="{wave_path(CX, CY, r_red, amp=a_red, N=32)}" fill="none" stroke="{t["wave_red"]}" '
            f'stroke-width="{f(6.2 * s)}" stroke-linejoin="round"/>'
        )
    for r_w, a_w, sw_w in wave_radii:
        dw = wave_path(CX, CY, r_w * s, amp=a_w * s, N=32)
        out.append(
            f'    <path d="{dw}" fill="none" stroke="{INK}" stroke-width="{f(sw_w * s)}" stroke-linejoin="round"/>'
        )
    out.append('  </g>')

    # 4. Sol üst giriş hunisi (dış köşede kaotik, göze yaklaştıkça sıkışıp düzene giren 3 zarf hüzmesi)
    out.append('  <g id="layer-intake-funnel" clip-path="url(#canvas-clip)">')
    out.append(f'    <clipPath id="funnel-core-clip"><polygon points="{f_wave_cut}"/></clipPath>')
    out.append('    <g clip-path="url(#funnel-core-clip)">')

    def wedge(a0, a1, R=1800.0):
        p0 = polar_deg(VX, VY, R, a0)
        p1 = polar_deg(VX, VY, R, a1)
        return f"{f(VX)},{f(VY)} {f(p0[0])},{f(p0[1])} {f(p1[0])},{f(p1[1])}"

    def fcol(col):
        if t["funnel_mono"]:
            return {RED: INK, NAVY: INK, GOLD: PAPER}.get(col, col)
        if t.get("funnel_restrict"):
            return {GOLD: RED, NAVY: INK}.get(col, col)
        return col

    def fpat(pat):
        if not t["funnel_mono"] or not pat:
            return pat
        return {"ht-red": "ht-ink-med", "env-red-ghost": "env-ht-ghost"}.get(pat, pat)

    for a0, a1, col, pat, op in wedges:
        pts = wedge(a0, a1)
        out.append(f'      <polygon points="{pts}" fill="{fcol(col)}"/>')
        if pat:
            out.append(f'      <polygon points="{pts}" fill="url(#{fpat(pat)})" opacity="{op}"/>')
    for pts, pat, op in c["funnel_panels"]:
        out.append(f'      <polygon points="{pts}" fill="url(#{fpat(pat)})" opacity="{op}"/>')
    out.append(
        f'      <polygon points="{f_wave_cut}" fill="url(#ht-ink-dense)" mask="url(#funnel-depth-mask)" opacity="0.44"/>'
    )
    out.append('    </g>')

    out.append('    <g id="funnel-shatter">')
    for pts, fill_v, op in c["shatter_shapes"]:
        mapped = fpat(fill_v) if fill_v.startswith(("ht-", "hatch-")) else fcol(fill_v)
        fill_attr = f"url(#{mapped})" if mapped.startswith(("ht-", "hatch-")) else mapped
        out.append(f'      <polygon points="{pts}" fill="{fill_attr}" opacity="{op}"/>')
    out.append('    </g>')

    out.append('    <g id="funnel-signals" fill="none">')
    for deg, r0, r1, color, sw, dash in c["speed_lines"]:
        p0 = polar_deg(VX, VY, r0, deg)
        p1 = polar_deg(VX, VY, r1, deg)
        out.append(
            f'      <line x1="{f(p0[0])}" y1="{f(p0[1])}" x2="{f(p1[0])}" y2="{f(p1[1])}" '
            f'stroke="{fcol(color)}" stroke-width="{f(sw)}" stroke-dasharray="{dash}"/>'
        )
    for x0, y0, x1, y1, segs, amp_z, color, sw, pulse in c["zigzags"]:
        dz = zigzag_d(x0, y0, x1, y1, segs, amp_z, pulse=pulse)
        out.append(
            f'      <path d="{dz}" stroke="{fcol(color)}" stroke-width="{f(sw)}" stroke-linejoin="miter" stroke-linecap="square"/>'
        )
    for x0, y0, x1, y1, sw in c["spears"]:
        out.append(f'      <line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{INK}" stroke-width="{f(sw)}"/>')
    out.append('    </g>')

    # 3 yakınsayan şerit + dıştan içe sönümlenen kontrollü kaos (savruk açı, yanal salınım, kısmi örtüşme)
    out.append('    <g id="layer-envelopes">')
    envs = []
    for li, off_deg in enumerate(c["env_lane_offsets"]):
        base_ang = f_axis + off_deg
        phase_mul = 0.90 if li == 1 else (1.03 if li == 2 else 0.98)
        for di in range(c["env_count"]):
            d_ang, d_dist, d_rot, sc_mul = ENV_CHAOS[(li, di)]
            ang = base_ang + d_ang
            dist = c["env_d0"] * phase_mul * (c["env_dist_ratio"] ** di) * (1.0 + d_dist)
            sc = c["env_scale0"] * (phase_mul ** 0.7) * (c["env_scale_ratio"] ** di) * sc_mul
            rot = (ang - 180.0) + d_rot
            x, y = polar_deg(VX, VY, dist, ang)
            envs.append((sc, x, y, rot, "cream"))
    for x, y, rot, sc, kind in c["env_extras"]:
        envs.append((sc, x, y, rot, kind))
    envs.sort(key=lambda e: e[0])
    href_map = {"cream": "env-cream", "red": ("env-ht-ghost" if t["funnel_mono"] else "env-red-ghost"), "ht": "env-ht-ghost"}
    for sc, x, y, rot, kind in envs:
        href = href_map[kind]
        out.append(
            f'      <use href="#{href}" transform="translate({f(x)} {f(y)}) rotate({f(rot)}) scale({f(sc)})"/>'
        )
    out.append('    </g>')
    out.append('  </g>')

    # 5. Mimari gül pencere — 360° tam çift eksen (yatay + dikey) ayna simetrik 16 sektör
    out.append('  <g id="layer-rose-window">')
    out.append(f'    <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_ROSE_OUT * s)}" fill="{PAPER}"/>')
    out.append(
        f'    <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_ROSE_RING * s)}" fill="none" stroke="{INK}" stroke-width="{f(11.6 * s)}"/>'
    )
    out.append(
        f'    <circle cx="{f(CX)}" cy="{f(CY)}" r="{f((R0 + 11.2) * s)}" fill="none" stroke="{INK}" stroke-width="{f(1.8 * s)}" opacity="0.86"/>'
    )
    out.append('    <g clip-path="url(#rose-inner-clip)" id="rose-petals">')
    out.append(f'      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R0 * s)}" fill="{PAPER}"/>')

    def draw_poly(pts, col, sw=3.0, pat_op=0.86):
        ps = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        if col.startswith("ht-"):
            out.append(
                f'      <polygon points="{ps}" fill="{PAPER}" stroke="{INK}" stroke-width="{f(sw * s)}" stroke-linejoin="round"/>'
            )
            out.append(f'      <polygon points="{ps}" fill="url(#{col})" opacity="{pat_op}"/>')
        else:
            out.append(
                f'      <polygon points="{ps}" fill="{col}" stroke="{INK}" stroke-width="{f(sw * s)}" stroke-linejoin="round"/>'
            )

    n_sec = 16
    step_deg = 360.0 / n_sec  # 22.5°
    keystone_by_d = t["rose_keystone"]
    petal_out_by_d = t["rose_petal"]
    inter_by_q = t["rose_inter"]

    for k in range(n_sec):
        d = min(k % 8, 8 - (k % 8))
        a0 = math.radians((k - 0.5) * step_deg)
        a1 = math.radians((k + 0.5) * step_deg)
        p_in0 = pol(CX, CY, R_IRIS * s, a0)
        p_out0 = pol(CX, CY, R_ROSE_MID * s, a0)
        p_out1 = pol(CX, CY, R_ROSE_MID * s, a1)
        p_in1 = pol(CX, CY, R_IRIS * s, a1)
        draw_poly((p_in0, p_out0, p_out1, p_in1), keystone_by_d[d], sw=3.1, pat_op=t.get("rose_keystone_opacity", 0.86))

    for k in range(n_sec):
        d = min(k % 8, 8 - (k % 8))
        a0 = math.radians((k - 0.5) * step_deg)
        am = math.radians(k * step_deg)
        a1 = math.radians((k + 0.5) * step_deg)
        p0 = pol(CX, CY, R_ROSE_MID * s, a0)
        pm = pol(CX, CY, (R0 + 1.5) * s, am)
        p1 = pol(CX, CY, R_ROSE_MID * s, a1)
        draw_poly((p0, pm, p1), petal_out_by_d[d], sw=3.0)

    for k in range(n_sec):
        m8 = k % 8
        q = m8 if m8 < 4 else (7 - m8)
        am0 = math.radians(k * step_deg)
        ab = math.radians((k + 0.5) * step_deg)
        am1 = math.radians((k + 1) * step_deg)
        p0 = pol(CX, CY, (R0 + 1.5) * s, am0)
        pb = pol(CX, CY, R_ROSE_MID * s, ab)
        p1 = pol(CX, CY, (R0 + 1.5) * s, am1)
        draw_poly((p0, pb, p1), inter_by_q[q], sw=3.0)

    out.append(
        f'      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R0 * s)}" fill="url(#ht-ink-med)" mask="url(#rose-depth-mask)" opacity="0.38"/>'
    )
    out.append(
        f'      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_ROSE_MID * s)}" fill="none" stroke="{INK}" stroke-width="{f(4.8 * s)}"/>'
    )
    out.append('    </g>')
    out.append(
        f'    <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R0 * s)}" fill="none" stroke="{INK}" stroke-width="{f(7.2 * s)}"/>'
    )
    out.append('  </g>')

    # 6. Sağ alt SERT 3B yelpaze çıkış demeti (9 palindrom bant + keskin kırılım düzlemi + φ gutter)
    out.append('  <g id="layer-output-ribbons" clip-path="url(#canvas-clip)">')
    # 6a) Yelpazeyi kâğıttan öne fırlatan çift katmanlı halftone gölge
    out.append('    <g id="ribbon-cast-shadow" mask="url(#rib-shadow-mask)" opacity="0.52">')
    out.append(f'      <polygon points="{bundle["shadow_poly"]}" fill="url(#ht-ink-dense)"/>')
    out.append('    </g>')
    # 6b) Kesintisiz krem yatak (tüm 8 ara gutter ve dış çerçeve tertemiz #F4F0E6 kalır)
    out.append(f'    <polygon points="{bundle["bed_poly"]}" fill="{PAPER}"/>')
    # 6c) 9 palindrom renk şeridi: paralel düzlem net → kırılım hattında anında başlayan tram + katlanma gölgesi + sırt çizgisi
    for rb in bundle["bands"]:
        out.append(f'    <polygon points="{rb["poly"]}" fill="{rb["color"]}"/>')
        if rb["hatch"]:
            op = 0.64 if rb["hatch"] == "ht-ink-med" else (0.48 if rb["hatch"] == "ht-paper-soft" else 0.44)
            out.append(
                f'    <polygon points="{rb["fan_poly"]}" fill="url(#{rb["hatch"]})" mask="url(#rib-fan-mask)" opacity="{op}"/>'
            )
            # Kırılım hemen sonrasında 3B katlanma düzlemi ton ayrımı (uçlara doğru derinleşir)
            plane_fill = PAPER if rb["color"] == NAVY else INK
            plane_op = 0.08 if rb["color"] == NAVY else 0.09
            out.append(
                f'    <polygon points="{rb["fan_poly"]}" fill="{plane_fill}" mask="url(#rib-fan-mask)" opacity="{plane_op}"/>'
            )
        else:
            # Siyah dış bantlarda (i=0, i=8) kırılım sonrası hafif kâğıt tram parıltısı düzlem farkını okutur
            out.append(
                f'    <polygon points="{rb["fan_poly"]}" fill="url(#ht-paper-soft)" mask="url(#rib-fan-mask)" opacity="0.16"/>'
            )
        # Katlanma hattının hemen ardından gelen kısa, keskin crease-gölge şeridi
        crease_pat = "ht-paper-soft" if rb["color"] in (INK, NAVY) else "ht-ink-dense"
        crease_op = 0.22 if rb["color"] in (INK, NAVY) else 0.26
        out.append(
            f'    <polygon points="{rb["crease_poly"]}" fill="url(#{crease_pat})" opacity="{crease_op}"/>'
        )
        # Ortak kesit hattında keskin katlanma sırtı (ridge) çizgisi
        (kx0, ky0), (kx1, ky1) = rb["crease_line"]
        ridge_col = PAPER if rb["color"] in (INK, NAVY) else INK
        ridge_op = 0.46 if rb["color"] in (INK, NAVY) else 0.34
        out.append(
            f'    <line x1="{f(kx0)}" y1="{f(ky0)}" x2="{f(kx1)}" y2="{f(ky1)}" '
            f'stroke="{ridge_col}" stroke-width="{f(1.5 * s)}" opacity="{ridge_op}"/>'
        )
    # 6d) Göz altından derinlik çıkış tram gölgesi (göz derinde, şeritler öne yükselir)
    out.append(
        f'    <polygon points="{bundle["bed_poly"]}" fill="url(#ht-ink-dense)" mask="url(#rib-eye-shadow-mask)" opacity="0.38"/>'
    )
    out.append('  </g>')

    # 7. Merkez badem göz (çift eksen tam simetrik, altın oranlı iris + simetrik ışık kırılımı)
    ep = eye_path(CX, CY, R0 * s, R_EYE_H * s)
    ep_in = eye_path(CX, CY, (R0 - 9.0) * s, (R_EYE_H - 8.0) * s)
    out.append('  <g id="layer-eye">')
    out.append(f'    <path d="{ep}" fill="{PAPER}" stroke="{INK}" stroke-width="{f(9.8 * s)}" stroke-linejoin="round"/>')
    out.append(f'    <clipPath id="eye-clip"><path d="{ep}"/></clipPath>')
    out.append('    <g clip-path="url(#eye-clip)">')
    # Göz akı sol + sağ tam simetrik halftone gölgeleme
    out.append(f'      <circle cx="{f(CX - 154 * s)}" cy="{f(CY)}" r="{f(84 * s)}" fill="url(#ht-ink-med)" opacity="0.52"/>')
    out.append(f'      <circle cx="{f(CX - 160 * s)}" cy="{f(CY)}" r="{f(56 * s)}" fill="url(#ht-ink-dense)" opacity="0.66"/>')
    out.append(f'      <circle cx="{f(CX + 154 * s)}" cy="{f(CY)}" r="{f(84 * s)}" fill="url(#ht-ink-med)" opacity="0.52"/>')
    out.append(f'      <circle cx="{f(CX + 160 * s)}" cy="{f(CY)}" r="{f(56 * s)}" fill="url(#ht-ink-dense)" opacity="0.66"/>')
    out.append(f'      <path d="{ep_in}" fill="none" stroke="{INK}" stroke-width="{f(2.0 * s)}" opacity="0.74"/>')

    # İris (dikey eksen boyunca sol sıcak kaos → sağ soğuk düzen, simetrik radyal çizgiler)
    out.append(f'      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_IRIS * s)}" fill="{INK}"/>')
    out.append('      <g clip-path="url(#iris-clip)">')
    iris_mode = t["iris_mode"]
    iris_base = RED if iris_mode == "red" else NAVY
    out.append(f'        <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_IRIS * s)}" fill="{iris_base}"/>')
    if iris_mode == "split":
        p_bot = polar_deg(CX, CY, (R_IRIS + 4.0) * s, 90)
        p_top = polar_deg(CX, CY, (R_IRIS + 4.0) * s, 270)
        out.append(
            f'        <path d="M {f(CX)} {f(CY)} L {f(p_bot[0])} {f(p_bot[1])} '
            f'A {f((R_IRIS + 4.0) * s)} {f((R_IRIS + 4.0) * s)} 0 0 1 {f(p_top[0])} {f(p_top[1])} Z" fill="url(#iris-warm)"/>'
        )
    out.append(f'        <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_IRIS * s)}" fill="url(#ht-ink-soft)" opacity="0.18"/>')
    fiber_op = t.get("iris_fiber_opacity", 0.92)
    for k in range(64):
        deg = 360.0 * k / 64.0
        r0 = (R_PUPIL - 1.5 if k % 2 == 0 else R_PUPIL + 6.5) * s
        r1 = (R_IRIS - 3.2 if k % 2 == 0 else R_IRIS - 7.2) * s
        sw = (1.85 if k % 2 == 0 else 1.2) * s
        q0 = polar_deg(CX, CY, r0, deg)
        q1 = polar_deg(CX, CY, r1, deg)
        out.append(
            f'        <line x1="{f(q0[0])}" y1="{f(q0[1])}" x2="{f(q1[0])}" y2="{f(q1[1])}" '
            f'stroke="{PAPER}" stroke-width="{f(sw)}" opacity="{fiber_op}"/>'
        )
    out.append(
        f'        <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_PUPIL * s)}" fill="{INK}" stroke="{PAPER}" stroke-width="{f(t.get("iris_pupil_stroke", 1.8) * s)}"/>'
    )
    out.append(
        f'        <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(R_IRIS * s)}" fill="none" stroke="{INK}" stroke-width="{f(9.4 * s)}"/>'
    )
    out.append('      </g>')

    # Dikey eksene (270°) tam ayna simetrik çift konstrüktivist ışık kırılımı
    for a_g0, a_g1, r_g in [(232.0, 256.0, 44.0 * s), (284.0, 308.0, 44.0 * s)]:
        gp0 = polar_deg(CX, CY, 7.5 * s, (a_g0 + a_g1) * 0.5)
        gp1 = polar_deg(CX, CY, r_g, a_g0)
        gp2 = polar_deg(CX, CY, r_g, a_g1)
        out.append(
            f'      <polygon points="{f(gp0[0])},{f(gp0[1])} {f(gp1[0])},{f(gp1[1])} {f(gp2[0])},{f(gp2[1])}" fill="{PAPER}"/>'
        )
    out.append(f'      <circle cx="{f(CX)}" cy="{f(CY)}" r="{f(3.8 * s)}" fill="{PAPER}"/>')
    out.append('    </g>')
    out.append(f'    <path d="{ep}" fill="none" stroke="{INK}" stroke-width="{f(9.8 * s)}" stroke-linejoin="round"/>')
    out.append('  </g>')

    # 8. Kâğıt greni üst katmanı
    out.append('  <g id="layer-grain-overlay" pointer-events="none">')
    out.append(f'    <rect width="{W}" height="{H}" fill="url(#grain)"/>')
    out.append('  </g>')
    out.append('</svg>')
    return "\n".join(out)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TASNİF saf SVG afiş illüstrasyonu üreticisi")
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES),
        default="v3",
        help="Merkez renk teması (varsayılan: seçilen V3 Soğuk Analitik Göz)",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    out_dir = root / "docs" / "afis"
    out_dir.mkdir(parents=True, exist_ok=True)
    for cfg in (PORTRAIT, LANDSCAPE):
        svg = build(cfg, args.theme)
        (out_dir / f"afis-artwork-v2-{cfg['name']}.svg").write_text(svg, encoding="utf-8")
        print(cfg["name"], args.theme, len(svg))