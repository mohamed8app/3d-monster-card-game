"""
Deck of Veils — Studio Desktop Audio Recorder (Windows WASAPI Loopback)
Captures pure digital speaker output directly (zero microphone noise, lossless Stereo WAV)
with live level meter, optional auto-trim of silence, and 1-click save to Downloads.
"""
import os
import time
import wave
import math
import struct
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox

import pyaudiowpatch as pyaudio


class DesktopAudioRecorderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Deck of Veils — مسجّل صوت النظام (WASAPI Studio)")
        self.root.geometry("480x340")
        self.root.resizable(False, False)
        self.root.configure(bg="#111318")

        self.save_dir = os.path.join(os.environ.get("USERPROFILE", "."), "Downloads")
        self.is_recording = False
        self.frames = []
        self.sample_rate = 48000
        self.channels = 2
        self.start_time = 0.0
        self.current_level = 0.0
        self.rec_thread = None

        self._build_ui()
        self._detect_device()
        self._tick_ui()

    def _build_ui(self):
        fg = "#E6E8EE"
        muted = "#9AA3B2"
        card = "#1A1E27"
        accent = "#C9A85C"

        title = tk.Label(
            self.root,
            text="🎙️ مسجّل صوت النظام المباشر (بدون مايكروفون)",
            bg="#111318",
            fg=accent,
            font=("Segoe UI", 13, "bold"),
        )
        title.pack(pady=(14, 4))

        self.dev_label = tk.Label(
            self.root,
            text="جاري فحص مخرج الصوت...",
            bg="#111318",
            fg=muted,
            font=("Segoe UI", 9),
        )
        self.dev_label.pack(pady=(0, 10))

        # Filename + Auto-trim frame
        opts = tk.Frame(self.root, bg=card, padx=12, pady=10, highlightbackground="#2D3442", highlightthickness=1)
        opts.pack(fill="x", padx=18, pady=(0, 12))

        row1 = tk.Frame(opts, bg=card)
        row1.pack(fill="x")
        tk.Label(row1, text="اسم الملف (اختياري):", bg=card, fg=fg, font=("Segoe UI", 9)).pack(side="right", padx=(8, 0))
        self.name_var = tk.StringVar(value="")
        self.name_entry = tk.Entry(
            row1,
            textvariable=self.name_var,
            bg="#0D0F14",
            fg=fg,
            insertbackground=fg,
            relief="flat",
            font=("Consolas", 10),
        )
        self.name_entry.pack(side="right", fill="x", expand=True)

        row2 = tk.Frame(opts, bg=card)
        row2.pack(fill="x", pady=(8, 0))
        self.trim_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            row2,
            text="قص الصمت الفارغ من البداية والنهاية تلقائياً",
            variable=self.trim_var,
            bg=card,
            fg=fg,
            selectcolor="#0D0F14",
            activebackground=card,
            activeforeground=fg,
            font=("Segoe UI", 9),
        ).pack(side="right")

        # Timer + Live Level Meter
        self.timer_label = tk.Label(
            self.root,
            text="00:00.0",
            bg="#111318",
            fg=fg,
            font=("Consolas", 26, "bold"),
        )
        self.timer_label.pack(pady=(2, 4))

        self.meter_canvas = tk.Canvas(self.root, width=440, height=14, bg="#1A1E27", highlightthickness=0)
        self.meter_canvas.pack(pady=(0, 14))
        self.meter_bar = self.meter_canvas.create_rectangle(0, 0, 0, 14, fill="#4ADE80", width=0)

        # Control Buttons
        btns = tk.Frame(self.root, bg="#111318")
        btns.pack(pady=(0, 10))

        self.btn_rec = tk.Button(
            btns,
            text="⏺  ابدأ التسجيل",
            command=self.start_recording,
            bg="#B91C1C",
            fg="white",
            activebackground="#991B1B",
            activeforeground="white",
            relief="flat",
            font=("Segoe UI", 11, "bold"),
            width=16,
            height=2,
            cursor="hand2",
        )
        self.btn_rec.pack(side="right", padx=6)

        self.btn_stop = tk.Button(
            btns,
            text="⏹  إيقاف وحفظ",
            command=self.stop_recording,
            bg="#2B313F",
            fg="#9AA3B2",
            activebackground="#3A4254",
            activeforeground="white",
            relief="flat",
            font=("Segoe UI", 11, "bold"),
            width=16,
            height=2,
            state="disabled",
            cursor="hand2",
        )
        self.btn_stop.pack(side="right", padx=6)

        # Status + Open Downloads
        foot = tk.Frame(self.root, bg="#111318")
        foot.pack(fill="x", padx=18, pady=(2, 8))

        self.status_label = tk.Label(
            foot,
            text="جاهز — اضغط (ابدأ التسجيل) ثم شغّل الصوت في المتصفح",
            bg="#111318",
            fg=muted,
            font=("Segoe UI", 9),
            anchor="e",
        )
        self.status_label.pack(side="right", fill="x", expand=True)

        tk.Button(
            foot,
            text="📂 Downloads",
            command=lambda: subprocess.Popen(["explorer", self.save_dir]),
            bg="#1F2430",
            fg=fg,
            relief="flat",
            font=("Segoe UI", 8),
            padx=8,
            pady=3,
            cursor="hand2",
        ).pack(side="left")

    def _detect_device(self):
        try:
            p = pyaudio.PyAudio()
            dev = p.get_default_wasapi_loopback()
            self.dev_index = dev["index"]
            self.sample_rate = int(dev["defaultSampleRate"])
            self.channels = min(2, int(dev["maxInputChannels"]))
            self.dev_label.config(text=f"🔊 المخرج: {dev['name']} ({self.sample_rate} Hz, Stereo)")
            p.terminate()
        except Exception as e:
            self.dev_index = None
            self.dev_label.config(text=f"⚠️ تعذر العثور على WASAPI Loopback: {e}", fg="#F87171")

    def start_recording(self):
        if self.is_recording or self.dev_index is None:
            return
        self.frames = []
        self.is_recording = True
        self.start_time = time.time()
        self.btn_rec.config(state="disabled", bg="#4B1D1D")
        self.btn_stop.config(state="normal", bg="#15803D", fg="white")
        self.status_label.config(text="🔴 جاري التسجيل... شغّل الصوت الآن واضغط إيقاف عند الانتهاء", fg="#F87171")
        self.rec_thread = threading.Thread(target=self._record_loop, daemon=True)
        self.rec_thread.start()

    def _record_loop(self):
        p = pyaudio.PyAudio()
        stream = None
        try:
            stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.dev_index,
                frames_per_buffer=2048,
            )
            while self.is_recording:
                data = stream.read(2048, exception_on_overflow=False)
                self.frames.append(data)
                samples = struct.unpack(f"<{len(data) // 2}h", data)
                rms = math.sqrt(sum(x * x for x in samples) / max(1, len(samples))) / 32767.0
                self.current_level = min(1.0, rms * 4.0)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("خطأ تسجيل", str(e)))
        finally:
            self.current_level = 0.0
            if stream is not None:
                stream.stop_stream()
                stream.close()
            p.terminate()

    def stop_recording(self):
        if not self.is_recording:
            return
        self.is_recording = False
        if self.rec_thread:
            self.rec_thread.join(timeout=2.0)

        self.btn_rec.config(state="normal", bg="#B91C1C")
        self.btn_stop.config(state="disabled", bg="#2B313F", fg="#9AA3B2")

        if not self.frames:
            self.status_label.config(text="لم يتم تسجيل أي صوت.", fg="#9AA3B2")
            return

        raw = b"".join(self.frames)
        if self.trim_var.get():
            raw = self._trim_silence(raw)

        custom = self.name_var.get().strip()
        if custom:
            base = custom[:-4] if custom.lower().endswith(".wav") else custom
            out_path = os.path.join(self.save_dir, f"{base}.wav")
        else:
            idx = 1
            while os.path.exists(os.path.join(self.save_dir, f"rec_{idx:02d}.wav")):
                idx += 1
            out_path = os.path.join(self.save_dir, f"rec_{idx:02d}.wav")

        with wave.open(out_path, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(raw)

        dur = len(raw) / (2 * self.channels * self.sample_rate)
        self.status_label.config(text=f"✅ تم الحفظ: {os.path.basename(out_path)} ({dur:.1f}s)", fg="#4ADE80")

    def _trim_silence(self, raw: bytes) -> bytes:
        samples = struct.unpack(f"<{len(raw) // 2}h", raw)
        ch = self.channels
        n = len(samples) // ch
        th = int(32767 * 0.004)
        first = next((f for f in range(n) if any(abs(samples[f * ch + c]) >= th for c in range(ch))), 0)
        last = next((f for f in range(n - 1, -1, -1) if any(abs(samples[f * ch + c]) >= th for c in range(ch))), n - 1)
        if last <= first:
            return raw
        a = max(0, first - int(self.sample_rate * 0.03))
        b = min(n, last + 1 + int(self.sample_rate * 0.08))
        return struct.pack(f"<{(b - a) * ch}h", *samples[a * ch : b * ch])

    def _tick_ui(self):
        if self.is_recording:
            dt = time.time() - self.start_time
            mins = int(dt // 60)
            secs = dt % 60
            self.timer_label.config(text=f"{mins:02d}:{secs:04.1f}")
        w = int(440 * self.current_level)
        color = "#4ADE80" if self.current_level < 0.7 else ("#FACC15" if self.current_level < 0.9 else "#F87171")
        self.meter_canvas.coords(self.meter_bar, 0, 0, w, 14)
        self.meter_canvas.itemconfig(self.meter_bar, fill=color)
        self.root.after(45, self._tick_ui)


if __name__ == "__main__":
    root = tk.Tk()
    DesktopAudioRecorderApp(root)
    root.mainloop()
