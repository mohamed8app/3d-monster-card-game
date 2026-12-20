"""
Deck of Veils — Locked Playstyle Spell Studio Mixer (V3 Signature Recipe)
Blends:
  - Primary Magic SFX Layer (lead RMS = 0.185)
  - Isolated Character Incantation Voice Layer (background RMS = 0.044, offset = +0.06s)
  - 6-Tap Stereo Ping-Pong Ethereal Echo (3600 Hz warm low-pass on echo tails)
  - Automatic head/tail silence trimming + -0.6 dB soft-limiter mastering + 45ms smooth fade-out

Usage:
  python Tools/mix_playstyle_spell.py <voice_wav> <magic_wav> <output_wav>
"""
import sys
import os
import wave
import struct
import math

VOICE_RMS = 0.044
MAGIC_RMS = 0.185
VOICE_OFFSET_SEC = 0.00
VOICE_ONSET_TH = 0.035
ECHO_LP_HZ = 3600.0
ECHO_TAPS = [
    (0.055, 0.20, 0.24),
    (0.145, 0.34, 0.16),
    (0.285, 0.14, 0.28),
    (0.455, 0.20, 0.10),
    (0.660, 0.08, 0.14),
    (0.890, 0.08, 0.05),
]
TARGET_PEAK_DB = -0.6
FADE_OUT_MS = 45


def load_stereo_float(path):
    with wave.open(path, "rb") as wf:
        ch, sw, fr, n = wf.getnchannels(), wf.getsampwidth(), wf.getframerate(), wf.getnframes()
        raw = wf.readframes(n)
    s = struct.unpack(f"<{n * ch}h", raw)
    if ch == 2:
        L = [s[i] / 32767.0 for i in range(0, len(s), 2)]
        R = [s[i + 1] / 32767.0 for i in range(0, len(s), 2)]
    else:
        L = [x / 32767.0 for x in s]
        R = list(L)
    return L, R, fr


def trim_head_tail(L, R, fr, th=0.005, lead_ms=10, tail_ms=60):
    n = len(L)
    first = next((i for i in range(n) if abs(L[i]) >= th or abs(R[i]) >= th), 0)
    last = next((i for i in range(n - 1, -1, -1) if abs(L[i]) >= th or abs(R[i]) >= th), n - 1)
    a = max(0, first - int(fr * lead_ms / 1000))
    b = min(n, last + 1 + int(fr * tail_ms / 1000))
    return L[a:b], R[a:b]


def rms_stereo(L, R):
    return math.sqrt(sum(L[i] * L[i] + R[i] * R[i] for i in range(len(L))) / (2.0 * max(1, len(L))))


def lowpass_1pole(sig, cutoff_hz, fr):
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / fr
    alpha = dt / (rc + dt)
    out = [0.0] * len(sig)
    y = 0.0
    for i, x in enumerate(sig):
        y = y + alpha * (x - y)
        out[i] = y
    return out


def add_ethereal_echo(vL, vR, fr):
    wL = lowpass_1pole(vL, ECHO_LP_HZ, fr)
    wR = lowpass_1pole(vR, ECHO_LP_HZ, fr)
    extra = int(fr * 1.15)
    n = len(vL)
    total = n + extra
    oL = [0.0] * total
    oR = [0.0] * total
    for i in range(n):
        oL[i] += vL[i]
        oR[i] += vR[i]
    for delay_s, gL, gR in ECHO_TAPS:
        d = int(fr * delay_s)
        for i in range(n):
            idx = i + d
            if idx < total:
                oL[idx] += wL[i] * gL
                oR[idx] += wR[i] * gR
    return oL, oR


def mix_playstyle_spell(voice_path, magic_path, out_path):
    vL, vR, fr = load_stereo_float(voice_path)
    mL, mR, fr2 = load_stereo_float(magic_path)
    if fr != fr2:
        raise ValueError(f"Sample rate mismatch: {fr} vs {fr2}")

    vL, vR = trim_head_tail(vL, vR, fr, th=VOICE_ONSET_TH, lead_ms=12, tail_ms=40)
    mL, mR = trim_head_tail(mL, mR, fr, th=0.005, lead_ms=8, tail_ms=80)

    v_scale = VOICE_RMS / max(1e-6, rms_stereo(vL, vR))
    m_scale = MAGIC_RMS / max(1e-6, rms_stereo(mL, mR))
    vL = [x * v_scale for x in vL]
    vR = [x * v_scale for x in vR]
    mL = [x * m_scale for x in mL]
    mR = [x * m_scale for x in mR]

    eL, eR = add_ethereal_echo(vL, vR, fr)
    v_off = int(fr * VOICE_OFFSET_SEC)
    total = max(len(mL), v_off + len(eL))
    mixL = [0.0] * total
    mixR = [0.0] * total
    for i in range(len(mL)):
        mixL[i] += mL[i]
        mixR[i] += mR[i]
    for i in range(len(eL)):
        mixL[v_off + i] += eL[i]
        mixR[v_off + i] += eR[i]

    mixL, mixR = trim_head_tail(mixL, mixR, fr, th=0.003, lead_ms=10, tail_ms=90)
    n = len(mixL)
    pk = max(max(abs(x) for x in mixL), max(abs(x) for x in mixR))
    limit = 10 ** (TARGET_PEAK_DB / 20.0)
    g = limit / pk if pk > 0 else 1.0
    for i in range(n):
        for arr in (mixL, mixR):
            y = arr[i] * g
            if abs(y) > limit * 0.90:
                sgn = 1.0 if y >= 0 else -1.0
                y = sgn * (limit * 0.90 + limit * 0.10 * math.tanh((abs(y) - limit * 0.90) / (limit * 0.10)))
            arr[i] = y

    ff = min(n, int(fr * FADE_OUT_MS / 1000))
    for i in range(ff):
        sc = 1.0 - i / float(ff)
        mixL[n - ff + i] *= sc
        mixR[n - ff + i] *= sc

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    inter = []
    for i in range(n):
        inter.append(max(-32767, min(32767, int(round(mixL[i] * 32767.0)))))
        inter.append(max(-32767, min(32767, int(round(mixR[i] * 32767.0)))))
    with wave.open(out_path, "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(fr)
        out.writeframes(struct.pack(f"<{len(inter)}h", *inter))

    rms_db = 20 * math.log10(rms_stereo(mixL, mixR))
    pk_db = 20 * math.log10(max(max(abs(x) for x in mixL), max(abs(x) for x in mixR)))
    print(f"OK: {os.path.basename(out_path)} | dur={n/fr:.2f}s | peak={pk_db:.1f}dB | rms={rms_db:.1f}dB")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python mix_playstyle_spell.py <voice_wav> <magic_wav> <output_wav>")
        sys.exit(1)
    mix_playstyle_spell(sys.argv[1], sys.argv[2], sys.argv[3])
