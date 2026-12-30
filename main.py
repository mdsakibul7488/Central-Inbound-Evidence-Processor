
import csv
import json
import re
import shutil
import threading
from collections import Counter
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2
import pytesseract

APP_DIR = Path(__file__).resolve().parent
CONFIG_FILE = APP_DIR / "config.json"
RESULTS_DIR = APP_DIR / "results"

DEFAULT_CONFIG = {
    "verified_folder": "",
    "ocr_seconds": 3.5,
    "frame_step": 0.40,
    "upscale": 2.5,
    "id_regex": r"\b[A-Z]{2}\d{6}[A-Z0-9]{6}\b"
}

def load_config():
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            cfg = DEFAULT_CONFIG.copy()
            cfg.update(data)
            return cfg
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

def normalize_id(value):
    return re.sub(r"[^A-Z0-9]", "", value.upper())

def extract_candidates(text, pattern):
    found = re.findall(pattern, text.upper())
    return [normalize_id(x) for x in found if normalize_id(x)]

def preprocess(frame, upscale=2.5):
    h, w = frame.shape[:2]
    frame = cv2.resize(frame, (int(w * upscale), int(h * upscale)), interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return [
        gray,
        cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11)
    ]

def scan_video(video_path, cfg, progress_callback=None):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {"ok": False, "error": "Cannot open video.", "candidates": []}

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps if fps else 0
    scan_until = min(float(cfg["ocr_seconds"]), max(duration, 0.1))
    step = max(float(cfg["frame_step"]), 0.15)
    counter = Counter()
    raw_hits = []

    t = 0.0
    while t <= scan_until:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok:
            for variant in preprocess(frame, float(cfg["upscale"])):
                for psm in (6, 11):
                    text = pytesseract.image_to_string(variant, config=f"--psm {psm}")
                    for hit in extract_candidates(text, cfg["id_regex"]):
                        counter[hit] += 1
                        raw_hits.append((t, psm, hit))
        if progress_callback:
            progress_callback(min(t / scan_until, 1.0))
        t += step

    cap.release()
    return {
        "ok": True,
        "duration": duration,
        "candidates": [{"id": k, "hits": v} for k, v in counter.most_common()],
        "raw_hits": raw_hits
    }

def unique_ids_from_text(text):
    result = []
    seen = set()
    for line in text.splitlines():
        value = normalize_id(line.strip())
        if value and value not in seen:
            result.append(value)
            seen.add(value)
    return result

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Central Inbound - Ticket Evidence Processor")
        self.geometry("980x760")
        self.minsize(900, 680)
        self.cfg = load_config()
        self.video_folder = tk.StringVar()
        self.date_var = tk.StringVar(value=datetime.now().strftime("%d-%b-%Y"))
        self.batch_var = tk.StringVar(value="BATCH-0001")
        self.verified_var = tk.StringVar(value=self.cfg.get("verified_folder", ""))
        self.status_var = tk.StringVar(value="Ready")
        self.progress_var = tk.DoubleVar(value=0)
        self.build_ui()

    def build_ui(self):
        pad = {"padx": 10, "pady": 6}

        top = ttk.LabelFrame(self, text="Batch")
        top.pack(fill="x", **pad)
        ttk.Label(top, text="Date").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(top, textvariable=self.date_var, width=22).grid(row=0, column=1, sticky="w", padx=8)
        ttk.Label(top, text="Batch ID").grid(row=0, column=2, sticky="w", padx=8)
        ttk.Entry(top, textvariable=self.batch_var, width=22).grid(row=0, column=3, sticky="w", padx=8)

        drive = ttk.LabelFrame(self, text="Google Drive (local synced folder)")
        drive.pack(fill="x", **pad)
        ttk.Label(drive, text="VERIFIED folder").grid(row=0, column=0, sticky="w", padx=8, pady=8)
        ttk.Entry(drive, textvariable=self.verified_var, width=78).grid(row=0, column=1, padx=8, sticky="ew")
        ttk.Button(drive, text="Browse", command=self.choose_verified).grid(row=0, column=2, padx=8)
        drive.columnconfigure(1, weight=1)

        videos = ttk.LabelFrame(self, text="Videos")
        videos.pack(fill="x", **pad)
        ttk.Entry(videos, textvariable=self.video_folder).pack(side="left", fill="x", expand=True, padx=8, pady=8)
        ttk.Button(videos, text="Select Video Folder", command=self.choose_videos).pack(side="left", padx=8)

        ids = ttk.LabelFrame(self, text="Consignment IDs - paste one ID per line")
        ids.pack(fill="both", expand=False, **pad)
        self.id_text = tk.Text(ids, height=12, wrap="none")
        self.id_text.pack(fill="both", expand=True, padx=8, pady=8)

        actions = ttk.Frame(self)
        actions.pack(fill="x", **pad)
        ttk.Button(actions, text="PROCESS BATCH", command=self.start_process).pack(side="left", padx=8)
        ttk.Button(actions, text="Clear IDs", command=lambda: self.id_text.delete("1.0", "end")).pack(side="left", padx=8)
        ttk.Button(actions, text="Save Settings", command=self.save_settings).pack(side="left", padx=8)

        ttk.Label(self, textvariable=self.status_var).pack(fill="x", padx=18, pady=(4, 2))
        ttk.Progressbar(self, variable=self.progress_var, maximum=100).pack(fill="x", padx=18, pady=(0, 8))

        result_frame = ttk.LabelFrame(self, text="Results")
        result_frame.pack(fill="both", expand=True, padx=10, pady=6)
        self.result = tk.Text(result_frame, height=16, wrap="word")
        self.result.pack(fill="both", expand=True, padx=8, pady=8)

    def choose_verified(self):
        folder = filedialog.askdirectory(title="Select Google Drive VERIFIED folder")
        if folder:
            self.verified_var.set(folder)

    def choose_videos(self):
        folder = filedialog.askdirectory(title="Select folder containing downloaded WhatsApp videos")
        if folder:
            self.video_folder.set(folder)

    def save_settings(self):
        self.cfg["verified_folder"] = self.verified_var.get().strip()
        save_config(self.cfg)
        messagebox.showinfo("Saved", "Settings saved.")

    def log(self, text):
        self.result.insert("end", text + "\n")
        self.result.see("end")

    def start_process(self):
        threading.Thread(target=self.process_batch, daemon=True).start()

    def process_batch(self):
        try:
            self.progress_var.set(0)
            video_dir = Path(self.video_folder.get().strip())
            verified_dir = Path(self.verified_var.get().strip())
            batch_id = self.batch_var.get().strip()
            date_value = self.date_var.get().strip()
            ids = unique_ids_from_text(self.id_text.get("1.0", "end"))

            if not video_dir.is_dir():
                messagebox.showerror("Error", "Select a valid video folder.")
                return
            if not verified_dir.is_dir():
                messagebox.showerror("Error", "Select the local Google Drive VERIFIED folder first.")
                return
            if not batch_id:
                messagebox.showerror("Error", "Batch ID is required.")
                return
            if not ids:
                messagebox.showerror("Error", "Paste at least one Consignment ID.")
                return

            id_set = set(ids)
            videos = sorted([p for p in video_dir.iterdir()
                             if p.is_file() and p.suffix.lower() in {".mp4", ".mpeg4", ".mov", ".mkv", ".avi"}])
            if not videos:
                messagebox.showerror("Error", "No supported videos found.")
                return

            RESULTS_DIR.mkdir(exist_ok=True)
            batch_result_file = RESULTS_DIR / f"{batch_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

            self.log("")
            self.log(f"=== {batch_id} ===")
            self.log(f"Videos: {len(videos)} | IDs: {len(ids)}")
            self.log("Processing...")

            rows = []
            used_ids = set()
            verified_count = 0

            for idx, video in enumerate(videos, start=1):
                self.status_var.set(f"Processing {idx}/{len(videos)}: {video.name}")

                def cb(frac, idx=idx):
                    self.progress_var.set(((idx - 1) + frac) / len(videos) * 100)

                result = scan_video(video, self.cfg, cb)
                candidate_ids = [x["id"] for x in result.get("candidates", [])] if result.get("ok") else []
                matched = [x for x in candidate_ids if x in id_set and x not in used_ids]

                status = "REVIEW"
                matched_id = ""
                reason = ""

                if len(matched) == 1:
                    matched_id = matched[0]
                    status = "VERIFIED"
                    used_ids.add(matched_id)
                    destination = verified_dir / video.name
                    if destination.exists():
                        destination = verified_dir / f"{video.stem}_{batch_id}{video.suffix}"
                    shutil.copy2(video, destination)
                    verified_count += 1
                elif len(matched) > 1:
                    reason = "MULTIPLE_ID_CANDIDATES_MATCHED"
                elif candidate_ids:
                    reason = "OCR_ID_NOT_IN_SUPPLIED_ID_LIST"
                else:
                    reason = "NO_ID_DETECTED"

                rows.append({
                    "Date": date_value,
                    "Batch_ID": batch_id,
                    "Video_File_Name": video.name,
                    "Detected_ID": matched_id,
                    "Status": status,
                    "Match_Method": "VISUAL_OCR",
                    "Reason": reason,
                    "Candidates": " | ".join(candidate_ids[:10]),
                    "Created_At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

                self.log(f"[{'OK' if status == 'VERIFIED' else 'REVIEW'}] {video.name} -> {matched_id or reason}")

            unmatched_ids = sorted(id_set - used_ids)
            unmatched_videos = sum(1 for r in rows if r["Status"] != "VERIFIED")

            with batch_result_file.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)

            self.progress_var.set(100)
            self.status_var.set("Batch processing complete.")
            self.log("")
            self.log("=== SUMMARY ===")
            self.log(f"Videos: {len(videos)}")
            self.log(f"IDs: {len(ids)}")
            self.log(f"Verified: {verified_count}")
            self.log(f"Unmatched/Review videos: {unmatched_videos}")
            self.log(f"Unmatched IDs: {len(unmatched_ids)}")
            if unmatched_ids:
                self.log("Unmatched IDs: " + ", ".join(unmatched_ids))
            self.log(f"CSV result: {batch_result_file}")

            messagebox.showinfo(
                "Batch Complete",
                f"Videos: {len(videos)}\nIDs: {len(ids)}\nVerified: {verified_count}\n"
                f"Review: {unmatched_videos}\nUnmatched IDs: {len(unmatched_ids)}"
            )
        except Exception as exc:
            self.status_var.set("Error")
            self.log(f"ERROR: {type(exc).__name__}: {exc}")
            messagebox.showerror("Processing Error", str(exc))

if __name__ == "__main__":
    App().mainloop()
