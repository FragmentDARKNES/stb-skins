import os, shutil, subprocess, threading, zipfile, ctypes
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
import requests

VERSION = "1.0.0"
ZIP_URL = "https://github.com/FragmentDARKNES/astral-l/raw/main/Astral-l.zip"
INSTALL_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / "Astral-l"
EXE_NAME = "Astral-l.exe"

PINK_BG = "#0d0818"; PINK_PANEL = "#1a0f2e"; PINK_ACCENT = "#b388ff"; PINK_TEXT = "#e1bee7"

def make_shortcut(target, name="Astral-l"):
    try:
        ps = (
            '$s=(New-Object -COM WScript.Shell).CreateShortcut([Environment]::GetFolderPath("Desktop")+"\\' + name + '.lnk");'
            '$s.TargetPath="' + str(target) + '";$s.WorkingDirectory="' + str(target.parent) + '";$s.Save()'
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    except Exception: pass

class Installer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Astral-l Setup")
        self.geometry("460x300")
        self.configure(bg=PINK_BG)
        self.resizable(False, False)
        self._logo = None
        try:
            from PIL import Image, ImageTk
            p = Path(__file__).parent / "logo.png"
            if p.exists():
                self._logo = ImageTk.PhotoImage(Image.open(p).resize((80, 80)))
                tk.Label(self, image=self._logo, bg=PINK_BG).pack(pady=(16, 4))
        except Exception: pass
        tk.Label(self, text="ASTRAL-L", fg=PINK_TEXT, bg=PINK_BG, font=("Consolas", 20, "bold")).pack()
        tk.Label(self, text="Установка лаунчера Astral-l", fg="#b39ddb", bg=PINK_BG, font=("Consolas", 10)).pack(pady=(0, 10))
        self.status = tk.Label(self, text="Готов к установке", fg=PINK_ACCENT, bg=PINK_BG, font=("Consolas", 10))
        self.status.pack()
        self.bar = tk.Canvas(self, width=360, height=12, bg=PINK_PANEL, highlightthickness=1, highlightbackground=PINK_ACCENT)
        self.bar.pack(pady=8)
        self.fill = self.bar.create_rectangle(2, 2, 2, 10, fill=PINK_ACCENT, outline="")
        self.btn = tk.Button(self, text="УСТАНОВИТЬ", bg="#4b1d8f", fg="white", activebackground="#7c4dff", font=("Consolas", 12, "bold"), relief="flat", padx=20, pady=8, command=self.install)
        self.btn.pack(pady=10)
        tk.Label(self, text="Папка: " + str(INSTALL_DIR), fg="#7c4dff", bg=PINK_BG, font=("Consolas", 8)).pack(side="bottom", pady=6)

    def set_status(self, t): self.status.configure(text=t)
    def set_progress(self, v): self.bar.coords(self.fill, 2, 2, 2 + int(356 * v), 10)

    def install(self):
        self.btn.configure(state="disabled")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        try:
            INSTALL_DIR.mkdir(parents=True, exist_ok=True)
            tmp = INSTALL_DIR / "Astral-l.zip"
            self.set_status("Скачиваю Astral-l.zip...")
            r = requests.get(ZIP_URL, timeout=120, stream=True)
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0) or 0)
            done = 0
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(8192):
                    if not chunk: continue
                    f.write(chunk); done += len(chunk)
                    if total: self.after(0, lambda v=done/total: self.set_progress(v))
            self.set_status("Распаковываю...")
            with zipfile.ZipFile(tmp, "r") as z: z.extractall(INSTALL_DIR)
            tmp.unlink(missing_ok=True)
            exe = INSTALL_DIR / EXE_NAME
            if not exe.exists():
                cands = list(INSTALL_DIR.rglob("*.exe"))
                if cands: exe = cands[0]
            make_shortcut(exe)
            self.set_status("Готово! Запускаю Astral-l...")
            self.set_progress(1.0)
            if exe.exists(): subprocess.Popen([str(exe)], cwd=str(exe.parent))
            self.after(1500, self.destroy)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Ошибка установки", str(e)))
            self.after(0, lambda: self.btn.configure(state="normal"))
            self.set_status("Ошибка установки")

if __name__ == "__main__":
    Installer().mainloop()
