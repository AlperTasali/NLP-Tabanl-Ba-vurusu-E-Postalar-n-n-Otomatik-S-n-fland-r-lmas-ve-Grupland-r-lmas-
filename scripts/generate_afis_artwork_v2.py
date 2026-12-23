#!/usr/bin/env python3
"""TASNİF A2 v2 — tamamen vektör (SVG) afiş illüstrasyonu üreticisi.
Raster görsel kullanmaz; tüm şekiller SVG geometrisidir.
Çıktı: portrait (tam taşma) ve landscape (klasik bant) kompozisyon.
"""
import math
import random
from pathlib import Path

PAPER = "#F4F0E6"
LIGHT = "#FCFAF4"
INK = "#171410"
RED = "#D92B1F"
GOLD = "#E0A800"
NAVY = "#16233F"


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


def polar(cx, cy, r, a):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def defs(prefix, scale=1.0):
    return f'''  <defs>
    <!-- Halftone tram desenleri -->
    <pattern id="{prefix}-ht-ink" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(24)">
      <circle cx="2.6" cy="2.6" r="1.7" fill="{INK}" opacity="0.55"/>
    </pattern>
    <pattern id="{prefix}-ht-red" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(-18)">
      <circle cx="2.4" cy="2.4" r="1.6" fill="{RED}" opacity="0.62"/>
    </pattern>
    <pattern id="{prefix}-ht-gold" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(14)">
      <circle cx="2.4" cy="2.4" r="1.6" fill="{GOLD}" opacity="0.68"/>
    </pattern>
    <pattern id="{prefix}-ht-paper" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(-22)">
      <circle cx="2.6" cy="2.6" r="1.7" fill="{PAPER}" opacity="0.85"/>
    </pattern>
    <pattern id="{prefix}-grain" width="26" height="26" patternUnits="userSpaceOnUse">
      <circle cx="4" cy="7" r="1" fill="{INK}" opacity="0.045"/>
      <circle cx="17" cy="4" r="0.8" fill="{INK}" opacity="0.04"/>
      <circle cx="12" cy="19" r="1.1" fill="{INK}" opacity="0.04"/>
      <circle cx="23" cy="15" r="0.8" fill="{RED}" opacity="0.035"/>
    </pattern>
    <!-- Zarf sembolü: yerel ölçek; farklı renkler için ayrı katmanlar kullanılır -->
    <clipPath id="{prefix}-canvas-clip"><rect x="0" y="0" width="1200" height="__H__"/></clipPath>
  </defs>'''


def envelope(cx, cy, rot, sc, fill, stroke=INK, flap=None, stamp=False, shadow=False, tall=1.0):
    if flap is None:
        flap = PAPER if fill in (INK, NAVY) else INK
    parts = []
    if shadow:
        parts.append(f'<rect x="-38" y="-25" width="76" height="50" fill="{INK}" transform="translate(4 4)"/>')
    parts.append(f'<rect x="-38" y="-25" width="76" height="50" fill="{fill}" stroke="{stroke}" stroke-width="3.1"/>')
    parts.append(f'<path d="M -38 -25 L 0 6 L 38 -25" fill="none" stroke="{flap}" stroke-width="3.7" stroke-linejoin="miter"/>')
    if stamp:
        stamp_fill = RED if fill not in (RED, INK) else (GOLD if fill == RED else PAPER)
        parts.append(f'<rect x="20" y="-18" width="10" height="8" fill="{stamp_fill}" stroke="{flap}" stroke-width="1.5"/>')
    return f'<g class="envelope" transform="translate({f(cx)} {f(cy)}) rotate({f(rot)}) scale({f(sc * tall)} {f(sc)})">' + "".join(parts) + '</g>'


def wavy_ring(cx, cy, radius, amp, freq, phase, color, width, dash=None, opacity=1.0, samples=220):
    pts = []
    for i in range(samples):
        a = 2 * math.pi * i / samples
        r = radius + amp * math.sin(freq * a + phase) + amp * 0.14 * math.sin(2 * freq * a + phase * 1.4 + 0.5)
        pts.append(polar(cx, cy, r, a))
    d = "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in pts) + " Z"
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    op = f' opacity="{opacity}"' if opacity != 1.0 else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{f(width)}"{dash_attr}{op} stroke-linejoin="round"/>'


def cubic_points(p0, p1, p2, p3, steps=44):
    out = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def ribbon(prefix, p0, p1, p2, p3, w0, w1, fill, hatch=None, outline=INK, stroke_w=5.0):
    pts = cubic_points(p0, p1, p2, p3)
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        t = i / (n - 1)
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = (w0 + (w1 - w0) * t) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    poly = left + right[::-1]
    d = "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in poly) + " Z"
    svg = [f'<path d="{d}" fill="{fill}" stroke="{outline}" stroke-width="{f(stroke_w)}" stroke-linejoin="round"/>']
    if hatch:
        k = int(n * 0.55)
        hpoly = left[k:] + right[k:][::-1]
        hd = "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in hpoly) + " Z"
        svg.append(f'<path d="{hd}" fill="url(#{prefix}-{hatch})" opacity="0.55"/>')
        # dış hat yeniden (halftone üstünü temizler)
        svg.append(f'<path d="{d}" fill="none" stroke="{outline}" stroke-width="{f(stroke_w)}" stroke-linejoin="round"/>')
    return "".join(svg)


def zigzag(x0, y0, x1, y1, segs, amp, color, width=3.0, opacity=1.0):
    pts = []
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    for i in range(segs + 1):
        t = i / segs
        sign = 1 if i % 2 else -1
        off = 0 if i in (0, segs) else sign * amp
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    d = "M " + " L ".join(f"{f(x)} {f(y)}" for x, y in pts)
    op = f' opacity="{opacity}"' if opacity != 1 else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{f(width)}" stroke-linejoin="miter" stroke-linecap="square"{op}/>'


def _quad_pts(p0, p1, p2, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return out


def _eye_path_points(cx, cy, halfW, halfH, n=50):
    # return closed almond polygon (clockwise screen coords)
    lx, rx = cx - halfW, cx + halfW
    top = _quad_pts((lx, cy), (cx - halfW * 0.56, cy - halfH * 1.16), (cx, cy - halfH), n)
    top2 = _quad_pts((cx, cy - halfH), (cx + halfW * 0.56, cy - halfH * 1.16), (rx, cy), n)
    bot = _quad_pts((rx, cy), (cx + halfW * 0.56, cy + halfH * 1.16), (cx, cy + halfH), n)
    bot2 = _quad_pts((cx, cy + halfH), (cx - halfW * 0.56, cy + halfH * 1.16), (lx, cy), n)
    return top + top2[1:] + bot[1:] + bot2[1:]


def _eye_radius_table(cx, cy, halfW, halfH, bins=1440):
    pts = _eye_path_points(cx, cy, halfW, halfH)
    # polar angle -> max radius along outline
    table = [0.0] * bins
    for x, y in pts:
        dx, dy = x - cx, y - cy
        a = math.atan2(dy, dx) % (2 * math.pi)
        idx = int(a / (2 * math.pi) * bins) % bins
        r = math.hypot(dx, dy)
        if r > table[idx]:
            table[idx] = r
    # fill gaps by neighbor interpolation
    for i in range(bins):
        if table[i] == 0.0:
            for k in range(1, 20):
                if table[(i + k) % bins] > 0:
                    table[i] = table[(i + k) % bins]
                    break
    return table


def _eye_r(table, theta):
    bins = len(table)
    a = theta % (2 * math.pi)
    pos = a / (2 * math.pi) * bins
    i0 = int(pos) % bins
    i1 = (i0 + 1) % bins
    frac = pos - int(pos)
    return table[i0] * (1 - frac) + table[i1] * frac


def eye(cx, cy, halfW=186, halfH=96, irisR=88, crown_in=0, crown_out=250, crown_n=26):
    """Üçgen çelenkli göz: taç yaprakları göz konturuna oturur + detaylı iris."""
    out = []
    table = _eye_radius_table(cx, cy, halfW, halfH)
    crown_colors = [RED, GOLD, NAVY, PAPER, INK, RED, GOLD, NAVY, PAPER, LIGHT, RED, GOLD, INK, NAVY]
    out.append('  <g id="eye-crown">')
    gap = 0.020
    for i in range(crown_n):
        a0 = 2 * math.pi * i / crown_n + gap
        a1 = 2 * math.pi * (i + 1) / crown_n - gap
        am = (a0 + a1) / 2
        r0 = _eye_r(table, a0) + 7
        r1 = _eye_r(table, a1) + 7
        apex_r = crown_out + 5 * math.cos(2 * am + 0.4)
        b0 = polar(cx, cy, r0, a0)
        b1 = polar(cx, cy, r1, a1)
        apex = polar(cx, cy, apex_r, am)
        color = crown_colors[i % len(crown_colors)]
        pts = f"{f(b0[0])},{f(b0[1])} {f(apex[0])},{f(apex[1])} {f(b1[0])},{f(b1[1])}"
        out.append(f'<polygon points="{pts}" fill="{color}" stroke="{INK}" stroke-width="4.6" stroke-linejoin="miter"/>')
        if i % 5 == 2:
            pat = ["ht-ink", "ht-red", "ht-gold"][(i // 5) % 3]
            out.append(f'<polygon points="{pts}" fill="url(#__P__-{pat})" opacity="0.52"/>')
    out.append('  </g>')

    lx, rx = cx - halfW, cx + halfW
    eye_path = (
        f"M {f(lx)} {f(cy)} "
        f"Q {f(cx - halfW*0.56)} {f(cy - halfH*1.16)} {f(cx)} {f(cy - halfH)} "
        f"Q {f(cx + halfW*0.56)} {f(cy - halfH*1.16)} {f(rx)} {f(cy)} "
        f"Q {f(cx + halfW*0.56)} {f(cy + halfH*1.16)} {f(cx)} {f(cy + halfH)} "
        f"Q {f(cx - halfW*0.56)} {f(cy + halfH*1.16)} {f(lx)} {f(cy)} Z"
    )
    out.append('  <g id="eye-almond">')
    out.append(f'<path d="{eye_path}" fill="{PAPER}" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>')
    clip_id = f"__P__-eye-clip-{int(cx)}-{int(cy)}"
    out.append(f'<clipPath id="{clip_id}"><path d="{eye_path}"/></clipPath>')
    out.append(f'<g clip-path="url(#{clip_id})">')
    # sclera köşe tramları
    out.append(f'<rect x="{f(lx)}" y="{f(cy - halfH*1.1)}" width="{f(halfW*0.32)}" height="{f(halfH*2.2)}" fill="url(#__P__-ht-ink)" opacity="0.55"/>')
    out.append(f'<rect x="{f(rx - halfW*0.32)}" y="{f(cy - halfH*1.1)}" width="{f(halfW*0.32)}" height="{f(halfH*2.2)}" fill="url(#__P__-ht-ink)" opacity="0.55"/>')
    # iris katmanları
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(irisR)}" fill="{INK}" stroke="{INK}" stroke-width="5"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(irisR - 8)}" fill="{NAVY}"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(irisR - 16)}" fill="{GOLD}"/>')
    # altın halkada koyu ışınlar
    for i in range(44):
        a = 2 * math.pi * i / 44
        r0 = irisR - 34
        r1 = irisR - 17 if i % 2 else irisR - 20
        x0, y0 = polar(cx, cy, r0, a)
        x1, y1 = polar(cx, cy, r1, a)
        out.append(f'<line x1="{f(x0)}" y1="{f(y0)}" x2="{f(x1)}" y2="{f(y1)}" stroke="{INK}" stroke-width="3.1"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(irisR - 38)}" fill="{RED}"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(irisR - 38)}" fill="none" stroke="{INK}" stroke-width="3.5"/>')
    for i in range(32):
        a = 2 * math.pi * i / 32 + 0.05
        r0 = irisR - 56
        r1 = irisR - 39
        x0, y0 = polar(cx, cy, r0, a)
        x1, y1 = polar(cx, cy, r1, a)
        out.append(f'<line x1="{f(x0)}" y1="{f(y0)}" x2="{f(x1)}" y2="{f(y1)}" stroke="{INK}" stroke-width="2.7"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(irisR - 58)}" fill="{INK}"/>')
    # göz bebeği krem yansıma kamaları
    out.append(f'<path d="M {f(cx+3)} {f(cy-25)} L {f(cx+28)} {f(cy-8)} L {f(cx+12)} {f(cy+5)} Z" fill="{PAPER}"/>')
    out.append(f'<path d="M {f(cx+30)} {f(cy-20)} L {f(cx+40)} {f(cy-12)} L {f(cx+33)} {f(cy-6)} Z" fill="{PAPER}" opacity="0.85"/>')
    out.append('</g>')
    out.append('  </g>')
    return "\n".join(out)


def beams_and_stream_top(prefix, items, beams, zigzags, dashes):
    out = ['  <g id="diagonal-beams">']
    for pts, fill, opacity in beams:
        p = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        op = f' opacity="{opacity}"' if opacity != 1 else ""
        out.append(f'<polygon points="{p}" fill="{fill}"{op}/>')
        if isinstance(fill, str) and fill.startswith("url:"):
            pass
    out.append('  </g>')
    # halftone blocks over beams
    out.append('  <g id="stream-accents" opacity="0.9">')
    for x, y, w, h, pat, rot in dashes.get("blocks", []):
        out.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="url(#{prefix}-{pat})" transform="rotate({rot} {f(x+w/2)} {f(y+h/2)})"/>')
    for d, color, width, dash in dashes.get("lines", []):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{f(width)}"{da} stroke-linecap="square"/>')
    for z in zigzags:
        out.append(zigzag(*z))
    out.append('  </g>')
    out.append('  <g id="envelopes">')
    for env in items:
        out.append("    " + env)
    out.append('  </g>')
    return "\n".join(out)


def fan_ribbons(cx, cy, ends, widths, colors, hatches, start_angles):
    """Göz merkezinden yelpaze gibi açılan, kesişmeyen kurdele demeti."""
    out = []
    n = len(ends)
    for i, ((ex, ey), (w0, w1), fill, hatch) in enumerate(zip(ends, widths, colors, hatches)):
        theta = math.radians(start_angles[i])
        p0 = polar(cx, cy, 96, theta)
        dx, dy = ex - p0[0], ey - p0[1]
        # hafif dışa bükey yay + uçta dirsek hissi
        c1 = (p0[0] + dx * 0.30, p0[1] + dy * 0.22)
        c2 = (p0[0] + dx * 0.72, p0[1] + dy * 0.70)
        out.append(ribbon("__P__", p0, c1, c2, (ex, ey), w0, w1, fill, hatch=hatch))
    return out


def build_svg(prefix, W, H, cx, cy, eye_kw, waves, ribbons_spec, env_items, beams, zigzags, dashes, outer_rings):
    parts = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="TASNİF afiş illüstrasyonu: sol üstten gelen zarflar merkezdeki gözde sınıflandırılıp sağ altta renkli kanallara dönüşür">')
    parts.append(f'  <!-- TASNİF A2 v2 — saf vektör (SVG) afiş illüstrasyonu | canvas {W}x{H} | katmanlar: beams → waves → ribbons → envelopes → eye → halftone -->')
    parts.append(defs(prefix, 1).replace("__H__", str(H)).replace("__P__", prefix))
    parts.append(f'  <g id="paper-background">')
    parts.append(f'    <rect width="{W}" height="{H}" fill="{PAPER}"/>')
    parts.append(f'  </g>')
    # beams
    parts.append('  <g id="diagonal-beams">')
    for pts, fill, opacity in beams:
        p = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        op = f' opacity="{opacity}"' if opacity != 1 else ""
        fv = fill
        if fill.startswith("ht:"):
            fv = f"url(#{prefix}-{fill[3:]})"
        parts.append(f'    <polygon points="{p}" fill="{fv}"{op}/>')
    parts.append('  </g>')
    # outer thin rings
    parts.append('  <g id="outer-rings">')
    for r, col, w, dash, op in outer_rings:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'    <circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="none" stroke="{col}" stroke-width="{f(w)}"{da} opacity="{op}"/>')
    parts.append('  </g>')
    # waves
    parts.append('  <g id="wave-rings">')
    parts.append(waves.replace("__P__", prefix))
    parts.append('  </g>')
    # ribbons
    parts.append('  <g id="ribbons">')
    for spec in ribbons_spec:
        parts.append(spec.replace("__P__", prefix))
    parts.append('  </g>')
    # envelopes behind eye/frame
    parts.append('  <g id="envelope-stream">')
    for env in env_items:
        parts.append("    " + env)
    parts.append('  </g>')
    # zigzag & dashed stream accents (üstte, zarfların arasına karışır)
    parts.append('  <g id="signal-marks">')
    for z in zigzags:
        parts.append("    " + zigzag(*z))
    for d, color, width, dash in dashes:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'    <path d="{d}" fill="none" stroke="{color}" stroke-width="{f(width)}"{da} stroke-linecap="square"/>')
    parts.append('  </g>')
    # eye & crown
    parts.append('  <g id="eye">')
    parts.append(eye(cx, cy, **eye_kw).replace("__P__", prefix))
    parts.append('  </g>')
    # subtle paper grain
    parts.append(f'  <g id="paper-grain"><rect width="{W}" height="{H}" fill="url(#{prefix}-grain)"/></g>')
    parts.append('  <g id="registration-marks" stroke="#171410" stroke-width="2" opacity="0.55" fill="none">')
    parts.append('    <path d="M 26 26 h 42 M 26 26 v 42"/><path d="M 1174 26 h -42 M 1174 26 v 42"/>')
    parts.append(f'    <path d="M 26 {H-26} h 42 M 26 {H-26} v -42"/><path d="M 1174 {H-26} h -42 M 1174 {H-26} v -42"/>')
    parts.append('  </g>')
    parts.append('</svg>')
    return "\n".join(parts)


def waves_group(cx, cy, r0, step, count, base_freq, amp_base):
    palette = [(INK, 6.5), (GOLD, 9.5), (INK, 7.5), (RED, 7.8), (INK, 6), (GOLD, 8.5),
               (INK, 10), (RED, 7.2), (INK, 7), (GOLD, 10), (INK, 7.8), (RED, 6.5)]
    out = []
    for k in range(count):
        r = r0 + k * step
        amp = amp_base + 1.0 * math.sin(k * 0.7 + 0.6)
        freq = base_freq + (k % 3) * 0.6
        phase = k * 0.28
        color, width = palette[k % len(palette)]
        out.append("    " + wavy_ring(cx, cy, r, amp, freq, phase, color, width))
    return "\n".join(out)



def stream_envelopes(spine, count, seed, s0, s1, spread, extras=None):
    rnd = random.Random(seed)
    fills = [PAPER, LIGHT, RED, PAPER, GOLD, PAPER, NAVY, RED, PAPER, GOLD, INK, RED, LIGHT, GOLD, PAPER, RED]
    items = []
    for i in range(count):
        t = (i + 0.35 * rnd.random()) / count
        t = min(0.98, max(0.0, t))
        # quadratic-ish spine interpolation through 3 control points
        p0, p1, p2 = spine
        mt = 1 - t
        cx = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        cy = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        tx = 2 * mt * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        ty = 2 * mt * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        ln = math.hypot(tx, ty) or 1
        nx, ny = -ty / ln, tx / ln
        off = rnd.uniform(-1, 1) * spread * (1 - 0.45 * t)
        cx += nx * off
        cy += ny * off
        sc = s0 + (s1 - s0) * t + rnd.uniform(-0.08, 0.08)
        rot = rnd.uniform(-38, 24) - 6 * math.sin(i * 0.8)
        fill = rnd.choice(fills)
        tall = rnd.uniform(0.86, 1.12)
        stamp = rnd.random() < 0.32
        shadow = sc > (s0 + s1) * 0.55 and rnd.random() < 0.5
        items.append((cx, cy, rot, sc, fill, stamp, shadow, tall))
    if extras:
        items.extend(extras)
    return items


def filter_envs(items, cx, cy, min_dist):
    out = []
    for it in items:
        if math.hypot(it[0] - cx, it[1] - cy) >= min_dist:
            out.append(it)
    return out


def fan_ribbons2(cx, cy, ends, widths, colors, hatches, start_angles, bends, start_r=104):
    """Kıvrımlı, uçlara doğru genişleyen kurdele demeti (kesişmez)."""
    out = []
    for i, ((ex, ey), (w0, w1), fill, hatch) in enumerate(zip(ends, widths, colors, hatches)):
        theta = math.radians(start_angles[i])
        p0 = polar(cx, cy, start_r, theta)
        dx, dy = ex - p0[0], ey - p0[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        b = bends[i]
        c1 = (p0[0] + dx * 0.30 + nx * b, p0[1] + dy * 0.30 + ny * b)
        c2 = (p0[0] + dx * 0.72 - nx * b * 0.55, p0[1] + dy * 0.72 - ny * b * 0.55)
        out.append(ribbon("__P__", p0, c1, c2, (ex, ey), w0, w1, fill, hatch=hatch))
    return out


def portrait():
    prefix = "p2"
    W, H = 1200, 1697
    cx, cy = 600, 840
    env_rows = stream_envelopes(
        [(10, 6), (205, 118), (470, 540)], 31, seed=17, s0=1.56, s1=0.58, spread=124,
        extras=[
            (44, 70, -26, 1.7, PAPER, True, True, 1.05),
            (142, 28, 12, 1.24, GOLD, False, True, 0.95),
            (14, 204, -18, 1.18, RED, False, False, 1.0),
            (104, 238, -28, 1.3, PAPER, True, True, 0.9),
            (52, 470, -24, 0.86, PAPER, True, False, 0.95),
            (168, 524, -32, 0.8, RED, False, False, 1.0),
            (272, 590, -22, 0.68, PAPER, False, False, 0.9),
            (404, 578, -16, 0.62, GOLD, False, False, 1.0),
        ],
    )
    env_rows = filter_envs(env_rows, cx, cy, 252 + 16)
    env_items = [envelope(x, y, rot, sc, fill, stamp=st, shadow=sh, tall=tall) for x, y, rot, sc, fill, st, sh, tall in env_rows]

    beams = [
        ([(0, 0), (116, 0), (474, 404), (438, 456), (0, 150)], INK, 1),
        ([(0, 148), (64, 98), (532, 514), (494, 572), (0, 246)], RED, 1),
        ([(0, 246), (30, 228), (398, 590), (374, 628)], GOLD, 0.96),
        ([(150, -10), (236, -10), (598, 368), (562, 416), (178, 68)], INK, 0.98),
        ([(250, -10), (306, -10), (644, 316), (618, 356), (232, 56)], RED, 0.95),
        ([(352, -12), (378, -12), (692, 340), (674, 360), (338, 26)], GOLD, 0.92),
        ([(54, 0), (154, 0), (36, 172), (0, 150)], RED, 0.96),
        ([(38, 354), (102, 312), (434, 628), (400, 678)], INK, 0.94),
        ([(112, 178), (182, 204), (452, 448), (422, 490)], "ht:ht-red", 0.75),
        ([(34, 268), (96, 236), (292, 420), (264, 458)], "ht:ht-ink", 0.65),
        ([(292, 62), (340, 44), (588, 300), (562, 332)], "ht:ht-gold", 0.72),
        ([(0, 0), (72, 0), (0, 90)], INK, 1),
        ([(486, 488), (548, 528), (602, 586), (566, 614)], RED, 0.9),
        ([(60, 196), (104, 166), (394, 470), (366, 508)], "ht:ht-gold", 0.62),
        ([(286, 116), (334, 92), (590, 356), (562, 392)], "ht:ht-ink", 0.5),
        ([(182, 302), (222, 276), (428, 480), (404, 512)], RED, 0.92),
        ([(380, 70), (420, 46), (648, 296), (626, 326)], INK, 0.9),
        ([(20, 160), (72, 128), (320, 394), (296, 430)], "ht:ht-gold", 0.68),
        ([(390, 120), (424, 94), (658, 330), (638, 356)], "ht:ht-red", 0.72),
    ]
    zigzags = [
        (92, 112, 232, 205, 8, 18, PAPER, 3.8),
        (268, 200, 405, 300, 9, 17, PAPER, 3.5),
        (66, 298, 198, 390, 6, 15, RED, 3.5),
        (326, 384, 462, 476, 7, 13, PAPER, 3.0),
        (28, 420, 152, 474, 5, 12, INK, 3.2),
        (188, 512, 300, 572, 5, 10, GOLD, 3.0),
    ]
    dashes = [
        ("M 14 126 L 163 249", PAPER, 5.2, "16 10"),
        ("M 170 16 L 436 334", PAPER, 4.2, "18 11"),
        ("M 18 348 L 366 614", RED, 4.2, "13 9"),
        ("M 155 178 C 258 262 362 366 474 508", INK, 4.0, "6 10"),
        ("M 228 76 C 320 170 410 270 520 410", GOLD, 3.6, "8 12"),
    ]
    waves = waves_group(cx, cy, 270, 13.8, 12, 11.2, 8.8)
    outer_rings = [
        (444, INK, 2.2, None, 0.58), (458, INK, 1.4, "3 7", 0.52),
        (474, GOLD, 2.0, None, 0.55), (491, INK, 1.4, None, 0.45),
        (507, RED, 1.8, "4 9", 0.5), (524, INK, 1.2, None, 0.36),
        (540, INK, 1.2, "2 10", 0.32),
    ]
    p_ends = [(1235, 760), (1235, 880), (1235, 1010), (1235, 1140), (1235, 1280), (1100, 1720), (950, 1720), (810, 1720)]
    p_widths = [(22, 62), (20, 54), (21, 60), (20, 54), (22, 62), (24, 66), (21, 58), (19, 50)]
    p_colors = [RED, INK, GOLD, RED, NAVY, INK, GOLD, PAPER]
    p_hatches = ["ht-ink", None, "ht-ink", "ht-ink", "ht-ink", None, "ht-ink", None]
    p_angles = [-7, 4, 16, 28, 40, 61, 70, 79]
    p_bends = [-30, -16, 0, 12, 24, 14, 4, -8]
    ribbons_spec = fan_ribbons2(cx, cy, p_ends, p_widths, p_colors, p_hatches, p_angles, p_bends)
    eye_kw = dict(halfW=186, halfH=96, irisR=88, crown_out=252, crown_n=28)
    return build_svg(prefix, W, H, cx, cy, eye_kw, waves, ribbons_spec, env_items, beams, zigzags, dashes, outer_rings)



def landscape():
    prefix = "l2"
    W, H = 1200, 840
    cx, cy = 610, 420
    env_rows = stream_envelopes(
        [(0, 8), (170, 92), (420, 300)], 25, seed=31, s0=1.34, s1=0.58, spread=98,
        extras=[
            (30, 44, -24, 1.42, PAPER, True, True, 1.05),
            (112, 22, 10, 1.0, GOLD, False, True, 0.95),
            (14, 158, -18, 1.02, RED, False, False, 1.0),
            (126, 190, -25, 1.0, PAPER, True, True, 0.92),
            (240, 340, -16, 0.56, PAPER, False, False, 0.95),
            (400, 336, -18, 0.52, GOLD, False, False, 1.0),
        ],
    )
    env_rows = filter_envs(env_rows, cx, cy, 228 + 14)
    env_items = [envelope(x, y, rot, sc, fill, stamp=st, shadow=sh, tall=tall) for x, y, rot, sc, fill, st, sh, tall in env_rows]

    beams = [
        ([(0, 0), (128, 0), (462, 318), (426, 362), (0, 124)], INK, 1),
        ([(0, 114), (80, 64), (426, 384), (390, 434), (0, 204)], RED, 1),
        ([(176, -10), (270, -10), (574, 302), (544, 340), (234, 56)], INK, 0.94),
        ([(42, 280), (110, 236), (476, 454), (442, 498)], INK, 0.92),
        ([(0, 212), (30, 194), (266, 414), (242, 446)], GOLD, 0.95),
        ([(100, 16), (174, 0), (466, 298), (436, 340)], "ht:ht-red", 0.65),
        ([(0, 266), (0, 322), (28, 322)], RED, 0.9),
        ([(312, -8), (342, -8), (598, 266), (580, 290), (304, 22)], GOLD, 0.82),
        ([(58, 178), (118, 200), (360, 398), (336, 430)], RED, 0.92),
        ([(40, 190), (78, 164), (340, 392), (316, 424)], "ht:ht-gold", 0.6),
        ([(270, 92), (316, 70), (552, 312), (528, 344)], "ht:ht-ink", 0.5),
        ([(170, 240), (206, 216), (400, 400), (378, 430)], "ht:ht-red", 0.7),
    ]
    zigzags = [
        (70, 80, 190, 146, 8, 15, PAPER, 3.2),
        (248, 168, 366, 226, 6, 13, PAPER, 3.0),
        (58, 220, 168, 274, 5, 12, RED, 3.0),
        (338, 304, 446, 358, 5, 11, PAPER, 2.7),
    ]
    dashes = [
        ("M 10 92 L 150 192", PAPER, 4.6, "14 9"),
        ("M 150 8 L 365 246", PAPER, 3.8, "15 10"),
        ("M 18 296 L 302 476", RED, 3.8, "11 8"),
        ("M 235 80 C 320 160 400 240 480 348", INK, 3.4, "6 9"),
    ]
    waves = waves_group(cx, cy, 244, 12.4, 11, 10.6, 8.0)
    outer_rings = [
        (386, INK, 2.0, None, 0.56), (400, INK, 1.3, "3 7", 0.5),
        (415, GOLD, 1.8, None, 0.5), (430, INK, 1.2, None, 0.4),
        (446, RED, 1.6, "4 8", 0.45), (462, INK, 1.1, None, 0.34),
    ]
    l_ends = [(1235, 240), (1235, 360), (1235, 490), (1235, 620), (1235, 750), (1058, 860), (918, 860), (778, 860)]
    l_widths = [(18, 52), (16, 44), (17, 50), (16, 44), (18, 52), (19, 54), (17, 48), (15, 40)]
    l_colors = [RED, INK, GOLD, RED, NAVY, INK, GOLD, PAPER]
    l_hatches = ["ht-ink", None, "ht-ink", "ht-ink", "ht-ink", None, "ht-ink", None]
    l_angles = [-16, -6, 5, 16, 28, 52, 63, 73]
    l_bends = [-24, -12, 0, 10, 20, 12, 2, -6]
    ribbons_spec = fan_ribbons2(cx, cy, l_ends, l_widths, l_colors, l_hatches, l_angles, l_bends, start_r=92)
    eye_kw = dict(halfW=172, halfH=88, irisR=80, crown_out=228, crown_n=28)
    return build_svg(prefix, W, H, cx, cy, eye_kw, waves, ribbons_spec, env_items, beams, zigzags, dashes, outer_rings)



if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = root / "docs" / "afis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "afis-artwork-v2-portrait.svg").write_text(portrait(), encoding="utf-8")
    (out / "afis-artwork-v2-landscape.svg").write_text(landscape(), encoding="utf-8")
    print("portrait", len(portrait()), "landscape", len(landscape()))
