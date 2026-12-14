import os
import sys
import shutil
import subprocess
import imageio_ffmpeg


def stitch_seamless_loop(clip1_path: str, clip2_path: str, out_path: str,
                         trim_margin: float = 0.25, fade_sec: float = 2.0,
                         fps: int = 24, crf: int = 17):
    """
    Stitches two locked-camera ambient environment clips into a 100% mathematically seamless
    circular crossfade loop:
      - Trims trim_margin off start & end of each clip to discard AI settle frames.
      - Blends the last fade_sec of Clip 2 smoothly into the first fade_sec of Clip 1 (wrap seam).
      - Crossfades the end of Clip 1 smoothly into the start of Clip 2 over fade_sec.
      - First frame (t=0) and last frame (t=T_end) are both 100% Clip2(clean_dur - fade_sec),
        guaranteeing ZERO jump, ZERO flash, and ZERO seam when looping infinitely in Unity!
    """
    ff = imageio_ffmpeg.get_ffmpeg_exe()

    # Probe durations via ffmpeg stderr
    def get_duration(p):
        r = subprocess.run([ff, "-i", p], capture_output=True, text=True)
        for line in r.stderr.splitlines():
            if "Duration:" in line:
                ts = line.split("Duration:")[1].split(",")[0].strip()
                h, m, s = ts.split(":")
                return int(h) * 3600 + int(m) * 60 + float(s)
        return 10.0

    d1_raw = get_duration(clip1_path)
    d2_raw = get_duration(clip2_path)
    clean_d1 = max(fade_sec * 2.2, min(d1_raw, d2_raw) - 2.0 * trim_margin)
    clean_d2 = clean_d1
    body_dur = round(clean_d1 - fade_sec, 3)

    print(f"Clip 1 raw: {d1_raw:.2f}s | Clip 2 raw: {d2_raw:.2f}s | Clean each: {clean_d1:.2f}s | Fade: {fade_sec:.2f}s")
    print(f"Output seamless loop duration: {body_dur * 2.0:.2f}s @ {fps}fps (CRF {crf})")

    # Build exact circular crossfade filtergraph
    fc = (
        f"[0:v]fps={fps},format=yuv420p,trim=start={trim_margin}:duration={clean_d1:.3f},setpts=PTS-STARTPTS,split=2[c1a][c1b];"
        f"[1:v]fps={fps},format=yuv420p,trim=start={trim_margin}:duration={clean_d2:.3f},setpts=PTS-STARTPTS,split=2[c2a][c2b];"
        # Clip 1 head (0..F) & body (F..clean_d1)
        f"[c1a]trim=start=0:duration={fade_sec:.3f},setpts=PTS-STARTPTS[c1_head];"
        f"[c1b]trim=start={fade_sec:.3f}:duration={body_dur:.3f},setpts=PTS-STARTPTS[c1_body];"
        # Clip 2 body (0..body_dur) & tail (body_dur..clean_d2)
        f"[c2a]trim=start=0:duration={body_dur:.3f},setpts=PTS-STARTPTS[c2_body];"
        f"[c2b]trim=start={body_dur:.3f}:duration={fade_sec:.3f},setpts=PTS-STARTPTS[c2_tail];"
        # Seamless wrap-around dissolve: c2_tail -> c1_head over fade_sec
        f"[c2_tail][c1_head]blend=all_expr='A*(1-min(1,T/{fade_sec:.3f}))+B*min(1,T/{fade_sec:.3f})'[wrap_seam];"
        # Concat wrap_seam + c1_body -> part1 (duration = clean_d1), normalize timebase for xfade
        f"[wrap_seam][c1_body]concat=n=2:v=1:a=0,fps={fps},settb=1/{fps},setpts=PTS-STARTPTS[part1];"
        f"[c2_body]fps={fps},settb=1/{fps},setpts=PTS-STARTPTS[c2_body_tb];"
        # Crossfade end of part1 (Clip 1) smoothly into c2_body (Clip 2)
        f"[part1][c2_body_tb]xfade=transition=fade:duration={fade_sec:.3f}:offset={body_dur:.3f},format=yuv420p[vout]"
    )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    cmd = [
        ff, "-y",
        "-i", clip1_path,
        "-i", clip2_path,
        "-filter_complex", fc,
        "-map", "[vout]",
        "-an",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-crf", str(crf),
        "-preset", "slow",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        out_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("FFMPEG ERROR:\n", res.stderr[-1500:])
        sys.exit(res.returncode)

    out_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"[SUCCESS] Seamless loop saved: {out_path} ({out_mb:.2f} MB)")


if __name__ == "__main__":
    c1 = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\mohamed\Downloads\01.mp4"
    c2 = sys.argv[2] if len(sys.argv) > 2 else r"C:\Users\mohamed\Downloads\02.mp4"
    out = sys.argv[3] if len(sys.argv) > 3 else r"d:\deck game\UnityGame\Assets\StreamingAssets\Environments\Videos\arena_ground.mp4"
    stitch_seamless_loop(c1, c2, out)

    # Also sync directly to Builds\Game_Windows_Exe so Play_Game.bat shows it immediately!
    exe_vid = r"d:\deck game\Builds\Game_Windows_Exe\DeckOfVeils_Data\StreamingAssets\Environments\Videos\arena_ground.mp4"
    if os.path.exists(os.path.dirname(exe_vid)) and os.path.basename(out).lower() == "arena_ground.mp4":
        shutil.copy2(out, exe_vid)
        print(f"[SYNCED] Copied directly to Windows Build: {exe_vid}")
