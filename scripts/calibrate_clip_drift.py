"""
Generalized 8s AI-video drift, scale-zoom, shake & motion-energy calibrator
for the `奔驰拆解` skill.

Features:
  - Sequential-read motion energy (MAD) & full-clip 4x4 cyan-ring contact sheet (--scan-grid)
  - Sliding-window vibration scan (--shake-scan): step_std & d2/d1 ratio to pick calmest t_start
  - ECC affine ROI tracking against optional clean 1920x1080 reference PNG (--ref)
  - Prints ready-to-paste FLOW_CLIP_PROFILES dict + minimum full-bleed s_fix

Example:
  python -B calibrate_clip_drift.py --video shot_01.mp4 --ref flow_v2_shot_01.png ^
    --cx 500.6 --cy 540.0 --r 153.1 --t-start 5.40 --dur 2.20 --scan-grid s01_grid.png --shake-scan
"""
import argparse
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw


def load_rgb_unicode(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def fit_line(ts, ys):
    ts = np.asarray(ts, dtype=np.float64)
    ys = np.asarray(ys, dtype=np.float64)
    if len(ts) < 2:
        return float(ys[0]), 0.0, 0.0
    A = np.column_stack([np.ones_like(ts), ts])
    coef, _, _, _ = np.linalg.lstsq(A, ys, rcond=None)
    rms = float(np.sqrt(np.mean((ys - A @ coef) ** 2)))
    return float(coef[0]), float(coef[1]), rms


def ecc_roi_track(ref_gray_h: np.ndarray, cur_gray_h: np.ndarray,
                  dcx_h: float, dcy_h: float, dr_h: float):
    H, W = ref_gray_h.shape
    pad = dr_h * 1.35
    x0 = max(0, int(round(dcx_h - pad)))
    x1 = min(W, int(round(dcx_h + pad)))
    y0 = max(0, int(round(dcy_h - pad)))
    y1 = min(H, int(round(dcy_h + pad)))
    tpl = ref_gray_h[y0:y1, x0:x1]
    img = cur_gray_h[y0:y1, x0:x1]
    rh, rw = tpl.shape
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    dist = np.hypot(xx + x0 - dcx_h, yy + y0 - dcy_h)
    mask = ((dist >= dr_h * 0.65) & (dist <= dr_h * 1.30)).astype(np.uint8) * 255
    warp = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4)
    try:
        cc, warp = cv2.findTransformECC(tpl, img, warp, cv2.MOTION_AFFINE, crit, inputMask=mask, gaussFiltSize=5)
    except cv2.error:
        warp = np.eye(2, 3, dtype=np.float32)
        try:
            cc, warp = cv2.findTransformECC(tpl, img, warp, cv2.MOTION_EUCLIDEAN, crit, gaussFiltSize=5)
        except cv2.error:
            return 0.0, 0.0, 1.0, -1.0
    a, b, tx = float(warp[0, 0]), float(warp[0, 1]), float(warp[0, 2])
    c, d, ty = float(warp[1, 0]), float(warp[1, 1]), float(warp[1, 2])
    s_est = 0.5 * (math.hypot(a, c) + math.hypot(b, d))
    lcx, lcy = dcx_h - x0, dcy_h - y0
    dx_1080 = (a * lcx + b * lcy + tx - lcx) * 2.0
    dy_1080 = (c * lcx + d * lcy + ty - lcy) * 2.0
    return dx_1080, dy_1080, s_est, float(cc)


def min_fullbleed_s_fix(dcx: float, dcy: float, dx0: float, vx: float, dy0: float, vy: float,
                        zoom_rate: float, dur: float, w: int = 1920, h: int = 1080) -> float:
    s_need = 1.0
    for k in range(11):
        t = dur * (k / 10.0)
        dx = dx0 + vx * t
        dy = dy0 + vy * t
        s_t = max(
            1.0,
            dcx / max(1.0, dcx + dx),
            (w - dcx) / max(1.0, w - dcx - dx),
            dcy / max(1.0, dcy + dy),
            (h - dcy) / max(1.0, h - dcy - dy),
        )
        s_need = max(s_need, s_t * (1.0 + max(0.0, zoom_rate) * t))
    return round(s_need + 0.003, 4)


def save_scan_grid(frames_rgb, fps: float, cx: float, cy: float, r: float, out_path: str):
    n = len(frames_rgb)
    if n == 0:
        return
    h, w = frames_rgb[0].shape[:2]
    gw, gh = 480, 270
    sx, sy = gw / float(w), gh / float(h)
    canvas = Image.new("RGB", (gw * 4, gh * 4), (0, 0, 0))
    for k in range(16):
        fi = min(n - 1, int(round((k / 15.0) * (n - 1))))
        im = Image.fromarray(frames_rgb[fi]).resize((gw, gh), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        ccx, ccy, crr = cx * sx, cy * sy, r * sx
        d.ellipse([ccx - crr, ccy - crr, ccx + crr, ccy + crr], outline=(0, 255, 255), width=2)
        d.line([ccx - 8, ccy, ccx + 8, ccy], fill=(0, 255, 255), width=1)
        d.line([ccx, ccy - 8, ccx, ccy + 8], fill=(0, 255, 255), width=1)
        txt = f"t={fi / fps:.2f}s (f{fi})"
        d.rectangle([4, 4, 4 + len(txt) * 8 + 12, 26], fill=(0, 0, 0))
        d.text((8, 8), txt, fill=(255, 255, 0))
        canvas.paste(im, ((k % 4) * gw, (k // 4) * gh))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    canvas.save(out_path)
    print(f"Saved 4x4 scan grid: {out_path}")


def run_shake_scan(grays_half, fps: float, cx: float, cy: float, r: float, win_sec: float):
    """Measure frame-to-frame ROI shift jitter (step_std) & smoothness ratio (d2/d1)."""
    H, W = grays_half[0].shape
    pad = r * 0.5 * 1.25
    x0, x1 = max(0, int(round(cx * 0.5 - pad))), min(W, int(round(cx * 0.5 + pad)))
    y0, y1 = max(0, int(round(cy * 0.5 - pad))), min(H, int(round(cy * 0.5 + pad)))
    hann = cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F)

    dxs, dys, d1s, d2s = [], [], [], []
    for i in range(1, len(grays_half)):
        a = grays_half[i - 1][y0:y1, x0:x1].astype(np.float32)
        b = grays_half[i][y0:y1, x0:x1].astype(np.float32)
        (dx, dy), _ = cv2.phaseCorrelate(a * hann, b * hann)
        dxs.append(dx * 2.0)
        dys.append(dy * 2.0)
        d1s.append(float(np.mean(np.abs(b - a))))
        if i >= 2:
            c = grays_half[i - 2][y0:y1, x0:x1].astype(np.float32)
            d2s.append(float(np.mean(np.abs(b - c))))
        else:
            d2s.append(d1s[-1])

    win_f = max(12, int(round(win_sec * fps)))
    print(f"\n=== SHAKE / SMOOTHNESS SCAN (window={win_sec:.2f}s / {win_f}f) ===")
    step = max(6, int(round(0.5 * fps)))
    for i0 in range(0, max(1, len(dxs) - win_f + 1), step):
        i1 = min(len(dxs), i0 + win_f)
        sx = float(np.std(dxs[i0:i1]))
        sy = float(np.std(dys[i0:i1]))
        r21 = float(np.mean(d2s[i0:i1]) / max(1e-5, np.mean(d1s[i0:i1])))
        tag = "SMOOTH" if (max(sx, sy) < 0.15 and r21 > 1.30) else ("SHAKY!" if (max(sx, sy) > 0.45 or r21 < 0.90) else "ok")
        print(f"  t={i0/fps:4.2f}..{i1/fps:4.2f}s | step_std=({sx:.3f},{sy:.3f})px | d2/d1={r21:.2f} | [{tag}]")


def main():
    ap = argparse.ArgumentParser(description="Calibrate drift, zoom, shake & motion energy for a circle-locked AI clip.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--cx", type=float, required=True, help="Target circle center X (1920x1080 space)")
    ap.add_argument("--cy", type=float, required=True, help="Target circle center Y (1920x1080 space)")
    ap.add_argument("--r", type=float, required=True, help="Target circle radius (1920x1080 space)")
    ap.add_argument("--ref", default=None, help="Optional clean 1920x1080 reference PNG")
    ap.add_argument("--t-start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=2.5)
    ap.add_argument("--scan-grid", default=None, help="Optional output PNG path for 4x4 8s cyan-ring grid")
    ap.add_argument("--shake-scan", action="store_true", help="Run sliding-window phaseCorrelate shake scan")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {args.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    frames_rgb, grays_half = [], []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        frames_rgb.append(rgb)
        grays_half.append(cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (960, 540), interpolation=cv2.INTER_AREA))
    cap.release()
    n_tot = len(frames_rgb)
    dur_tot = n_tot / fps
    h, w = frames_rgb[0].shape[:2]
    print(f"Video: {args.video} | {w}x{h} @{fps:.2f}fps | {n_tot}f ({dur_tot:.2f}s)")

    # Motion energy over requested window
    i_a = min(n_tot - 1, int(round((args.t_start + 0.25) * fps)))
    i_b = min(n_tot - 1, int(round((args.t_start + min(args.dur - 0.1, 1.25)) * fps)))
    mad_1s = float(np.mean(np.abs(frames_rgb[i_b].astype(np.float32) - frames_rgb[i_a].astype(np.float32))))
    print(f"Motion MAD ({i_a/fps:.2f}s -> {i_b/fps:.2f}s): {mad_1s:.2f}")

    if args.scan_grid:
        save_scan_grid(frames_rgb, fps, args.cx, args.cy, args.r, args.scan_grid)

    if args.shake_scan:
        run_shake_scan(grays_half, fps, args.cx, args.cy, args.r, min(args.dur, max(1.0, dur_tot - 0.5)))

    # ECC drift/zoom fit relative to --ref (or t_start frame)
    if args.ref:
        ref_rgb = load_rgb_unicode(args.ref)
        ref_gray_h = cv2.resize(cv2.cvtColor(ref_rgb, cv2.COLOR_RGB2GRAY), (960, 540), interpolation=cv2.INTER_AREA)
        ref_tag = os.path.basename(args.ref)
    else:
        i0 = min(n_tot - 1, int(round(args.t_start * fps)))
        ref_gray_h = grays_half[i0]
        ref_tag = f"video@t={args.t_start:.2f}s"

    ts, dxs, dys, ss, ccs = [], [], [], [], []
    n_pts = 7
    for k in range(n_pts):
        t_rel = (args.dur * k) / float(n_pts - 1)
        t_abs = min(dur_tot - 1.0 / fps, args.t_start + t_rel)
        fi = min(n_tot - 1, int(round(t_abs * fps)))
        dx, dy, sc, cc = ecc_roi_track(ref_gray_h, grays_half[fi], args.cx * 0.5, args.cy * 0.5, args.r * 0.5)
        ts.append(t_rel)
        dxs.append(dx)
        dys.append(dy)
        ss.append(sc)
        ccs.append(cc)

    dx0, vx, rx_rms = fit_line(ts, dxs)
    dy0, vy, ry_rms = fit_line(ts, dys)
    s0, vs, rs_rms = fit_line(ts, ss)
    zoom_rate = round(vs / max(1e-4, s0), 5)
    s_fix = min_fullbleed_s_fix(args.cx, args.cy, dx0, vx, dy0, vy, zoom_rate, args.dur, w, h)

    print(f"\n=== ECC DRIFT CALIBRATION vs {ref_tag} (t={args.t_start:.2f}..{args.t_start+args.dur:.2f}s) ===")
    print(f"  CC range: [{min(ccs):.3f}, {max(ccs):.3f}] | RMS: x={rx_rms:.2f}px y={ry_rms:.2f}px s={rs_rms:.4f}")
    print(
        f'  Recommended profile: {{"t_start": {args.t_start:.2f}, "dcx_1080": {args.cx:.1f}, "dcy_1080": {args.cy:.1f}, '
        f'"dx0": {dx0:.2f}, "vx": {vx:.3f}, "dy0": {dy0:.2f}, "vy": {vy:.3f}, '
        f'"s_fix": {s_fix:.4f}, "zoom_rate": {zoom_rate:.5f}, "space_black": False}}'
    )


if __name__ == "__main__":
    main()
