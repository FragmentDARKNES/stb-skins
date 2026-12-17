import hashlib, json, math, os, random, shutil, subprocess, sys, threading, uuid
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk
import customtkinter as ctk
import minecraft_launcher_lib
import requests
from PIL import Image, ImageTk

ctk.set_appearance_mode("dark")
BASE = Path(sys._MEIPASS) if hasattr(sys, "_MEIPASS") else Path(__file__).parent
MC_DIR = minecraft_launcher_lib.utils.get_minecraft_directory()
LOGO = BASE / "logo.png"
SKIN_URL = "https://fragmentdarknes.github.io/stb-skins/"
OPT_MODS = ["sodium", "lithium", "ferrite-core", "immediatelyfast", "fabric-api"]
APRIL = ["25w14craftmine", "24w14potato", "23w13a_or_b", "22w13oneBlockAtATime", "20w14∞", "2.0"]

def offline_uuid(name):
    h = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))

def dl_mod(slug, ver, mods_dir, cb=None):
    r = requests.get(f"https://api.modrinth.com/v2/project/{slug}/version",
                     params={"loaders": '["fabric"]', "game_versions": f'["{ver}"]'}, timeout=15).json()
    if not r: raise RuntimeError(f"Нет мода {slug} для {ver}")
    f = r[0]["files"][0]
    dst = mods_dir / f["filename"]
    if not dst.exists():
        if cb: cb(f"Качаю {f['filename']}...")
        dst.write_bytes(requests.get(f["url"], timeout=40).content)
    return dst

def dl_meteor(mods_dir):
    r = requests.get("https://api.github.com/repos/MeteorDevelopment/meteor-client/releases/latest", timeout=15).json()
    jar = next((a for a in r.get("assets", []) if a["name"].endswith(".jar")), None)
    if not jar: raise RuntimeError("Meteor JAR не найден")
    dst = mods_dir / jar["name"]
    if not dst.exists(): dst.write_bytes(requests.get(jar["browser_download_url"], timeout=40).content)
    return dst

def install_skins():
    mods, csl = Path(MC_DIR) / "mods", Path(MC_DIR) / "CustomSkinLoader"
    mods.mkdir(exist_ok=True); csl.mkdir(exist_ok=True)
    jar = mods / "CustomSkinLoader_Universal.jar"
    if not jar.exists():
        try:
            r = requests.get("https://api.github.com/repos/xfl03/CustomSkinLoader/releases/latest", timeout=15).json()
            a = next((x for x in r.get("assets", []) if x["name"].endswith(".jar")), None)
            if a: jar.write_bytes(requests.get(a["browser_download_url"], timeout=40).content)
        except Exception: pass
    cfg = {"version": "14.10", "loadlist": [{"name": "STB", "type": "CustomSkinAPI", "root": SKIN_URL}], "enableCape": False}
    (csl / "CustomSkinLoader.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SANTA BARBARA #STB")
        self.geometry("900x600")
        self.configure(fg_color="#050806")
        self.resizable(False, False)
        self.phase = 0; self.scan_y = 0; self.pulse_jar = None
        if LOGO.exists():
            try:
                self._ic = ImageTk.PhotoImage(Image.open(LOGO).resize((64, 64)))
                self.iconphoto(True, self._ic)
            except Exception: pass

        self.side = ctk.CTkFrame(self, width=220, fg_color="#080e0a", corner_radius=0)
        self.side.pack(side="left", fill="y"); self.side.pack_propagate(False)

        hdr = ctk.CTkFrame(self.side, fg_color="transparent"); hdr.pack(pady=14, padx=12, fill="x")
        if LOGO.exists():
            im = Image.open(LOGO).resize((60, 60))
            self.limg = ctk.CTkImage(light_image=im, dark_image=im, size=(60, 60))
            ctk.CTkLabel(hdr, image=self.limg, text="").pack(side="left", padx=(0, 10))
        ctk.CTkLabel(hdr, text="SANTA\nBARBARA #STB", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color="#2ecc71", justify="left").pack(side="left")

        box = ctk.CTkFrame(self.side, fg_color="#0c140e", border_color="#184d2c", border_width=1)
        box.pack(padx=10, pady=6, fill="x")
        ctk.CTkLabel(box, text="НИК:", text_color="#6b8f77").pack(anchor="w", padx=8, pady=(6, 0))
        self.nick = ctk.CTkEntry(box, fg_color="#050a06", border_color="#1e8449"); self.nick.insert(0, "ol1ve_kill"); self.nick.pack(padx=8, pady=4, fill="x")
        ctk.CTkLabel(box, text="ОЗУ (ГБ):", text_color="#6b8f77").pack(anchor="w", padx=8)
        self.ram = ctk.CTkComboBox(box, values=["2", "4", "6", "8"], fg_color="#050a06", border_color="#1e8449"); self.ram.set("4"); self.ram.pack(padx=8, pady=(2, 8), fill="x")

        self.skin_on = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.side, text="Скины STB", variable=self.skin_on, text_color="#9ed4ad").pack(padx=14, pady=6, anchor="w")

        self.nav = {}
        for k, t in [("main", "▶ ГЛАВНАЯ"), ("clients", "⚡ КЛИЕНТЫ"), ("mods", "📦 МОДЫ"), ("files", "📁 ФАЙЛЫ"), ("april", "☠ 1 АПРЕЛЯ")]:
            b = ctk.CTkButton(self.side, text=t, anchor="w", height=38, fg_color="transparent", hover_color="#102417", text_color="#b8d8c2", command=lambda x=k: self.go(x))
            b.pack(padx=10, pady=3, fill="x"); self.nav[k] = b

        self.right = ctk.CTkFrame(self, fg_color="transparent"); self.right.pack(side="left", fill="both", expand=True)
        self.top_cv = tk.Canvas(self.right, height=44, bg="#040a06", highlightthickness=0); self.top_cv.pack(fill="x")
        self.title_lbl = ctk.CTkLabel(self.right, text="ГЛАВНАЯ", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color="#2ecc71")
        self.title_lbl.pack(anchor="w", padx=16, pady=6)

        self.body = ctk.CTkFrame(self.right, fg_color="transparent"); self.body.pack(fill="both", expand=True, padx=14)
        self.pages = {}
        self.build_main(); self.build_clients(); self.build_mods(); self.build_files(); self.build_april()

        foot = ctk.CTkFrame(self.right, height=74, fg_color="#07100a"); foot.pack(fill="x", side="bottom"); foot.pack_propagate(False)
        lf = ctk.CTkFrame(foot, fg_color="transparent"); lf.pack(side="left", fill="both", expand=True, padx=14, pady=8)
        self.status = ctk.CTkLabel(lf, text="Готов", font=ctk.CTkFont(family="Consolas", size=11), text_color="#9ed4ad"); self.status.pack(anchor="w")
        self.bar = ctk.CTkProgressBar(lf, progress_color="#2ecc71", fg_color="#122418"); self.bar.pack(fill="x", pady=(8, 0)); self.bar.set(0)
        self.go_btn = ctk.CTkButton(foot, text="🚀 ЗАПУСТИТЬ", width=190, height=46, fg_color="#145a32", border_color="#2ecc71", border_width=2, font=ctk.CTkFont(size=14, weight="bold"), command=self.launch)
        self.go_btn.pack(side="right", padx=14, pady=14)

        self.go("main"); self.anim()

    def build_main(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["main"] = p
        l = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); l.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(l, text="ПРЕВЬЮ СКИНА", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(pady=(10, 4))
        self.sk_cv = tk.Canvas(l, width=170, height=210, bg="#040805", highlightthickness=1, highlightbackground="#1e8449"); self.sk_cv.pack(pady=4)
        ctk.CTkButton(l, text="🔄 Обновить скин", height=28, fg_color="#102a18", command=self.load_skin).pack(pady=6)

        r = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); r.pack(side="left", fill="both", expand=True, padx=(6, 0))
        ctk.CTkLabel(r, text="БЫСТРЫЙ ЗАПУСК (ПИРАТКА)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        ctk.CTkLabel(r, text="Версия Minecraft:").pack(anchor="w", padx=14)
        vers = self.get_vers()
        self.rel_combo = ctk.CTkComboBox(r, values=vers, fg_color="#050a06", border_color="#1e8449"); self.rel_combo.set(vers[0]); self.rel_combo.pack(padx=14, pady=6, fill="x")
        self.opt_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(r, text="Оптимизация (Fabric + Sodium/Lithium)", variable=self.opt_var, text_color="#9ed4ad").pack(anchor="w", padx=14, pady=8)
        ctk.CTkLabel(r, text="Ник и память задаются слева.\nНажми «ЗАПУСТИТЬ» внизу справа.", text_color="#6b8f77", justify="left").pack(anchor="w", padx=14, pady=14)
        self.load_skin()

    def build_clients(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1); self.pages["clients"] = p
        ctk.CTkLabel(p, text="КЛИЕНТЫ И ОПТИМИЗАЦИЯ (FABRIC)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        self.cl_combo = ctk.CTkComboBox(p, values=["Pojavly Optimize (Sodium+)", "Meteor Client", "Pulse Visuals (JAR)"], fg_color="#050a06", border_color="#1e8449")
        self.cl_combo.pack(padx=14, pady=6, fill="x")
        vers = [v for v in self.get_vers() if v.startswith(("1.21", "1.20", "1.19"))] or self.get_vers()
        self.cl_ver = ctk.CTkComboBox(p, values=vers, fg_color="#050a06", border_color="#1e8449"); self.cl_ver.set(vers[0]); self.cl_ver.pack(padx=14, pady=6, fill="x")
        ctk.CTkButton(p, text="Выбрать JAR Pulse Visuals...", fg_color="#102a18", command=self.pick_jar).pack(padx=14, pady=8, anchor="w")

    def build_mods(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["mods"] = p
        top = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); top.pack(fill="x", pady=(0, 8))
        self.mq = ctk.CTkEntry(top, placeholder_text="Название мода (sodium, iris, create...)", fg_color="#050a06", border_color="#1e8449"); self.mq.pack(side="left", fill="x", expand=True, padx=10, pady=10)
        self.mv = ctk.CTkComboBox(top, values=self.get_vers()[:15], width=100, fg_color="#050a06"); self.mv.pack(side="left", padx=6)
        ctk.CTkButton(top, text="🔍 Найти", width=90, fg_color="#1e8449", command=self.search_mods).pack(side="left", padx=10)
        self.mres = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1); self.mres.pack(fill="both", expand=True)

    def build_files(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["files"] = p
        top = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); top.pack(fill="x", pady=(0, 8))
        for txt, sub in [("📂 .minecraft", ""), ("🧩 mods", "mods"), ("🗂 versions", "versions")]:
            ctk.CTkButton(top, text=txt, height=30, fg_color="#102a18", command=lambda s=sub: os.startfile(str(Path(MC_DIR) / s if s else MC_DIR))).pack(side="left", padx=8, pady=8)
        ctk.CTkButton(top, text="🔄 Обновить", height=30, fg_color="#1e8449", command=self.ref_files).pack(side="right", padx=8)
        cols = ctk.CTkFrame(p, fg_color="transparent"); cols.pack(fill="both", expand=True)
        self.vlist = ctk.CTkScrollableFrame(cols, fg_color="#08100a", border_color="#143d23", border_width=1); self.vlist.pack(side="left", fill="both", expand=True, padx=(0, 4))
        self.mlist = ctk.CTkScrollableFrame(cols, fg_color="#08100a", border_color="#143d23", border_width=1); self.mlist.pack(side="left", fill="both", expand=True, padx=(4, 0))
        self.ref_files()

    def build_april(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["april"] = p
        sc = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1); sc.pack(fill="both", expand=True)
        for v in APRIL:
            row = ctk.CTkFrame(sc, fg_color="#0c1810"); row.pack(fill="x", padx=6, pady=4)
            ctk.CTkLabel(row, text=v, text_color="#76ff03", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(side="left", padx=10, pady=8)
            ctk.CTkButton(row, text="Запустить", width=90, height=28, fg_color="#1e8449", command=lambda x=v: self.launch(ver=x, mode="april")).pack(side="right", padx=8, pady=4)

    def get_vers(self):
        try: return [v["id"] for v in minecraft_launcher_lib.utils.get_version_list() if v["type"] == "release"][:40]
        except Exception: return ["1.21.1", "1.20.1", "1.19.2"]

    def go(self, key):
        titles = {"main": "ГЛАВНАЯ / ЗАПУСК", "clients": "КЛИЕНТЫ", "mods": "МОДЫ (MODRINTH)", "files": "ФАЙЛЫ И ВЕРСИИ", "april": "ПЕРВОАПРЕЛЬСКИЕ"}
        self.title_lbl.configure(text=titles[key])
        for k, b in self.nav.items():
            b.configure(fg_color="#143d23" if k == key else "transparent", text_color="#fff" if k == key else "#b8d8c2")
        for k, pg in self.pages.items():
            pg.pack(fill="both", expand=True) if k == key else pg.pack_forget()
        if key == "files": self.ref_files()

    def ref_files(self):
        for w in self.vlist.winfo_children(): w.destroy()
        vdir = Path(MC_DIR) / "versions"; vdir.mkdir(exist_ok=True)
        vs = sorted([x.name for x in vdir.iterdir() if x.is_dir()], reverse=True) or ["Нет версий"]
        for v in vs[:40]: ctk.CTkLabel(self.vlist, text=v, text_color="#b8f5c8").pack(anchor="w", padx=8, pady=4)
        for w in self.mlist.winfo_children(): w.destroy()
        mdir = Path(MC_DIR) / "mods"; mdir.mkdir(exist_ok=True)
        for j in sorted(mdir.glob("*.jar"))[:50]:
            r = ctk.CTkFrame(self.mlist, fg_color="#0c1810"); r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text=j.name[:28], text_color="#b8f5c8", font=ctk.CTkFont(size=10)).pack(side="left", padx=6)
            ctk.CTkButton(r, text="✕", width=26, height=22, fg_color="#5c1a1a", command=lambda p=j: (p.unlink(missing_ok=True), self.ref_files())).pack(side="right", padx=4)

    def load_skin(self):
        nick = self.nick.get().strip() or "ol1ve_kill"
        def worker():
            path = Path(MC_DIR) / "stb_cache" / f"{nick}.png"; path.parent.mkdir(exist_ok=True)
            try:
                r = requests.get(f"{SKIN_URL}{nick}.png", timeout=6)
                if r.status_code == 200 and len(r.content) > 100: path.write_bytes(r.content)
            except Exception: pass
            self.after(0, lambda: self.draw_skin(path if path.exists() else None))
        threading.Thread(target=worker, daemon=True).start()

    def draw_skin(self, path):
        self.sk_cv.delete("all")
        if not path: self.sk_cv.create_text(85, 100, text="Скин не найден", fill="#4f7359"); return
        try:
            img = Image.open(path).convert("RGBA")
            c = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
            for box, pos, sz in [((8,8,16,16),(22,4),(20,20)), ((20,20,28,32),(22,24),(20,26)), ((44,20,48,32),(14,24),(8,26)), ((36,52,40,64),(42,24),(8,26)), ((4,20,8,32),(22,50),(10,28)), ((20,52,24,64),(32,50),(10,28))]:
                part = img.crop(box).resize(sz, Image.NEAREST); c.paste(part, pos, part)
            big = c.resize((120, 180), Image.NEAREST)
            head = img.crop((8,8,16,16)).resize((50,50), Image.NEAREST); big.paste(head, (64, 2), head)
            self._sk = ImageTk.PhotoImage(big); self.sk_cv.create_image(85, 105, image=self._sk)
        except Exception: self.sk_cv.create_text(85, 100, text="Ошибка PNG", fill="#a93226")

    def search_mods(self):
        q, ver = self.mq.get().strip(), self.mv.get()
        if not q: return
        self.set_st(f"Ищу {q}...")
        def worker():
            try:
                fac = json.dumps([["project_type:mod"], ["categories:fabric"], [f"versions:{ver}"]])
                hits = requests.get("https://api.modrinth.com/v2/search", params={"query": q, "facets": fac, "limit": 10}, timeout=15).json().get("hits", [])
                self.after(0, lambda: self.show_mods(hits, ver))
            except Exception as e: self.set_st(f"Ошибка: {e}")
        threading.Thread(target=worker, daemon=True).start()

    def show_mods(self, hits, ver):
        for w in self.mres.winfo_children(): w.destroy()
        if not hits: ctk.CTkLabel(self.mres, text="Ничего не найдено", text_color="#6b8f77").pack(pady=10); return
        for h in hits:
            r = ctk.CTkFrame(self.mres, fg_color="#0c1810"); r.pack(fill="x", pady=3, padx=4)
            ctk.CTkLabel(r, text=h["title"], text_color="#76ff03", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=8, pady=(4, 0))
            ctk.CTkLabel(r, text=(h.get("description") or "")[:90], text_color="#9ed4ad", font=ctk.CTkFont(size=10)).pack(anchor="w", padx=8)
            slug = h.get("slug") or h["project_id"]
            ctk.CTkButton(r, text="Установить", width=90, height=26, fg_color="#1e8449", command=lambda s=slug, v=ver: self.inst_mod(s, v)).pack(anchor="e", padx=8, pady=4)

    def inst_mod(self, slug, ver):
        self.set_st(f"Ставлю {slug}...")
        def worker():
            try:
                minecraft_launcher_lib.install.install_minecraft_version(ver, MC_DIR)
                minecraft_launcher_lib.fabric.install_fabric(ver, MC_DIR)
                mdir = Path(MC_DIR) / "mods"; mdir.mkdir(exist_ok=True)
                dl_mod(slug, ver, mdir, self.set_st)
                try: dl_mod("fabric-api", ver, mdir)
                except Exception: pass
                self.set_bar(1.0); self.set_st(f"Мод {slug} установлен!"); self.after(0, self.ref_files)
            except Exception as e: self.set_st(f"Ошибка: {e}"); self.set_bar(0)
        threading.Thread(target=worker, daemon=True).start()

    def pick_jar(self):
        p = filedialog.askopenfilename(filetypes=[("JAR", "*.jar")])
        if p: self.pulse_jar = p; self.set_st(f"Pulse: {os.path.basename(p)}")

    def set_st(self, t): self.after(0, lambda: self.status.configure(text=t))
    def set_bar(self, v): self.after(0, lambda: self.bar.set(max(0.0, min(1.0, v))))

    def anim(self):
        self.phase += 0.14; w = (math.sin(self.phase) + 1) / 2
        self.go_btn.configure(fg_color=f"#{int(20+25*w):02x}{int(90+110*w):02x}{int(45+55*w):02x}")
        self.top_cv.delete("all")
        tw = max(self.top_cv.winfo_width(), 600)
        for i in range(45):
            y = (self.phase * 25 + i * 17) % 44
            self.top_cv.create_text(i * (tw / 45), y, text=random.choice("01STB#"), fill="#1e8449", font=("Consolas", 9))
        self.scan_y = (self.scan_y + 4) % 210
        self.sk_cv.delete("fx"); self.sk_cv.create_line(2, self.scan_y, 168, self.scan_y, fill="#2ecc71", width=2, tags="fx")
        self.after(60, self.anim)

    def launch(self, ver=None, mode=None):
        nick, ram = self.nick.get().strip() or "ol1ve_kill", int(self.ram.get() or 4)
        cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
        if not ver:
            if cur == "clients": ver, mode = self.cl_ver.get(), "client"
            elif cur == "april": ver, mode = APRIL[1], "april"
            else: ver, mode = self.rel_combo.get(), ("client" if self.opt_var.get() else "normal")
        self.go_btn.configure(state="disabled"); self.set_bar(0.1)
        threading.Thread(target=self.worker_launch, args=(ver, mode, nick, ram), daemon=True).start()

    def worker_launch(self, ver, mode, nick, ram):
        try:
            self.set_st(f"Качаю Minecraft {ver}..."); self.set_bar(0.2)
            minecraft_launcher_lib.install.install_minecraft_version(ver, MC_DIR)
            lv = ver
            if mode == "client":
                self.set_st("Ставлю Fabric..."); self.set_bar(0.4)
                lv = minecraft_launcher_lib.fabric.install_fabric(ver, MC_DIR)
                mdir = Path(MC_DIR) / "mods"; mdir.mkdir(exist_ok=True)
                cl = self.cl_combo.get()
                if "Meteor" in cl: dl_meteor(mdir)
                elif "Pojavly" in cl:
                    for m in OPT_MODS: self.set_st(f"Качаю {m}..."); dl_mod(m, ver, mdir)
                elif "Pulse" in cl:
                    if not self.pulse_jar: raise RuntimeError("Выбери JAR Pulse Visuals!")
                    shutil.copy(self.pulse_jar, mdir / os.path.basename(self.pulse_jar))
                try: dl_mod("fabric-api", ver, mdir)
                except Exception: pass
            if self.skin
if self.skin_on.get() and mode != "april":
                self.set_st("Настраиваю скины STB...")
                self.set_bar(0.75)
                install_skins()
            opt = minecraft_launcher_lib.utils.generate_test_options()
            opt.update({
                "username": nick,
                "uuid": offline_uuid(nick),
                "token": "0",
                "jvmArguments": [
                    f"-Xmx{ram}G",
                    f"-Xms{max(1, ram // 2)}G",
                    "-XX:+UseG1GC",
                    "-Dfile.encoding=UTF-8"
                ]
            })
            self.set_st("Запускаю...")
            self.set_bar(0.95)
            subprocess.Popen(minecraft_launcher_lib.command.get_minecraft_command(lv, MC_DIR, opt))
            self.set_bar(1.0)
            self.set_st("Игра запущена!")
            self.after(2000, self.destroy)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
            self.set_st(f"Ошибка: {e}")
            self.set_bar(0)
            self.after(0, lambda: self.go_btn.configure(state="normal"))

if __name__ == "__main__":
    App().mainloop()
