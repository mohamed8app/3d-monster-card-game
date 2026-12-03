# -*- coding: utf-8 -*-
"""
Arena Lab V3 — PC #2 Headless Background Training Daemon (`pc2_headless_worker.py`).
Pure Arena Lab V3 Architecture (100% Local D: Drive Speed on PC #2):
  - Trains 100% locally on PC #2's D: drive with ZERO background file copying during training.
  - Main PC views live results directly over the LAN share (`\\\\<PC2_IP>\\Arena_Lab_V2` / `Y:\\`)
    in read-only mode, and pulls V3 results ONLY when the user clicks the Pull button.
  - Supports remote commands from Main PC (`Arena_Trainer.py`):
      * `start_v3_master`       : Phase 2 — Universal Master Fighter V3 (123 actions, PFSP, 5-Tier Ladder)
      * `start_v3_deck_league`  : Phase 3 — 42-Model Generational Deck League (Frozen Master + logs_v3)
      * `stop`                  : Graceful stop & checkpoint save
      * `restart_worker`        : Clean restart after code sync
      * `reset_v3_all`          : Archive and reset V3 checkpoints & logs cleanly
"""

from __future__ import annotations

import gc
import math
import os
import shutil
import socket
import struct
import sys
import threading
import time
import wave
from typing import Any, Dict, List, Optional

try:
    import winsound
except ImportError:
    winsound = None  # type: ignore

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.venv_bootstrap import ensure_venv

if __name__ == "__main__":
    ensure_venv(__file__, require_torch=True)

from engine.card_model import get_card_db
from trainer.stats_store import _atomic_write_json, _read_json

LOGS_DIR = os.path.join(ROOT_DIR, "logs")
CMD_PATH = os.path.join(LOGS_DIR, "pc2_remote_cmd.json")
STATUS_PATH = os.path.join(LOGS_DIR, "pc2_status.json")
HOST_INFO_NAME = "pc2_host_info.json"
_LAST_SOUND_EPOCH: float = 0.0


def play_training_complete_sound_10s() -> None:
    """
    Synthesizes (once) and plays a pleasant 10.0-second triumphant multi-chime WAV alert
    asynchronously through Windows audio when a V3 training run finishes.
    Includes a 12-second debounce so Trainer + Analytics open together never double-trigger.
    """
    global _LAST_SOUND_EPOCH
    now = time.time()
    if now - _LAST_SOUND_EPOCH < 12.0:
        return
    _LAST_SOUND_EPOCH = now

    def _runner() -> None:
        try:
            os.makedirs(LOGS_DIR, exist_ok=True)
            stamp_p = os.path.join(LOGS_DIR, ".last_chime_ts")
            try:
                if os.path.isfile(stamp_p) and (time.time() - os.path.getmtime(stamp_p)) < 12.0:
                    return
                with open(stamp_p, "w", encoding="utf-8") as sf:
                    sf.write(str(time.time()))
            except Exception:
                pass

            wav_path = os.path.join(LOGS_DIR, "training_complete_10s.wav")
            if not os.path.isfile(wav_path) or os.path.getsize(wav_path) < 400000:
                sr = 22050
                dur = 10.0
                n_samples = int(sr * dur)
                notes = [
                    (0.00, 0.45, 523.25), (0.45, 0.90, 659.25), (0.90, 1.35, 783.99), (1.35, 2.35, 1046.50),
                    (2.50, 2.95, 587.33), (2.95, 3.40, 739.99), (3.40, 3.85, 880.00), (3.85, 4.85, 1174.66),
                    (5.00, 5.45, 523.25), (5.45, 5.90, 659.25), (5.90, 6.35, 783.99), (6.35, 7.35, 1046.50),
                    (7.50, 7.90, 783.99), (7.90, 8.30, 987.77), (8.30, 10.00, 1046.50),
                ]
                buf = bytearray(n_samples * 2)
                two_pi = 2.0 * math.pi
                for s_t, e_t, freq in notes:
                    i0 = max(0, int(s_t * sr))
                    i1 = min(n_samples, int(e_t * sr))
                    span = max(1, i1 - i0)
                    for i in range(i0, i1):
                        rel = (i - i0) / sr
                        prog = (i - i0) / span
                        attack = min(1.0, (i - i0) / max(1.0, 0.018 * sr))
                        decay = math.exp(-2.3 * prog)
                        env = attack * decay
                        val = (
                            0.65 * math.sin(two_pi * freq * rel)
                            + 0.25 * math.sin(two_pi * (freq * 2.0) * rel)
                            + 0.10 * math.sin(two_pi * (freq * 3.0) * rel)
                        )
                        sample = int(max(-32767, min(32767, val * env * 23000)))
                        struct.pack_into("<h", buf, i * 2, sample)
                with wave.open(wav_path, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sr)
                    wf.writeframes(buf)

            if winsound is not None:
                winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            if winsound is not None:
                try:
                    for freq, ms in ((523, 550), (659, 550), (784, 550), (1046, 850)) * 4:
                        winsound.Beep(freq, ms)
                except Exception:
                    pass

    threading.Thread(target=_runner, daemon=True).start()


def _get_lan_ipv4() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("192.168.1.1", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def resolve_pc2_remote_logs_dir(local_root: str = ROOT_DIR) -> str:
    """
    Locates PC #2's shared `logs/` folder (`Y:\\logs` or `\\\\<PC2_IP>\\Arena_Lab_V2\\logs`),
    strictly rejecting self-loops back to the local PC's own logs directory or IP.
    """
    local_logs = os.path.abspath(os.path.join(local_root, "logs"))
    my_ip = _get_lan_ipv4()
    my_host = socket.gethostname().lower()

    def _is_self_logs(logs_cand: str) -> bool:
        try:
            if not os.path.isdir(logs_cand):
                return True
            if os.path.abspath(logs_cand).lower() == local_logs.lower():
                return True
            st_cand = os.path.join(logs_cand, "pc2_status.json")
            st_loc = os.path.join(local_logs, "pc2_status.json")
            if os.path.isfile(st_cand) and os.path.isfile(st_loc):
                s_c = _read_json(st_cand, {})
                if isinstance(s_c, dict) and (
                    str(s_c.get("ip", "")) == my_ip or str(s_c.get("hostname", "")).lower() == my_host
                ):
                    probe = f"__self_probe_{os.getpid()}__.tmp"
                    p_cand = os.path.join(logs_cand, probe)
                    p_loc = os.path.join(local_logs, probe)
                    try:
                        with open(p_cand, "w", encoding="utf-8") as f:
                            f.write("1")
                        is_same = os.path.isfile(p_loc)
                    finally:
                        try:
                            if os.path.isfile(p_cand):
                                os.remove(p_cand)
                        except Exception:
                            pass
                    if is_same:
                        return True
        except Exception:
            pass
        return False

    if os.path.isdir(r"Y:\logs") and not _is_self_logs(r"Y:\logs"):
        return r"Y:\logs"
    info_p = os.path.join(local_logs, HOST_INFO_NAME)
    info = _read_json(info_p, {})
    if isinstance(info, dict):
        sh = str(info.get("share", "")).strip()
        ip_s = str(info.get("ip", "")).strip()
        if sh and ip_s not in (my_ip, "127.0.0.1"):
            cand = os.path.join(sh, "logs")
            if os.path.isdir(cand) and not _is_self_logs(cand):
                return cand
    cfg_p = os.path.join(local_logs, "analytics_config.json")
    cfg = _read_json(cfg_p, {})
    if isinstance(cfg, dict):
        rd = str(cfg.get("remote_dir", "")).strip()
        if rd:
            cand = os.path.join(rd, "logs") if not rd.lower().endswith("logs") else rd
            if os.path.isdir(cand) and not _is_self_logs(cand):
                return cand
    return local_logs


def resolve_pc2_remote_root(local_root: str = ROOT_DIR) -> str:
    """Returns PC #2's shared root folder (e.g. `Y:\\`) or `local_root` if unreachable."""
    rem_logs = resolve_pc2_remote_logs_dir(local_root)
    return os.path.dirname(os.path.abspath(rem_logs))


def perform_v3_clean_reset(root_dir: str = ROOT_DIR) -> Dict[str, Any]:
    """
    Archives all V3 training outputs into `Archive_V3_<timestamp>/` so a fresh V3 run can begin cleanly:
      - `benchmarks/master_fighter_v3/` & `benchmarks/master_fighter_v3_frozen/`
      - `benchmarks/difficulty_ladder/`
      - `logs/v3_master/` & `logs/v3_deck_league/`
      - `logs_v3/` & `saved_models_v3_decks/`
    Never deletes immutable benchmark definitions (`canonical_decks.json`, `holdout_cards_20.json`).
    """
    ts = time.strftime("%Y%m%d_%H%M%S")
    arch_dir = os.path.join(root_dir, f"Archive_V3_{ts}")
    targets = [
        os.path.join("benchmarks", "master_fighter_v3"),
        os.path.join("benchmarks", "master_fighter_v3_frozen"),
        os.path.join("benchmarks", "difficulty_ladder"),
        os.path.join("logs", "v3_master"),
        os.path.join("logs", "v3_deck_league"),
        "logs_v3",
        "saved_models_v3_decks",
    ]
    moved = 0
    for rel in targets:
        src = os.path.join(root_dir, rel)
        if os.path.isdir(src) and os.listdir(src):
            dst = os.path.join(arch_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            moved += 1
    return {
        "archive_dir": arch_dir if moved > 0 else "",
        "archived_folders": moved,
    }


class PC2HeadlessWorker:
    def __init__(self) -> None:
        os.makedirs(LOGS_DIR, exist_ok=True)
        self.db = get_card_db()
        self.hostname = socket.gethostname()
        self.ip_addr = _get_lan_ipv4()
        self.pid = os.getpid()

        self.stop_event = threading.Event()
        self.worker_thread: Optional[threading.Thread] = None
        self.state = "idle"
        self.prog_title = f"PC #2 ({self.hostname} @ {self.ip_addr}) Ready — Arena Lab V3 Headless Worker"
        self.prog_done = 0
        self.prog_total = 100
        self.prog_stats = "Idle — Ready for V3 Master Fighter (P2) or V3 42-Deck League (P3)."
        self.last_cmd_id = ""
        self.recent_logs: List[str] = []
        self._lock = threading.Lock()

        self._publish_host_info()
        self._append_log(
            f"PC #2 V3 Headless Worker ONLINE [{self.hostname} @ {self.ip_addr}] | Local D:={ROOT_DIR}"
        )
        self._write_status()

    def _publish_host_info(self) -> None:
        info = {
            "hostname": self.hostname,
            "ip": self.ip_addr,
            "share": f"\\\\{self.ip_addr}\\Arena_Lab_V2",
            "local_dir": ROOT_DIR,
            "updated_ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        try:
            _atomic_write_json(os.path.join(LOGS_DIR, HOST_INFO_NAME), info)
        except Exception:
            pass
        for cand in (r"Z:\logs", r"\\192.168.1.2\Arena_Lab_V2\logs"):
            try:
                if os.path.isdir(cand):
                    _atomic_write_json(os.path.join(cand, HOST_INFO_NAME), info)
                    break
            except Exception:
                pass

    def _append_log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] [PC2:{self.hostname}] {msg}"
        print(line, flush=True)
        with self._lock:
            self.recent_logs.append(line)
            if len(self.recent_logs) > 80:
                self.recent_logs = self.recent_logs[-80:]

    def _write_status(self) -> None:
        with self._lock:
            payload = {
                "hostname": self.hostname,
                "ip": self.ip_addr,
                "share": f"\\\\{self.ip_addr}\\Arena_Lab_V2",
                "local_dir": ROOT_DIR,
                "pid": self.pid,
                "epoch": time.time(),
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "state": self.state,
                "last_cmd_id": self.last_cmd_id,
                "prog_title": self.prog_title,
                "prog_done": self.prog_done,
                "prog_total": max(1, self.prog_total),
                "prog_stats": self.prog_stats,
                "recent_logs": list(self.recent_logs[-35:]),
            }
        try:
            _atomic_write_json(STATUS_PATH, payload)
        except Exception:
            pass

    def _mark_cmd(self, cmd: Dict[str, Any], status: str) -> None:
        try:
            cmd_copy = dict(cmd)
            cmd_copy["status"] = status
            cmd_copy["handled_by"] = self.hostname
            cmd_copy["handled_ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _atomic_write_json(CMD_PATH, cmd_copy)
        except Exception:
            pass

    def run_forever(self) -> None:
        print("=" * 76, flush=True)
        print(" ARENA LAB V3 — PC #2 HEADLESS WORKER (100% LOCAL D: SPEED, ZERO COPY)", flush=True)
        print(f" Host & IP     : {self.hostname}  ({self.ip_addr})", flush=True)
        print(f" Local D: Path : {ROOT_DIR}", flush=True)
        print(f" Network Share : \\\\{self.ip_addr}\\Arena_Lab_V2", flush=True)
        print(" You can TURN OFF PC #2's screen! Main PC controls & monitors V3 over LAN.", flush=True)
        print("=" * 76, flush=True)

        while True:
            try:
                self._poll_command()
                self._write_status()
            except KeyboardInterrupt:
                print("\nStopping PC #2 V3 Headless Worker...", flush=True)
                self.stop_event.set()
                break
            except Exception as err:
                self._append_log(f"Worker poll warning: {err}")
            time.sleep(1.5)

    def _poll_command(self) -> None:
        cmd = _read_json(CMD_PATH, {})
        if not isinstance(cmd, dict):
            return
        cmd_id = str(cmd.get("cmd_id", ""))
        status = str(cmd.get("status", ""))
        action = str(cmd.get("action", ""))
        if not cmd_id or status != "pending":
            return

        if action == "stop":
            self.last_cmd_id = cmd_id
            self._mark_cmd(cmd, "acknowledged")
            if self.worker_thread and self.worker_thread.is_alive():
                self.state = "stopping"
                self.prog_title = "Stopping cleanly after current V3 cycle/generation..."
                self._append_log("Remote STOP received from Main PC — saving checkpoint cleanly...")
                self.stop_event.set()
            else:
                self.state = "idle"
                self._append_log("Remote STOP received (already idle).")
            self._write_status()
            return

        if action == "restart_worker":
            self.last_cmd_id = cmd_id
            if self.worker_thread and self.worker_thread.is_alive():
                self.stop_event.set()
                self.worker_thread.join(timeout=15.0)
            self._append_log("Remote RESTART requested after code sync — restarting PC #2 worker...")
            self._mark_cmd(cmd, "completed")
            self._write_status()
            os._exit(0)

        if action == "reset_v3_all":
            self.last_cmd_id = cmd_id
            self._mark_cmd(cmd, "acknowledged")
            if self.worker_thread and self.worker_thread.is_alive():
                self.stop_event.set()
                self.worker_thread.join(timeout=15.0)
            res = perform_v3_clean_reset(ROOT_DIR)
            self.state = "idle"
            self.prog_done = 0
            self.prog_total = 100
            self.prog_title = f"V3 Clean Reset Complete on PC #2 (Archived {res['archived_folders']} folder(s))."
            self._append_log(self.prog_title)
            self._mark_cmd(cmd, "completed")
            self._write_status()
            return

        if self.worker_thread and self.worker_thread.is_alive():
            self._append_log("Stopping previous job before starting new remote V3 command...")
            self.stop_event.set()
            self.worker_thread.join(timeout=15.0)

        self.last_cmd_id = cmd_id
        self._mark_cmd(cmd, "running")

        if action == "start_v3_master":
            cycles = int(cmd.get("cycles", 50))
            games_per_cycle = int(cmd.get("games_per_cycle", 64))
            promo_pairs = int(cmd.get("promo_pairs", 400))
            cont_grad = bool(cmd.get("continue_after_graduation", False))
            self.stop_event.clear()
            self.state = "running"
            self.worker_thread = threading.Thread(
                target=self._run_v3_master_worker,
                args=(cmd, cycles, games_per_cycle, promo_pairs, cont_grad),
                daemon=True,
            )
            self.worker_thread.start()

        elif action == "start_v3_deck_league":
            generations = int(cmd.get("generations", 5))
            rounds = int(cmd.get("rounds", 2))
            allow_fb = bool(cmd.get("allow_champion_fallback", True))
            self.stop_event.clear()
            self.state = "running"
            self.worker_thread = threading.Thread(
                target=self._run_v3_deck_league_worker,
                args=(cmd, generations, rounds, allow_fb),
                daemon=True,
            )
            self.worker_thread.start()
        else:
            self._append_log(f"Ignored unsupported command action: {action}")
            self._mark_cmd(cmd, "ignored")

    def _run_v3_master_worker(
        self,
        cmd: Dict[str, Any],
        cycles: int,
        games_per_cycle: int,
        promo_pairs: int,
        continue_after_graduation: bool = False,
    ) -> None:
        self._append_log(
            f"Started ARENA LAB V3 MASTER FIGHTER (P2) on PC #2 | cycles={cycles}, games/cycle={games_per_cycle}, "
            f"promo={promo_pairs}p, apex_continue={continue_after_graduation}"
        )
        try:
            from trainer.master_trainer_v3 import MasterFighterTrainerV3, TrainerConfigV3

            cfg = TrainerConfigV3(
                cycles=cycles,
                games_per_cycle=games_per_cycle,
                promo_pairs=promo_pairs,
                continue_after_graduation=continue_after_graduation,
                resume=True,
            )
            trainer = MasterFighterTrainerV3(cfg, db=self.db)

            def _on_v3_prog(snap: Dict[str, Any]) -> None:
                with self._lock:
                    self.prog_title = f"[PC #2] {snap['title']}"
                    self.prog_done = int(snap["done"])
                    self.prog_total = max(1, int(snap["total"]))
                    self.prog_stats = (
                        f"{snap['stats']} | Promotions={snap['promotions']} "
                        f"| Rejections={snap['rejections']} | Total Games={snap['total_games']:,}"
                    )
                self._write_status()

            start_c = trainer.cycle
            for _ in range(cycles):
                if self.stop_event.is_set():
                    break
                res = trainer.run_single_cycle(log_fn=self._append_log, progress_cb=_on_v3_prog, console_progress=True)
                with self._lock:
                    self.prog_done = int(res["cycle"])
                    self.prog_total = max(int(res["cycle"]), start_c + cycles)
                    self.prog_stats = (
                        f"Cycle {res['cycle']} | Promo WR={res['promotion']['wr_pct']}% "
                        f"(1sLB={res['promotion']['ci95_1s_lo_pct']}%) | Graduated={res['graduated']}"
                    )
                self._write_status()
                gc.collect()
                if trainer.graduated and not continue_after_graduation:
                    self._append_log("V3 Master Fighter GRADUATED & PERMANENTLY FROZEN!")
                    break
                if trainer.apex_graduated and continue_after_graduation:
                    self._append_log("V3 Master Fighter REACHED APEX MYTHIC (>=85% 1sLB vs 1-Ply)!")
                    break

            stopped = self.stop_event.is_set()
            with self._lock:
                self.state = "idle"
                self.prog_title = (
                    f"PC #2 V3 Master Fighter Paused cleanly (Cycle {trainer.cycle})"
                    if stopped
                    else f"PC #2 V3 Master Fighter Complete ({trainer.cycle - start_c} cycles | Graduated={trainer.graduated})"
                )
            self._mark_cmd(cmd, "stopped" if stopped else "done")
            if not stopped:
                play_training_complete_sound_10s()
        except Exception as exc:
            self._append_log(f"ERROR in V3 Master Fighter (P2): {exc}")
            with self._lock:
                self.state = "idle"
                self.prog_title = f"PC #2 V3 Master Error: {exc}"
            self._mark_cmd(cmd, "error")
        finally:
            self._write_status()

    def _run_v3_deck_league_worker(
        self, cmd: Dict[str, Any], generations: int, rounds: int, allow_fb: bool
    ) -> None:
        self._append_log(
            f"Started ARENA LAB V3 42-DECK LEAGUE (P3 - FROZEN MASTER) on PC #2 | gens={generations}, rounds={rounds}"
        )
        try:
            from trainer.deck_league_v3 import (
                DeckLeagueConfigV3,
                GenerationalDeckLeagueV3,
                load_frozen_master_v3,
            )

            pilot, pinfo = load_frozen_master_v3(self.db, allow_champion_fallback=allow_fb)
            cfg = DeckLeagueConfigV3(generations=generations, rounds_per_model_per_gen=rounds)
            league = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=self.db)
            for g in range(generations):
                if self.stop_event.is_set():
                    break
                with self._lock:
                    self.prog_title = f"[PC #2 V3 42-Deck League (P3)] Generation {g + 1}/{generations} (Frozen Master SHA OK)"
                    self.prog_done = g
                    self.prog_total = max(1, generations)
                    self.prog_stats = f"Evolving 42 decks + writing pure V3 logs_v3/ analytics audit (Gen {g + 1}/{generations})..."
                self._write_status()
                rep = league.run_generation(log_fn=self._append_log)
                with self._lock:
                    self.prog_done = g + 1
                    self.prog_stats = (
                        f"Gen {rep['generation']} | Swaps={rep['accepted_swaps']} | "
                        f"Settled={rep['settled_count']}/{rep['models_evaluated']} | "
                        f"Analytics Matches={rep.get('analytics_matches_recorded', 0)} | FreezeSHA=OK"
                    )
                self._write_status()
                gc.collect()
            stopped = self.stop_event.is_set()
            with self._lock:
                self.state = "idle"
                self.prog_title = (
                    "PC #2 V3 42-Deck League Paused cleanly."
                    if stopped
                    else "PC #2 V3 42-Deck League Complete (logs_v3/ & 42 Decks Ready)!"
                )
            self._mark_cmd(cmd, "stopped" if stopped else "done")
            if not stopped:
                play_training_complete_sound_10s()
        except Exception as exc:
            self._append_log(f"ERROR in V3 Deck League (P3): {exc}")
            with self._lock:
                self.state = "idle"
                self.prog_title = f"PC #2 V3 Deck League Error: {exc}"
            self._mark_cmd(cmd, "error")
        finally:
            self._write_status()


if __name__ == "__main__":
    PC2HeadlessWorker().run_forever()
