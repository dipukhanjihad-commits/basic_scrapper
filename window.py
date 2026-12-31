"""Window for scraper.py: pick a source and optional limits, get a CSV file."""
import ctypes
import os
import queue
import sys
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

import scraper

TITLE = "Web Scraper"
HERE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent


def build_fields(form):
    names = sorted(p.stem for p in (Path(scraper.__file__).resolve().parent / "sources").glob("*.json"))
    source = ttk.Combobox(form, values=names, state="readonly")
    if names:
        source.current(0)
    fields = {"source": source, "max-pages": ttk.Entry(form), "max-items": ttk.Entry(form)}
    labels = ("Source", "Most pages (optional)", "Most items (optional)")
    for row, (label, field) in enumerate(zip(labels, fields.values())):
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
        field.grid(row=row, column=1, sticky="w", pady=4)
    return fields


def read_job(fields):
    args = []
    for name, field in fields.items():
        value = field.get().strip()
        if not value:
            continue
        if name != "source" and not (value.isdecimal() and int(value) > 0):
            raise ValueError("The limits must be whole numbers above 0, or empty.")
        args += [f"--{name}", value]
    return lambda: scraper.main(args)


class Stopped(BaseException):
    """Raised inside the running job when Stop is pressed, so its cleanup still runs."""


class Log:
    """Stands in for the console: the job prints here, the window shows it."""

    encoding = "utf-8"

    def __init__(self):
        self.lines = queue.Queue()

    def write(self, text):
        self.lines.put(text)
        return len(text)

    def flush(self):
        pass


class Window:
    def __init__(self, root):
        self.root = root
        self.log = Log()
        self.worker = None
        self.closing = False
        root.title(TITLE)
        root.geometry("760x520")
        root.minsize(560, 380)
        root.protocol("WM_DELETE_WINDOW", self.close)

        form = ttk.Frame(root, padding=12)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        self.fields = build_fields(form)
        row = form.grid_size()[1]
        self.folder = tk.StringVar(value=str(HERE))
        ttk.Label(form, text="Save in").grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
        ttk.Entry(form, textvariable=self.folder).grid(row=row, column=1, sticky="ew")
        ttk.Button(form, text="Browse...", command=self.browse).grid(row=row, column=2, padx=(8, 0))

        bar = ttk.Frame(root, padding=(12, 0, 12, 8))
        bar.pack(fill="x")
        self.start_button = ttk.Button(bar, text="Start", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(bar, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=8)
        self.status = ttk.Label(bar, text="Ready")
        self.status.pack(side="left")

        self.text = scrolledtext.ScrolledText(root, state="disabled", wrap="word", font=("Consolas", 10))
        self.text.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.poll()

    def browse(self):
        folder = filedialog.askdirectory(initialdir=self.folder.get() or str(HERE))
        if folder:
            self.folder.set(folder)

    def start(self):
        try:
            job = read_job(self.fields)
            os.chdir(self.folder.get())  # the job saves into the current folder
        except (ValueError, OSError) as exc:
            messagebox.showwarning(TITLE, str(exc))
            return
        self.stopping = False
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.status.config(text="Working...")
        self.worker = threading.Thread(target=self.work, args=(job,), daemon=True)
        self.worker.start()

    def work(self, job):
        self.result = "Finished"
        try:
            if job():
                self.result = "Failed, see the log"
        except Stopped:
            self.result = "Stopped"
        except BaseException:
            self.result = "Failed, see the log"
            self.log.lines.put(traceback.format_exc())

    def stop(self):
        if messagebox.askyesno(TITLE, "Stop now? Results that are not saved yet are lost."):
            self.request_stop()

    def request_stop(self):
        if self.worker and not self.stopping:  # once only, so the cleanup is not interrupted
            self.stopping = True
            ctypes.pythonapi.PyThreadState_SetAsyncExc(
                ctypes.c_ulong(self.worker.ident), ctypes.py_object(Stopped))
            self.status.config(text="Stopping...")

    def close(self):
        if self.worker is None:
            self.root.destroy()
        elif messagebox.askyesno(TITLE, "Still working. Stop and close? Results that are not saved yet are lost."):
            self.closing = True
            self.request_stop()

    def poll(self):
        done = self.worker is not None and not self.worker.is_alive()
        parts = []
        while not self.log.lines.empty():
            parts.append(self.log.lines.get())
        if parts:
            self.text.config(state="normal")
            self.text.insert("end", "".join(parts))
            self.text.see("end")
            self.text.config(state="disabled")
        if done:
            self.worker = None
            self.start_button.config(state="normal")
            self.stop_button.config(state="disabled")
            self.status.config(text=self.result)
            if self.closing:
                self.root.destroy()
                return
        self.root.after(100, self.poll)


def main():
    root = tk.Tk()
    window = Window(root)
    sys.stdout = sys.stderr = window.log
    root.mainloop()


if __name__ == "__main__":
    main()
