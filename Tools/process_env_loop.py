"""
Deck of Veils — Seamless Environment Video Loop Processor (Permanent Tool)

Converts locked-camera AI environment videos (e.g. 10s @ 24fps from Veo/Gemini)
into mathematically seamless, zero-seam, muted H.264 loops compatible with both
Windows and Android Unity VideoPlayer.

Algorithm:
  Cyclic Tail-to-Head S-Curve Crossfade (default 1.50s / 36 frames):
  - Output[0 .. M-K-1]   = Raw[K .. N-K-1]  (100% crisp untouched original frames)
  - Output[M-K .. M-1]   = SmoothStep blend of Raw[N-K .. N-1] -> Raw[0 .. K-1]
  Result: Output[M-1] lands directly on Raw[K-1], and Output[0] is Raw[K],
  guaranteeing single-frame consecutive motion across the loop boundary.
"""

import argparse
import os
import subprocess
import sys
import numpy as np
import imageio.v2 as imageio
import imageio_ffmpeg


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def process_seamless_loop(
    input_path: str,
    output_path: str,
    overlap_sec: float = 1.5,
    trim_start_sec: float = 0.0,
    trim_end_sec: float = 0.0,
    crf: int = 18,
) -> dict:
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input video not found: {input_path}")

    reader = imageio.get_reader(input_path, "ffmpeg")
    meta = reader.get_meta_data()
    fps = float(meta.get("fps", 24.0))
    frames = [frame for frame in reader]
    reader.close()

    start_f = int(round(trim_start_sec * fps)) if trim_start_sec > 0.0 else 0
    end_f = int(round(trim_end_sec * fps)) if trim_end_sec > 0.0 else len(frames)
    start_f = max(0, min(start_f, len(frames) - 30))
    end_f = max(start_f + 30, min(end_f, len(frames)))
    frames = frames[start_f:end_f]

    n = len(frames)
    h, w = frames[0].shape[:2]
    orig_seam = float(np.abs(frames[0].astype(np.float32) - frames[-1].astype(np.float32)).mean())

    k = int(round(overlap_sec * fps))
    k = max(6, min(k, n // 3))
    m = n - k

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{w}x{h}",
        "-pix_fmt", "rgb24",
        "-r", f"{fps:.6f}",
        "-i", "-",
        "-an",
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-profile:v", "high",
        "-level", "4.1",
        "-movflags", "+faststart",
        output_path,
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    first_out = None
    last_out = None

    try:
        # Part 1: Untouched crisp middle frames Raw[K .. N-K-1]
        body_end = n - k
        for idx in range(k, body_end):
            fr = frames[idx]
            if first_out is None:
                first_out = fr
            proc.stdin.write(fr.tobytes())

        # Part 2: SmoothStep cyclic blend Raw[N-K .. N-1] -> Raw[0 .. K-1]
        for j in range(k):
            alpha = smoothstep((j + 1) / float(k + 1))
            tail_f = frames[body_end + j].astype(np.float32)
            head_f = frames[j].astype(np.float32)
            blended = np.clip((1.0 - alpha) * tail_f + alpha * head_f + 0.5, 0, 255).astype(np.uint8)
            last_out = blended
            proc.stdin.write(blended.tobytes())

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace")
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg exited with {ret}:\n{stderr[-600:]}")
    finally:
        if proc.poll() is None:
            proc.kill()

    new_seam = float(np.abs(first_out.astype(np.float32) - last_out.astype(np.float32)).mean())
    out_mb = os.path.getsize(output_path) / (1024.0 * 1024.0)
    return {
        "input": os.path.basename(input_path),
        "output": os.path.basename(output_path),
        "size": f"{w}x{h}",
        "fps": fps,
        "in_frames": n,
        "out_frames": m,
        "out_dur": m / fps,
        "orig_seam": orig_seam,
        "new_seam": new_seam,
        "out_mb": out_mb,
    }


def main():
    parser = argparse.ArgumentParser(description="Create mathematically seamless muted environment video loops.")
    parser.add_argument("pairs", nargs="+", help="Pairs of input.mp4=output.mp4")
    parser.add_argument("--overlap", type=float, default=1.5, help="Crossfade overlap in seconds (default: 1.5)")
    parser.add_argument("--start", type=float, default=0.0, help="Trim start time in seconds (default: 0.0)")
    parser.add_argument("--end", type=float, default=0.0, help="Trim end time in seconds (0 = full length)")
    parser.add_argument("--crf", type=int, default=18, help="H.264 CRF quality (default: 18)")
    args = parser.parse_args()

    for pair in args.pairs:
        if "=" not in pair:
            print(f"ERROR: expected input=output, got: {pair}", file=sys.stderr)
            sys.exit(1)
        src, dst = pair.split("=", 1)
        info = process_seamless_loop(
            src,
            dst,
            overlap_sec=args.overlap,
            trim_start_sec=args.start,
            trim_end_sec=args.end,
            crf=args.crf,
        )
        print(
            f"[OK] {info['input']} -> {info['output']} | {info['size']} @ {info['fps']:.1f}fps | "
            f"{info['out_dur']:.2f}s ({info['out_frames']}f) | {info['out_mb']:.2f} MB | "
            f"seam: {info['orig_seam']:.2f} -> {info['new_seam']:.2f}"
        )


if __name__ == "__main__":
    main()
