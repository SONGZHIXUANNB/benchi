"""
4K Master Audit & QA Sheet Exporter for the `奔驰拆解` skill.

Verifies container/stream metadata via ffprobe, exports:
  - qa_4k_finale_crop.png     (native center crop around 3D emblem + tagline)
  - qa_4k_p1_to_p2_3x3.png    (3x3 handoff continuity strip)
  - qa_4k_keyshots_2x3.png    (up to 6 keyshots contact sheet)
and optionally measures exact RGB jump across star-flare bounding boxes.

Example:
  python -B audit_4k_master.py --mp4 bodor_v3_master_4k.mp4 --out-dir _qa_4k ^
    --finale-frame 765 --handoff-frames "665,670,674,680,688,696,706,725,765" ^
    --keyshot-frames "S01:45,S02:96,S04:215,S05:305,S07:435,S08:545"
"""
import argparse
import json
import math
import os
import subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw


def run_ffprobe(mp4_path: str):
    r = subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "format=duration,size,bit_rate",
         "-show_entries", "stream=codec_name,codec_type,profile,width,height,r_frame_rate,nb_frames,pix_fmt,sample_rate,channels,bit_rate",
         "-of", "json", mp4_path],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)
    fmt = info.get("format", {})
    sz_mb = float(fmt.get("size", 0)) / (1024 * 1024)
    print(f"=== FFPROBE: {os.path.basename(mp4_path)} ({sz_mb:.2f} MB, {float(fmt.get('duration', 0)):.3f}s) ===")
    for s in info.get("streams", []):
        if s.get("codec_type") == "video":
            mbps = float(s.get("bit_rate", 0)) / 1e6
            print(f"  VIDEO: {s.get('codec_name')} ({s.get('profile')}) {s.get('width')}x{s.get('height')} {s.get('pix_fmt')} @ {s.get('r_frame_rate')} | {s.get('nb_frames')}f | {mbps:.2f} Mbps")
        elif s.get("codec_type") == "audio":
            kbps = float(s.get("bit_rate", 0)) / 1e3
            print(f"  AUDIO: {s.get('codec_name')} ({s.get('profile')}) {s.get('sample_rate')}Hz {s.get('channels')}ch | {kbps:.1f} kbps")
    return info


def grab_rgb(cap: cv2.VideoCapture, fi: int) -> np.ndarray:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, bgr = cap.read()
    if not ok:
        raise RuntimeError(f"Failed to read frame {fi}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def draw_label(im: Image.Image, text: str, color=(255, 255, 0)) -> Image.Image:
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 8 + len(text) * 9 + 18, 36], fill=(0, 0, 0))
    d.text((14, 14), text, fill=color)
    return im


def check_flare_box(rgb: np.ndarray, tx: float, ty: float, r_box: int, tag: str):
    f = rgb.astype(np.float32)
    h, w = f.shape[:2]
    px0, px1 = max(1, int(round(tx)) - r_box), min(w - 2, int(round(tx)) + r_box + 1)
    py0, py1 = max(1, int(round(ty)) - r_box), min(h - 2, int(round(ty)) + r_box + 1)
    print(f"  [{tag} r={r_box}] bbox x=[{px0}..{px1}] y=[{py0}..{py1}]:")
    print(f"    L mean {f[py0:py1, px0-1].mean():.2f} -> {f[py0:py1, px0].mean():.2f} | R mean {f[py0:py1, px1-1].mean():.2f} -> {f[py0:py1, px1].mean():.2f}")
    print(f"    T mean {f[py0-1, px0:px1].mean():.2f} -> {f[py0, px0:px1].mean():.2f} | B mean {f[py1-1, px0:px1].mean():.2f} -> {f[py1, px0:px1].mean():.2f}")


def main():
    ap = argparse.ArgumentParser(description="Audit 4K brand promo master and export Vision-QA contact sheets.")
    ap.add_argument("--mp4", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--finale-frame", type=int, default=765)
    ap.add_argument("--handoff-frames", default="665,670,674,680,688,696,706,725,765")
    ap.add_argument("--keyshot-frames", default="")
    ap.add_argument("--flare-check", default="", help="Optional 'frame,tx,ty' to inspect flare box RGB continuity")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    run_ffprobe(args.mp4)

    cap = cv2.VideoCapture(args.mp4)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    tw, th = 640, 360

    # 1) Handoff 3x3
    h_list = [int(x.strip()) for x in args.handoff_frames.split(",") if x.strip()]
    if h_list:
        cols = 3
        rows = math.ceil(len(h_list) / float(cols))
        g1 = Image.new("RGB", (tw * cols, th * rows), (0, 0, 0))
        for i, fi in enumerate(h_list):
            rgb = grab_rgb(cap, fi)
            im = Image.fromarray(rgb).resize((tw, th), Image.LANCZOS)
            draw_label(im, f"f={fi} ({fi / fps:.2f}s)", (0, 255, 255) if i == 1 else (255, 255, 0))
            g1.paste(im, ((i % cols) * tw, (i // cols) * th))
        p_h = os.path.join(args.out_dir, "qa_4k_p1_to_p2_3x3.png")
        g1.save(p_h)
        print(f"Saved: {p_h}")

    # 2) Native center crop of finale frame
    fin_rgb = grab_rgb(cap, args.finale_frame)
    fh, fw = fin_rgb.shape[:2]
    cx, cy = fw // 2, fh // 2
    hw, hh = int(round(fw * 0.25)), int(round(fh * 0.37))
    y0 = max(0, cy - int(round(fh * 0.278)))
    y1 = min(fh, y0 + 2 * hh)
    x0 = max(0, cx - hw)
    x1 = min(fw, cx + hw)
    crop = Image.fromarray(fin_rgb[y0:y1, x0:x1])
    if crop.width > 1440:
        crop = crop.resize((1440, int(round(1440 * crop.height / crop.width))), Image.LANCZOS)
    p_fin = os.path.join(args.out_dir, "qa_4k_finale_crop.png")
    crop.save(p_fin)
    print(f"Saved: {p_fin} (source bbox x=[{x0}..{x1}], y=[{y0}..{y1}])")

    # 3) Keyshots 2x3
    if args.keyshot_frames.strip():
        pairs = [p.strip() for p in args.keyshot_frames.split(",") if ":" in p]
        if pairs:
            cols = 3
            rows = math.ceil(len(pairs) / float(cols))
            g2 = Image.new("RGB", (tw * cols, th * rows), (0, 0, 0))
            for i, pair in enumerate(pairs):
                nm, f_str = pair.split(":", 1)
                fi = int(f_str.strip())
                rgb = grab_rgb(cap, fi)
                im = Image.fromarray(rgb).resize((tw, th), Image.LANCZOS)
                draw_label(im, f"{nm.strip()} f={fi} ({fi / fps:.2f}s)")
                g2.paste(im, ((i % cols) * tw, (i // cols) * th))
            p_k = os.path.join(args.out_dir, "qa_4k_keyshots_2x3.png")
            g2.save(p_k)
            print(f"Saved: {p_k}")

    # 4) Optional flare boundary continuity audit
    if args.flare_check.strip():
        parts = [p.strip() for p in args.flare_check.split(",")]
        if len(parts) == 3:
            ff, tx, ty = int(parts[0]), float(parts[1]), float(parts[2])
            fr = grab_rgb(cap, ff)
            s = max(3.0, fr.shape[0] * 0.0058)
            print(f"=== FLARE BOUNDARY CHECK (f={ff}, tx={tx:.1f}, ty={ty:.1f}, s={s:.2f}) ===")
            check_flare_box(fr, tx, ty, int(math.ceil(s * 10.5)), "old_10.5s")
            check_flare_box(fr, tx, ty, int(math.ceil(s * 24.0)), "new_24.0s")

    cap.release()


if __name__ == "__main__":
    main()
