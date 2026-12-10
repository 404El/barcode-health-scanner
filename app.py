import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

import cv2
from PIL import Image, ImageTk

from scanner import find_barcodes
from off_client import lookup
from health import summarize

NUTRISCORE_COLORS = {"A": "#038141", "B": "#85BB2F", "C": "#FECB02", "D": "#EE8100", "E": "#E63E11"}
NOVA_COLORS = {1: "#038141", 2: "#85BB2F", 3: "#EE8100", 4: "#E63E11"}
LEVEL_COLORS = {"low": "#d8f0d2", "moderate": "#fff1c2", "high": "#f9d0c4"}


class ScannerApp:
    def __init__(self, root):
        self.root = root
        root.title("Barcode Health Scanner")
        root.protocol("WM_DELETE_WINDOW", self.close)   # clean up when the window is closed

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        self.results = queue.Queue()   # background thread -> UI thread
        self.cache = {}                # barcode -> summary, so re-scans are instant
        self.last_code = None
        self.last_seen = 0.0

        self.build_ui()
        self.update_frame()
        self.check_results()

    # ---------------- layout ----------------
    def build_ui(self):
        bold = ("Segoe UI", 11, "bold")

        # Left: video + status + manual entry
        left = ttk.Frame(self.root, padding=10)
        left.grid(row=0, column=0, sticky="n")

        self.video = tk.Label(left, bg="black", width=640, height=360)
        self.video.pack()

        self.status = tk.StringVar(value="Hold a barcode up to the camera.")
        ttk.Label(left, textvariable=self.status, foreground="#555").pack(anchor="w", pady=(6, 0))

        entry_row = ttk.Frame(left)
        entry_row.pack(anchor="w", pady=(8, 0))
        ttk.Label(entry_row, text="Or type a barcode:").pack(side="left")
        self.code_entry = ttk.Entry(entry_row, width=16)
        self.code_entry.pack(side="left", padx=6)
        self.code_entry.bind("<Return>", lambda e: self.manual_lookup())
        ttk.Button(entry_row, text="Look up", command=self.manual_lookup).pack(side="left")

        # Right: product info
        right = ttk.Frame(self.root, padding=10)
        right.grid(row=0, column=1, sticky="nsew")

        self.name = tk.StringVar(value="No product scanned yet")
        ttk.Label(right, textvariable=self.name, font=("Segoe UI", 16, "bold"),
                  wraplength=450).pack(anchor="w")
        self.subtitle = tk.StringVar()
        ttk.Label(right, textvariable=self.subtitle, foreground="#555").pack(anchor="w")

        badges = ttk.Frame(right)
        badges.pack(anchor="w", pady=(10, 4))
        self.nutri_badge = tk.Label(badges, text="Nutri-Score ?", bg="#999", fg="white",
                                    font=bold, padx=10, pady=4)
        self.nutri_badge.pack(side="left")
        self.nova_badge = tk.Label(badges, text="NOVA ?", bg="#999", fg="white",
                                   font=bold, padx=10, pady=4)
        self.nova_badge.pack(side="left", padx=8)

        self.score_text = tk.StringVar()
        ttk.Label(right, textvariable=self.score_text, foreground="#555").pack(anchor="w")
        self.warnings = tk.StringVar()
        ttk.Label(right, textvariable=self.warnings, foreground="#B3261E",
                  wraplength=450).pack(anchor="w", pady=(4, 0))

        ttk.Label(right, text="Nutrition per 100 g", font=bold).pack(anchor="w", pady=(10, 2))
        self.table = ttk.Treeview(right, columns=("amount", "level"), height=8)
        self.table.heading("#0", text="Nutrient")
        self.table.heading("amount", text="Amount")
        self.table.heading("level", text="Level")
        self.table.column("#0", width=160)
        self.table.column("amount", width=100, anchor="e")
        self.table.column("level", width=100, anchor="center")
        for lvl, color in LEVEL_COLORS.items():
            self.table.tag_configure(lvl, background=color)
        self.table.pack(anchor="w")

        self.allergens = tk.StringVar()
        self.additives = tk.StringVar()
        ttk.Label(right, textvariable=self.allergens, wraplength=450).pack(anchor="w", pady=(8, 0))
        ttk.Label(right, textvariable=self.additives, wraplength=450).pack(anchor="w")

        ttk.Label(right, text="Ingredients", font=bold).pack(anchor="w", pady=(10, 2))
        self.ingredients = tk.Text(right, height=5, width=55, wrap="word", relief="flat")
        self.ingredients.pack(anchor="w")

        ttk.Label(right, text="Data: Open Food Facts (crowd-sourced). Always check the package.",
                  foreground="#888").pack(anchor="w", pady=(8, 0))

    # ---------------- camera ----------------
    def update_frame(self):
        ok, frame = self.cap.read()
        if ok:
            for code, (x, y, w, h) in find_barcodes(frame):
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 0), 3)
                cv2.putText(frame, code, (x, max(25, y - 10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 200, 0), 2)
                self.on_barcode(code)

            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))  # OpenCV is BGR, PIL is RGB
            image.thumbnail((640, 360))
            self.photo = ImageTk.PhotoImage(image)   # must keep a reference, or Python deletes it
            self.video.configure(image=self.photo, width=image.width, height=image.height)

        self.root.after(15, self.update_frame)        # schedule the next frame

    def on_barcode(self, code):
        # The same barcode shows up in ~30 frames a second, so only react once.
        now = time.time()
        if code == self.last_code and now - self.last_seen < 3:
            self.last_seen = now
            return
        self.last_code, self.last_seen = code, now
        self.root.bell()          # little beep
        self.start_lookup(code)

    def manual_lookup(self):
        code = self.code_entry.get().strip()
        if code.isdigit():
            self.start_lookup(code)
        else:
            self.status.set("Barcodes are numbers only.")

    # ---------------- lookups ----------------
    def start_lookup(self, code):
        if code in self.cache:
            self.show(self.cache[code])
            self.status.set(f"{code} (already looked up)")
            return
        self.status.set(f"Scanned {code}, looking it up…")
        threading.Thread(target=self.lookup_worker, args=(code,), daemon=True).start()

    def lookup_worker(self, code):
        """Runs on a background thread. Never touch Tkinter widgets here!"""
        try:
            product = lookup(code)
            result = summarize(product) if product else None
            self.results.put((code, result))
        except Exception as e:
            self.results.put((code, e))

    def check_results(self):
        """Runs on the main thread every 100 ms and shows any finished lookups."""
        try:
            while True:
                code, result = self.results.get_nowait()
                if result is None:
                    self.status.set(f"{code} isn't in Open Food Facts yet.")
                elif isinstance(result, Exception):
                    self.status.set(f"Lookup failed: {result}")
                else:
                    self.cache[code] = result
                    self.show(result)
                    self.status.set(f"Found {code}.")
        except queue.Empty:
            pass
        self.root.after(100, self.check_results)

    # ---------------- display ----------------
    def show(self, s):
        self.name.set(s["name"])
        self.subtitle.set("  ·  ".join(p for p in (s["brand"], s["quantity"]) if p))

        grade = s["nutriscore"]
        self.nutri_badge.configure(
            text=f"Nutri-Score {grade or '?'}",
            bg=NUTRISCORE_COLORS.get(grade, "#999"),
            fg="black" if grade == "C" else "white")
        self.nova_badge.configure(
            text=f"NOVA {s['nova'] or '?'}",
            bg=NOVA_COLORS.get(s["nova"], "#999"))
        self.score_text.set(f"{s['nutriscore_text']}  ·  {s['nova_text']}")
        self.warnings.set("⚠ " + ", ".join(s["warnings"]) if s["warnings"] else "")

        self.table.delete(*self.table.get_children())
        for label, amount, unit, lvl in s["nutrients"]:
            amt = f"{amount:g} {unit}" if amount is not None else "-"
            self.table.insert("", "end", text=label, values=(amt, lvl),
                              tags=(lvl,) if lvl else ())

        self.allergens.set("Allergens: " + (", ".join(s["allergens"]) or "none listed"))
        self.additives.set("Additives: " + (", ".join(s["additives"]) or "none listed"))

        self.ingredients.delete("1.0", "end")
        self.ingredients.insert("1.0", s["ingredients"] or "No ingredient list available.")

    def close(self):
        self.cap.release()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    ScannerApp(root)
    root.mainloop()