"""
Standalone, zero-dependency core rendering & geometry library for the
`奔驰拆解` (Mercedes / Audi / BODOR paradigm) 4K brand geometric-stroke cinema skill.

Includes:
  - Unicode-safe image loading & smooth easing helpers
  - Strictly periodic tileable fBm noise (ZERO np.roll seams)
  - Analytical SDF arc/rect primitives & composite glow ROI
  - Windowed optical star flare (rad_px = ceil(24*s) + smoothstep(0.58, 0.98), 0.0000 RGB edge step!)
  - Full-bleed circle-lock warping (hard assertion against black borders / blur padding)
  - FFmpeg pipe decoder with single-pass Lanczos4 linear drift & zoom stabilization
  - Brand-agnostic 3D chamfered brushed metallic finale renderer with 3 palettes:
      titanium_silver | champagne_gold | obsidian_chrome
  - Constant-speed & C1 handoff kinematics self-verification

Run self-test:
  python -B geometry_core.py --self-test
"""
import argparse
import json
import math
import os
import subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates


METALLIC_PALETTES = {
    "titanium_silver": {
        "shadow": (42.0, 50.0, 62.0),
        "mid": (156.0, 169.0, 186.0),
        "hi": (242.0, 248.0, 255.0),
        "mist": (150.0, 168.0, 192.0),
        "halo": (175.0, 202.0, 232.0),
    },
    "champagne_gold": {
        "shadow": (52.0, 40.0, 24.0),
        "mid": (196.0, 164.0, 110.0),
        "hi": (255.0, 242.0, 210.0),
        "mist": (182.0, 152.0, 108.0),
        "halo": (235.0, 198.0, 138.0),
    },
    "obsidian_chrome": {
        "shadow": (18.0, 20.0, 25.0),
        "mid": (108.0, 116.0, 128.0),
        "hi": (238.0, 244.0, 252.0),
        "mist": (110.0, 120.0, 136.0),
        "halo": (160.0, 178.0, 206.0),
    },
}


def ease_in_out_sine(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_rgb_unicode(path: str) -> np.ndarray:
    """Unicode-safe image loader (use instead of cv2.imread on Windows Chinese paths)."""
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def make_periodic_fbm(h: int, w: int, octaves, seed: int = 7) -> np.ndarray:
    """100% tileable periodic fBm using grid-wrap cubic interpolation (ZERO np.roll seams)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    ys_unit = np.linspace(0.0, 1.0, h, endpoint=False, dtype=np.float32)
    xs_unit = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)
    for gh, gw, wt in octaves:
        gh_i, gw_i = max(2, int(gh)), max(2, int(gw))
        g = rng.normal(0.0, 1.0, (gh_i, gw_i)).astype(np.float32)
        yy_c = (ys_unit * gh_i)[:, None]
        xx_c = (xs_unit * gw_i)[None, :]
        coords = np.array(
            [np.broadcast_to(yy_c, (h, w)), np.broadcast_to(xx_c, (h, w))],
            dtype=np.float32,
        )
        acc += wt * map_coordinates(g, coords, order=3, mode="grid-wrap")
    acc -= acc.min()
    acc /= max(1e-5, acc.max())
    seam_x = float(np.max(np.abs(acc[:, 0] - acc[:, -1])))
    seam_y = float(np.max(np.abs(acc[0, :] - acc[-1, :])))
    assert seam_x < 0.08, f"Periodic fBM X-seam too large: {seam_x:.4f}"
    assert seam_y < 0.08, f"Periodic fBM Y-seam too large: {seam_y:.4f}"
    return acc


def sdf_rect(xx: np.ndarray, yy: np.ndarray, x0: float, x1: float, y0: float, y1: float) -> np.ndarray:
    dx = np.maximum(x0 - xx, xx - x1)
    dy = np.maximum(y0 - yy, yy - y1)
    return np.maximum(np.maximum(dx, dy), 0.0) + np.minimum(np.maximum(dx, dy), 0.0)


def sdf_arc_deg(xx: np.ndarray, yy: np.ndarray, cx: float, cy: float, r: float, sw: float,
                a_start_deg: float, a_end_deg: float, cw: bool = True) -> np.ndarray:
    dx = xx - cx
    dy = yy - cy
    ang = (np.degrees(np.arctan2(dy, dx)) + 360.0) % 360.0
    if cw:
        span = (a_end_deg - a_start_deg) % 360.0
        rel = (ang - a_start_deg) % 360.0
    else:
        span = (a_start_deg - a_end_deg) % 360.0
        rel = (a_start_deg - ang) % 360.0
    if span < 0.01:
        rad = math.radians(a_start_deg)
        return np.hypot(xx - (cx + r * math.cos(rad)), yy - (cy + r * math.sin(rad))) - sw * 0.5
    inside = rel <= span
    d_rad = np.abs(np.hypot(dx, dy) - r)
    r0, r1 = math.radians(a_start_deg), math.radians(a_end_deg)
    d_p0 = np.hypot(xx - (cx + r * math.cos(r0)), yy - (cy + r * math.sin(r0)))
    d_p1 = np.hypot(xx - (cx + r * math.cos(r1)), yy - (cy + r * math.sin(r1)))
    return np.where(inside, d_rad, np.minimum(d_p0, d_p1)) - sw * 0.5


def sdf_growing_arc(xx: np.ndarray, yy: np.ndarray, cx: float, cy: float, r: float, sw: float,
                    a_start_deg: float, span_deg: float, cw: bool = True) -> np.ndarray:
    """Zero-span-safe arc SDF (never flashes a full 360 ring when span_deg == 0)."""
    if span_deg < 0.25:
        rad = math.radians(a_start_deg)
        return np.hypot(xx - (cx + r * math.cos(rad)), yy - (cy + r * math.sin(rad))) - sw * 0.5
    if span_deg >= 359.75:
        return np.abs(np.hypot(xx - cx, yy - cy) - r) - sw * 0.5
    a_end = (a_start_deg + span_deg) % 360.0 if cw else (a_start_deg - span_deg) % 360.0
    return sdf_arc_deg(xx, yy, cx, cy, r, sw, a_start_deg, a_end, cw=cw)


def add_star_flare_xy(frame_f32: np.ndarray, tx: float, ty: float,
                      h_full: int, strength: float = 1.0, diag_mix: float = 0.0,
                      radius_mult: float = 24.0) -> None:
    """Windowed optical star flare with exact 0.0000 RGB boundary falloff (zero 4K clip box)."""
    h, w = frame_f32.shape[:2]
    s = max(3.0, h_full * 0.0058)
    rad_px = int(math.ceil(s * radius_mult))
    px0 = max(0, int(round(tx)) - rad_px)
    px1 = min(w, int(round(tx)) + rad_px + 1)
    py0 = max(0, int(round(ty)) - rad_px)
    py1 = min(h, int(round(ty)) + rad_px + 1)
    if px1 <= px0 or py1 <= py0:
        return
    py_g, px_g = np.mgrid[py0:py1, px0:px1].astype(np.float32)
    dx = px_g - tx
    dy = py_g - ty
    d2 = dx * dx + dy * dy
    s2 = s * s
    win = 1.0 - smoothstep(0.58, 0.98, np.sqrt(d2) / float(max(1, rad_px)))
    g_core = np.exp(-d2 / (s2 * 2.0)) * 1.45
    g_halo = np.exp(-d2 / (s2 * 18.0)) * 0.65
    g_wide = np.exp(-d2 / (s2 * 85.0)) * (0.22 * diag_mix) * win
    sp_h = np.exp(-(dx * dx) / (s2 * 80.0) - (dy * dy) / (s2 * 1.2)) * 0.55
    sp_v = np.exp(-(dy * dy) / (s2 * 80.0) - (dx * dx) / (s2 * 1.2)) * 0.55
    d45a = (dx + dy) * 0.70710678
    d45b = (dx - dy) * 0.70710678
    sp_diag = (
        np.exp(-(d45a * d45a) / (s2 * 38.0) - (d45b * d45b) / (s2 * 0.95))
        + np.exp(-(d45b * d45b) / (s2 * 38.0) - (d45a * d45a) / (s2 * 0.95))
    ) * (0.26 * diag_mix)
    flare = (g_core + g_halo + sp_h + sp_v + sp_diag) * strength * win
    frame_f32[py0:py1, px0:px1] += g_wide[:, :, None] * strength * np.array([185.0, 220.0, 255.0], dtype=np.float32)
    frame_f32[py0:py1, px0:px1] += flare[:, :, None] * np.array([248.0, 252.0, 255.0], dtype=np.float32)


def apply_star_flare_u8(frame_u8: np.ndarray, tx: float, ty: float,
                        h_full: int, strength: float = 1.0, diag_mix: float = 0.0,
                        radius_mult: float = 24.0) -> None:
    """In-place patch-scoped windowed star flare on uint8 full frame (fast & zero clipping)."""
    h, w = frame_u8.shape[:2]
    s = max(3.0, h_full * 0.0058)
    rad_px = int(math.ceil(s * radius_mult))
    px0 = max(0, int(round(tx)) - rad_px)
    px1 = min(w, int(round(tx)) + rad_px + 1)
    py0 = max(0, int(round(ty)) - rad_px)
    py1 = min(h, int(round(ty)) + rad_px + 1)
    if px1 <= px0 or py1 <= py0:
        return
    patch = frame_u8[py0:py1, px0:px1].astype(np.float32)
    add_star_flare_xy(patch, tx - px0, ty - py0, h_full, strength=strength, diag_mix=diag_mix, radius_mult=radius_mult)
    frame_u8[py0:py1, px0:px1] = np.clip(patch, 0.0, 255.0).astype(np.uint8)


def add_continuous_star_flare(frame_f32: np.ndarray, cx: float, cy: float,
                              ang_deg: float, ring_r_mid: float, h_full: int,
                              strength: float = 1.0, diag_mix: float = 1.0) -> None:
    """Star flare positioned clockwise along a ring (0 deg = 12 o'clock)."""
    rad = math.radians(ang_deg)
    tx = cx + ring_r_mid * math.sin(rad)
    ty = cy - ring_r_mid * math.cos(rad)
    add_star_flare_xy(frame_f32, tx, ty, h_full, strength=strength, diag_mix=diag_mix)


def composite_glow_roi(roi_u8: np.ndarray, sdf: np.ndarray, h_full: int,
                       tip_local_xy=None, boost: float = 1.0) -> np.ndarray:
    f = roi_u8.astype(np.float32)
    core = np.clip(0.5 - sdf / 1.15, 0.0, 1.0)
    pos = np.maximum(0.0, sdf)
    pos2 = pos * pos
    sig_t = max(2.6, h_full * 0.0046)
    sig_w = max(10.0, h_full * 0.018)
    sig_s = max(5.2, h_full * 0.009)
    g_tight = np.exp(-pos2 / (sig_t * sig_t))
    g_wide = np.exp(-pos2 / (sig_w * sig_w))
    shadow = np.exp(-pos2 / (sig_s * sig_s))
    f *= (1.0 - shadow[:, :, None] * 0.48)
    f += g_wide[:, :, None] * (0.18 * boost) * np.array([185.0, 215.0, 255.0], dtype=np.float32)
    f += g_tight[:, :, None] * (0.52 * boost) * np.array([232.0, 242.0, 255.0], dtype=np.float32)
    f = f * (1.0 - core[:, :, None]) + core[:, :, None] * 255.0
    if tip_local_xy is not None:
        add_star_flare_xy(f, tip_local_xy[0], tip_local_xy[1], h_full, strength=1.0, diag_mix=0.0)
    return np.clip(f, 0.0, 255.0).astype(np.uint8)


def warp_circle_lock(src_rgb: np.ndarray, src_cx_frac: float, src_cy_frac: float, src_r_frac: float,
                     dst_cx: float, dst_cy: float, dst_r: float, out_w: int, out_h: int,
                     flip_x: bool = False, space_black: bool = False):
    """Map a normalized circular subject onto exact screen circle (dst_cx, dst_cy, dst_r)."""
    img = cv2.flip(src_rgb, 1) if flip_x else src_rgb
    sh, sw = img.shape[:2]
    cx_f = (1.0 - src_cx_frac) if flip_x else src_cx_frac
    scx, scy, sr = cx_f * sw, src_cy_frac * sh, src_r_frac * sh
    scale = dst_r / max(1e-4, sr)
    tx = dst_cx - scx * scale
    ty = dst_cy - scy * scale
    bbox = (tx, ty, tx + sw * scale, ty + sh * scale)
    if not space_black:
        assert bbox[0] <= 0.5 and bbox[2] >= out_w - 0.5 and bbox[1] <= 0.5 and bbox[3] >= out_h - 0.5, (
            f"NOT full-bleed! scale={scale:.4f}, bbox={[round(v, 1) for v in bbox]} for {out_w}x{out_h}"
        )
    M = np.array([[scale, 0.0, tx], [0.0, scale, ty]], dtype=np.float32)
    bmode = cv2.BORDER_CONSTANT if space_black else cv2.BORDER_REPLICATE
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LANCZOS4, borderMode=bmode, borderValue=(0, 0, 0))
    return warped, scale, bbox


def build_caption_rgba(w: int, h: int, title_cn: str, title_en: str,
                       font_cn: str = "C:/Windows/Fonts/msyhbd.ttc",
                       font_en: str = "C:/Windows/Fonts/segoeui.ttf"):
    strip_h = int(round(h * 0.22))
    ov = Image.new("RGBA", (w, strip_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for fp in (font_cn, "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simsun.ttc"):
        if os.path.exists(fp):
            font_cn = fp
            break
    try:
        f_cn = ImageFont.truetype(font_cn, max(18, int(round(h * 0.036))))
        f_en = ImageFont.truetype(font_en, max(11, int(round(h * 0.017))))
    except Exception:
        f_cn = f_en = ImageFont.load_default()
    cn_s = "  ".join(list(title_cn))
    en_s = " ".join(list(title_en))
    bc = d.textbbox((0, 0), cn_s, font=f_cn)
    be = d.textbbox((0, 0), en_s, font=f_en)
    cw, ch, ew = bc[2] - bc[0], bc[3] - bc[1], be[2] - be[0]
    y_rel = int(round(strip_h * 0.30))
    sh = max(1, int(round(h / 720.0)))
    for dx, dy in ((0, sh * 2), (sh, sh), (-sh, sh)):
        d.text(((w - cw) * 0.5 + dx, y_rel + dy), cn_s, fill=(0, 0, 0, 200), font=f_cn)
    d.text(((w - cw) * 0.5, y_rel), cn_s, fill=(252, 253, 255, 255), font=f_cn)
    y_en = y_rel + ch + int(round(h * 0.013))
    for dx, dy in ((0, sh), (sh, sh)):
        d.text(((w - ew) * 0.5 + dx, y_en + dy), en_s, fill=(0, 0, 0, 195), font=f_en)
    d.text(((w - ew) * 0.5, y_en), en_s, fill=(228, 236, 248, 240), font=f_en)
    return np.asarray(ov, dtype=np.float32), h - strip_h


def apply_bottom_scrim(frame_f32: np.ndarray, scrim_a: np.ndarray) -> np.ndarray:
    sh = scrim_a.shape[0]
    frame_f32[-sh:, :, :] *= (1.0 - scrim_a)
    return frame_f32


class LockedFlowVideoSource:
    """FFmpeg pipe MP4 decoder with single-pass Lanczos4 linear drift & zoom stabilization."""

    def __init__(self, vid_path: str, profile: dict, win_start_f: int, win_end_f: int,
                 fps: int, w: int, h: int, outer_r_px_60: float = 0.0):
        self.vid_path = vid_path
        self.profile = profile
        self.win_start_f = int(win_start_f)
        self.win_end_f = int(win_end_f)
        self.fps = int(fps)
        self.w = int(w)
        self.h = int(h)
        self.proc = None
        self.last_rgb = None
        self.cur_idx = -1
        self.dec_w = 0
        self.dec_h = 0
        self.space_alpha = None
        if profile.get("space_black") and outer_r_px_60 > 1.0:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            dist = np.hypot(xx - w * 0.5, yy - h * 0.5)
            t = np.clip((dist - 1.07 * outer_r_px_60) / max(1.0, 0.17 * outer_r_px_60), 0.0, 1.0)
            self.space_alpha = 0.5 * (1.0 + np.cos(np.pi * t))

    def open(self):
        if self.proc is not None:
            return
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "json", self.vid_path],
            capture_output=True, text=True, check=True,
        )
        st = json.loads(r.stdout)["streams"][0]
        self.dec_w, self.dec_h = int(st["width"]), int(st["height"])
        t_start = float(self.profile.get("t_start", 0.0))
        dur_req = (self.win_end_f - self.win_start_f + 8) / float(self.fps)
        cmd = [
            "ffmpeg", "-loglevel", "error", "-i", self.vid_path,
            "-ss", f"{t_start:.3f}", "-t", f"{dur_req:.3f}",
            "-vf", f"fps={self.fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.cur_idx = -1

    def get_frame(self, f_idx: int) -> np.ndarray:
        target = max(0, f_idx - self.win_start_f)
        if self.proc is None:
            self.open()
        need = self.dec_w * self.dec_h * 3
        while self.cur_idx < target:
            buf = self.proc.stdout.read(need)
            if len(buf) == need:
                self.last_rgb = np.frombuffer(buf, dtype=np.uint8).reshape((self.dec_h, self.dec_w, 3))
            elif self.last_rgb is None:
                self.last_rgb = np.zeros((self.dec_h, self.dec_w, 3), dtype=np.uint8)
            self.cur_idx += 1
        t_clip = target / float(self.fps)
        p = self.profile
        s_cur = float(p.get("s_fix", 1.0)) / (1.0 + float(p.get("zoom_rate", 0.0)) * t_clip)
        dx_c = float(p.get("dx0", 0.0)) + float(p.get("vx", 0.0)) * t_clip
        dy_c = float(p.get("dy0", 0.0)) + float(p.get("vy", 0.0)) * t_clip
        base_sx = self.w / float(self.dec_w)
        base_sy = self.h / float(self.dec_h)
        dcx = float(p.get("dcx_1080", 960.0))
        dcy = float(p.get("dcy_1080", 540.0))
        tx = (dcx - (dcx + dx_c) * s_cur) * base_sx
        ty = (dcy - (dcy + dy_c) * s_cur) * base_sy
        M = np.array([[base_sx * s_cur, 0.0, tx], [0.0, base_sy * s_cur, ty]], dtype=np.float32)
        bmode = cv2.BORDER_CONSTANT if p.get("space_black") else cv2.BORDER_REPLICATE
        warped = cv2.warpAffine(
            self.last_rgb.astype(np.float32), M, (self.w, self.h),
            flags=cv2.INTER_LANCZOS4, borderMode=bmode, borderValue=(0, 0, 0),
        )
        if self.space_alpha is not None:
            warped *= self.space_alpha[:, :, None]
        return np.clip(warped, 0.0, 255.0)

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
                self.proc.terminate()
                self.proc.wait(timeout=2)
            except Exception:
                pass
            self.proc = None


class ContinuousMetallicFinaleRenderer:
    """Brand-agnostic 3D chamfered brushed metallic logo reveal with C1 continuous star glint."""

    def __init__(self, w: int, h: int, logo_rgba_or_path, logo_outer_ratio: float,
                 diameter_ratio: float, f_start: int, f_end: int, omega_pre_deg: float,
                 palette: str = "titanium_silver", tagline_cn: str = "", tagline_en: str = "",
                 glint_exp: float = 1.45, ring_mid_ratio: float = 0.972,
                 tagline_fade=(26, 56)):
        self.w = int(w)
        self.h = int(h)
        self.cx = w * 0.5
        self.cy = h * 0.5
        self.ring_d = h * diameter_ratio
        self.ring_r = self.ring_d * 0.5
        self.ring_r_mid = self.ring_r * ring_mid_ratio
        self.f_start = int(f_start)
        self.f_end = int(f_end)
        self.omega_pre = float(omega_pre_deg)
        self.glint_exp = float(glint_exp)
        self.pal = METALLIC_PALETTES[palette]
        self.tag_fade = tagline_fade

        self.roi_sz = int(round(self.ring_d * 2.25))
        if self.roi_sz % 2 == 1:
            self.roi_sz += 1
        self.x0 = int(round(self.cx - self.roi_sz * 0.5))
        self.y0 = int(round(self.cy - self.roi_sz * 0.5))
        self.x1 = self.x0 + self.roi_sz
        self.y1 = self.y0 + self.roi_sz

        if isinstance(logo_rgba_or_path, str):
            im_logo = Image.open(logo_rgba_or_path).convert("RGBA")
        else:
            im_logo = logo_rgba_or_path.convert("RGBA")

        ss = 2
        logo_canvas_px = int(round((self.ring_d / logo_outer_ratio) * ss))
        im_rs = im_logo.resize((logo_canvas_px, logo_canvas_px), Image.LANCZOS)
        ss_sz = self.roi_sz * ss
        canvas = Image.new("RGBA", (ss_sz, ss_sz), (0, 0, 0, 0))
        paste_pos = (ss_sz - logo_canvas_px) // 2
        canvas.paste(im_rs, (paste_pos, paste_pos), im_rs)
        alpha_ss = np.asarray(canvas, dtype=np.float32)[:, :, 3] / 255.0

        dist_in = distance_transform_edt(alpha_ss > 0.35).astype(np.float32)
        bevel_w = max(2.8, self.ring_d * 0.011 * ss)
        height = gaussian_filter(1.0 - np.exp(-((dist_in / bevel_w) ** 1.35)), sigma=max(0.9, 0.0022 * self.ring_d * ss))
        gy, gx = np.gradient(height)
        slope = 2.6 * bevel_w / max(1.0, ss * 1.4)
        nx_ss, ny_ss, nz_ss = -gx * slope, -gy * slope, np.ones_like(gx)
        nlen = np.sqrt(nx_ss ** 2 + ny_ss ** 2 + nz_ss ** 2) + 1e-6

        self.alpha = cv2.resize(alpha_ss, (self.roi_sz, self.roi_sz), interpolation=cv2.INTER_AREA)
        self.nx = cv2.resize(nx_ss / nlen, (self.roi_sz, self.roi_sz), interpolation=cv2.INTER_AREA)
        self.ny = cv2.resize(ny_ss / nlen, (self.roi_sz, self.roi_sz), interpolation=cv2.INTER_AREA)
        self.nz = cv2.resize(nz_ss / nlen, (self.roi_sz, self.roi_sz), interpolation=cv2.INTER_AREA)
        n2 = np.sqrt(self.nx ** 2 + self.ny ** 2 + self.nz ** 2) + 1e-6
        self.nx /= n2
        self.ny /= n2
        self.nz /= n2

        yy, xx = np.mgrid[0:self.roi_sz, 0:self.roi_sz].astype(np.float32)
        self.dx = xx - self.roi_sz * 0.5
        self.dy = yy - self.roi_sz * 0.5
        self.r_roi = np.hypot(self.dx, self.dy)

        rng = np.random.default_rng(42)
        noise = rng.normal(0.0, 1.0, (self.roi_sz, self.roi_sz)).astype(np.float32)
        brush = gaussian_filter(noise, sigma=(0.45, max(8.0, self.roi_sz * 0.045)))
        self.brush = np.clip((brush / (np.std(brush) + 1e-6)) * 0.032, -0.07, 0.07)

        vn = self.dy / max(1.0, self.ring_r)
        self.base_grad = 0.52 - 0.16 * vn + 0.09 * np.sin(vn * 3.8 + 0.4)
        self.soft_halo = gaussian_filter(self.alpha, sigma=max(6.0, self.ring_d * 0.06))
        self.tight_halo = gaussian_filter(self.alpha, sigma=max(2.0, self.ring_d * 0.015))

        octaves = [(4, 4, 0.42), (8, 8, 0.30), (16, 16, 0.18), (32, 32, 0.10)]
        self.mist_a = np.clip((make_periodic_fbm(self.roi_sz, self.roi_sz, octaves, seed=7) - 0.36) / 0.58, 0.0, 1.0) ** 1.45
        self.mist_b = np.clip((make_periodic_fbm(self.roi_sz, self.roi_sz, octaves, seed=19) - 0.36) / 0.58, 0.0, 1.0) ** 1.45
        ring_band = np.exp(-((self.r_roi - self.ring_r * 1.05) ** 2) / max(1.0, (self.ring_r * 0.56) ** 2))
        inner_soft = np.exp(-(self.r_roi ** 2) / max(1.0, (self.ring_r * 1.15) ** 2))
        self.mist_mask = np.clip(0.85 * ring_band + 0.45 * inner_soft, 0.0, 1.0)

        self.tagline_rgba = None
        self.tag_y0 = int(round(self.cy + self.ring_r + self.h * 0.055))
        if tagline_cn or tagline_en:
            strip_h = int(round(h * 0.16))
            strip = Image.new("RGBA", (w, strip_h), (0, 0, 0, 0))
            dt = ImageDraw.Draw(strip)
            f_cn_p = "C:/Windows/Fonts/msyh.ttc" if os.path.exists("C:/Windows/Fonts/msyh.ttc") else "C:/Windows/Fonts/simsun.ttc"
            f_en_p = "C:/Windows/Fonts/segoeui.ttf"
            try:
                f_cn = ImageFont.truetype(f_cn_p, max(14, int(round(h * 0.031))))
                f_en = ImageFont.truetype(f_en_p, max(10, int(round(h * 0.0155))))
            except Exception:
                f_cn = f_en = ImageFont.load_default()
            y_cur = int(strip_h * 0.12)
            if tagline_cn:
                bc = dt.textbbox((0, 0), tagline_cn, font=f_cn)
                dt.text(((w - (bc[2] - bc[0])) * 0.5, y_cur), tagline_cn, fill=(238, 244, 252, 255), font=f_cn)
                y_cur += (bc[3] - bc[1]) + int(round(h * 0.018))
            if tagline_en:
                en_s = "    ".join(" ".join(list(word)) for word in tagline_en.split())
                be = dt.textbbox((0, 0), en_s, font=f_en)
                dt.text(((w - (be[2] - be[0])) * 0.5, y_cur), en_s, fill=(192, 204, 220, 245), font=f_en)
            self.tagline_rgba = np.asarray(strip, dtype=np.float32)

    def glint_angle_deg(self, f_idx: int) -> float:
        n_fin = max(1, self.f_end - self.f_start - 1)
        span = self.omega_pre * n_fin / self.glint_exp
        u = max(0.0, min(1.0, (f_idx - self.f_start) / float(n_fin)))
        return span * (1.0 - (1.0 - u) ** self.glint_exp)

    def glint_strength(self, f_idx: int) -> float:
        dt = max(0.0, float(f_idx - self.f_start))
        u = max(0.0, min(1.0, dt / max(1.0, float(self.f_end - self.f_start - 1))))
        sparkle = 0.14 * math.exp(-((dt - 2.0) / 7.0) ** 2)
        base = 1.00 * math.exp(-dt / 22.0) + 0.86 * (1.0 - math.exp(-dt / 22.0))
        tail = 1.0 - 0.25 * ease_in_out_sine(max(0.0, (u - 0.82) / 0.18))
        return (base + sparkle) * tail

    def render_frame(self, f_idx: int, draw_glint: bool = True) -> np.ndarray:
        frame = np.zeros((self.h, self.w, 3), dtype=np.float32)
        u = max(0.0, min(1.0, (f_idx - self.f_start) / max(1, self.f_end - self.f_start - 1)))
        ang_deg = self.glint_angle_deg(f_idx)
        rad = math.radians(ang_deg)
        gx = self.ring_r_mid * math.sin(rad)
        gy = -self.ring_r_mid * math.cos(rad)

        mist_fade = ease_out_cubic(min(1.0, max(0.0, (f_idx - (self.f_start + 6)) / 36.0)))
        if mist_fade > 0.01:
            ma = np.roll(np.roll(self.mist_a, int(round(-u * self.roi_sz * 0.06)), axis=0), int(round(u * self.roi_sz * 0.10)), axis=1)
            mb = np.roll(np.roll(self.mist_b, int(round(u * self.roi_sz * 0.05)), axis=0), int(round(-u * self.roi_sz * 0.07)), axis=1)
            g_prox = np.exp(-((self.dx - gx) ** 2 + (self.dy - gy) ** 2) / max(1.0, (self.ring_r * 0.95) ** 2))
            mist = (ma * 0.6 + mb * 0.4) * self.mist_mask * (0.65 + 0.55 * g_prox) * mist_fade
            frame[self.y0:self.y1, self.x0:self.x1] += mist[:, :, None] * 0.28 * np.array(self.pal["mist"], dtype=np.float32)

        intro_bloom = max(0.0, 1.0 - max(0, f_idx - self.f_start) / 18.0)
        frame[self.y0:self.y1, self.x0:self.x1] += self.soft_halo[:, :, None] * (0.14 + 0.35 * intro_bloom) * np.array(self.pal["halo"], dtype=np.float32)
        frame[self.y0:self.y1, self.x0:self.x1] += self.tight_halo[:, :, None] * (0.18 + 0.30 * intro_bloom) * np.array([220.0, 236.0, 255.0], dtype=np.float32)

        def _norm(vx, vy, vz):
            ln = math.sqrt(vx * vx + vy * vy + vz * vz)
            return vx / ln, vy / ln, vz / ln

        lx, ly, lz = _norm(math.sin(rad) * 0.72, -math.cos(rad) * 0.72 - 0.18, 0.68)
        l2x, l2y, l2z = _norm(-0.45, -0.70, 0.55)
        l3x, l3y, l3z = _norm(0.55, 0.65, 0.52)
        ndotl1 = np.clip(self.nx * lx + self.ny * ly + self.nz * lz, 0.0, 1.0)
        ndotl2 = np.clip(self.nx * l2x + self.ny * l2y + self.nz * l2z, 0.0, 1.0)
        ndotl3 = np.clip(self.nx * l3x + self.ny * l3y + self.nz * l3z, 0.0, 1.0)
        hx1, hy1, hz1 = _norm(lx, ly, lz + 1.0)
        hx2, hy2, hz2 = _norm(l2x, l2y, l2z + 1.0)
        spec1 = np.clip(self.nx * hx1 + self.ny * hy1 + self.nz * hz1, 0.0, 1.0) ** 34.0
        spec2 = np.clip(self.nx * hx2 + self.ny * hy2 + self.nz * hz2, 0.0, 1.0) ** 22.0
        fresnel = (1.0 - np.clip(self.nz, 0.0, 1.0)) ** 1.8
        sheen = np.exp(-((((self.dx - gx) * 0.8 + (self.dy - gy) * 0.6) / max(1.0, self.ring_r * 0.42)) ** 2)) * 0.42

        lum = np.clip(self.base_grad * 0.56 + self.brush + 0.30 * ndotl1 + 0.24 * ndotl2 + 0.16 * ndotl3 + 0.92 * spec1 + 0.48 * spec2 + 0.55 * fresnel + sheen, 0.10, 1.45)
        sc = np.array(self.pal["shadow"], dtype=np.float32)
        mc = np.array(self.pal["mid"], dtype=np.float32)
        hc = np.array(self.pal["hi"], dtype=np.float32)
        t_low = np.clip(lum / 0.62, 0.0, 1.0)[:, :, None]
        t_hi = np.clip((lum - 0.62) / 0.58, 0.0, 1.0)[:, :, None]
        metal = np.clip((sc * (1.0 - t_low) + mc * t_low) * (1.0 - t_hi) + hc * t_hi + intro_bloom * 55.0, 0.0, 255.0)

        a = self.alpha[:, :, None]
        roi = frame[self.y0:self.y1, self.x0:self.x1]
        frame[self.y0:self.y1, self.x0:self.x1] = np.clip(roi * (1.0 - a) + metal * a, 0.0, 255.0)

        if draw_glint:
            add_continuous_star_flare(frame, self.cx, self.cy, ang_deg, self.ring_r_mid, self.h, strength=self.glint_strength(f_idx), diag_mix=1.0)

        f_ts = self.f_start + self.tag_fade[0]
        f_te = self.f_start + self.tag_fade[1]
        if self.tagline_rgba is not None and f_idx >= f_ts:
            tp = ease_out_cubic((f_idx - f_ts) / max(1, f_te - f_ts))
            ty0 = self.tag_y0 + int(round((1.0 - tp) * self.h * 0.010))
            th, tw, _ = self.tagline_rgba.shape
            if 0 <= ty0 and ty0 + th <= self.h:
                ta = (self.tagline_rgba[:, :, 3:4] / 255.0) * tp
                frame[ty0:ty0 + th, 0:tw] = frame[ty0:ty0 + th, 0:tw] * (1.0 - ta) + self.tagline_rgba[:, :, :3] * ta

        return np.clip(frame, 0.0, 255.0).astype(np.uint8)


def verify_constant_speed_kinematics(macro_pts, outer_pts, omega_pre_deg: float, omega_post_deg: float,
                                     bowl_jump_px: float = 0.0, label: str = ""):
    """Assert constant tip speed (CV < 0.5%) & C1 handoff continuity."""
    m_ds = np.array([math.hypot(macro_pts[i][0] - macro_pts[i - 1][0], macro_pts[i][1] - macro_pts[i - 1][1]) for i in range(1, len(macro_pts))])
    o_ds = np.array([math.hypot(outer_pts[i][0] - outer_pts[i - 1][0], outer_pts[i][1] - outer_pts[i - 1][1]) for i in range(1, len(outer_pts))])
    m_cv = float(m_ds.std() / max(1e-9, m_ds.mean()))
    o_cv = float(o_ds.std() / max(1e-9, o_ds.mean()))
    print(f"[KINEMATICS{' ' + label if label else ''}] Macro CV={m_cv*100:.4f}% | Outer CV={o_cv*100:.4f}% | bowl_jump={bowl_jump_px:.4f}px | ω={omega_pre_deg:.4f}->{omega_post_deg:.4f}°/f")
    assert m_cv < 0.005, f"Macro CV too high: {m_cv}"
    assert o_cv < 0.005, f"Outer CV too high: {o_cv}"
    assert bowl_jump_px < 0.5, f"Bowl jump too high: {bowl_jump_px}"
    assert abs(omega_post_deg - omega_pre_deg) < 0.02, f"Handoff speed jump: {omega_pre_deg} -> {omega_post_deg}"
    return {"macro_cv": m_cv, "outer_cv": o_cv, "bowl_jump_px": bowl_jump_px}


def _run_self_test():
    print("=== geometry_core.py SELF-TEST ===")
    # 1) Zero-clip windowed star flare at 4K
    w, h = 3840, 2160
    canvas = np.zeros((h, w, 3), dtype=np.float32)
    tx, ty = 1997.0, 1514.2
    add_star_flare_xy(canvas, tx, ty, h, strength=1.0, diag_mix=1.0)
    rad_px = int(math.ceil(max(3.0, h * 0.0058) * 24.0))
    px0, px1 = int(round(tx)) - rad_px, int(round(tx)) + rad_px + 1
    py0, py1 = int(round(ty)) - rad_px, int(round(ty)) + rad_px + 1
    steps = {
        "L": float(np.abs(canvas[py0:py1, px0] - canvas[py0:py1, px0 - 1]).max()),
        "R": float(np.abs(canvas[py0:py1, px1] - canvas[py0:py1, px1 - 1]).max()),
        "T": float(np.abs(canvas[py0, px0:px1] - canvas[py0 - 1, px0:px1]).max()),
        "B": float(np.abs(canvas[py1, px0:px1] - canvas[py1 - 1, px0:px1]).max()),
    }
    print("  4K flare bbox edge max RGB step:", steps)
    assert max(steps.values()) == 0.0, f"Non-zero flare clip step: {steps}"

    # 2) Periodic fBm seam check
    m = make_periodic_fbm(256, 256, [(4, 4, 0.5), (8, 8, 0.3), (16, 16, 0.2)], seed=11)
    print(f"  Periodic fBM wrap seam X={float(np.max(np.abs(m[:, 0] - m[:, -1]))):.4f}, Y={float(np.max(np.abs(m[0, :] - m[-1, :]))):.4f}")

    # 3) Synthetic ring logo -> ContinuousMetallicFinaleRenderer smoke test (720p)
    logo = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(logo)
    d.ellipse([24, 24, 488, 488], outline=(255, 255, 255, 255), width=18)
    fin = ContinuousMetallicFinaleRenderer(
        1280, 720, logo, logo_outer_ratio=0.90, diameter_ratio=0.42,
        f_start=670, f_end=814, omega_pre_deg=360.0 / 166.0,
        palette="titanium_silver", tagline_cn="以 · 光 · 塑 · 界", tagline_en="DARE TO DREAM",
    )
    fr = fin.render_frame(765, draw_glint=True)
    assert fr.shape == (720, 1280, 3) and fr.dtype == np.uint8 and fr.max() > 240
    print(f"  Metallic finale render OK: shape={fr.shape} mean={fr.mean():.2f} max={fr.max()} ang765={fin.glint_angle_deg(765):.2f} deg")
    print("ALL SELF-TESTS PASSED.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _run_self_test()
