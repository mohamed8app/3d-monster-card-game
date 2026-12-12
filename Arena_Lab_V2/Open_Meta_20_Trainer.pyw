# -*- coding: utf-8 -*-
"""Windowless Python launcher for Open Meta 20-Model Free League Trainer (ZERO DOS console window)."""
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.dirname(__file__))
PYW = os.path.join(ROOT, "venv", "Scripts", "pythonw.exe")
EXE = PYW if os.path.isfile(PYW) else sys.executable
TARGET = os.path.join(ROOT, "app", "Open_Meta_20_Trainer.py")
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
subprocess.Popen([EXE, TARGET, *sys.argv[1:]], cwd=ROOT, creationflags=FLAGS)
