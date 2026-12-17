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
SITE = "https://fragmentdarknes.github.io/stb-skins/"
RAW = "https://raw.githubusercontent.com/FragmentDARKNES/stb-skins/main/"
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

def install_stb_client(ver, mods_dir, cb=None):
    target = "1.19.4" if ver.startswith("1.19") else "1.21.11"
    fname = f"stb-client-{target}.jar"
    dst = mods_dir / fname
    if not dst.exists():
        if cb: cb(f"Качаю STB Client ({target})...")
        for url in (SITE + fname, RAW + fname):
            try:
                r = requests.get(url, timeout=25)
                if r.status_code == 200 and len(r.content) > 1000:
                    dst.write_bytes(r.content)
                    break
            except Exception: pass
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
    cfg = {"version": "14.10", "loadlist": [{"name": "STB", "type": "CustomSkinAPI", "root": SITE}], "enableCape": False}
    (csl / "CustomSkinLoader.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

# ---------- 3D Скин и спираль частиц ----------
class Skin3D:
    def __init__(self):
        self.yaw, self.pitch, self.t = 0.0, 0.0, 0.0
        self.drag = False
        self.last = (0, 0)
        self.texture = None

    def load(self, path):
        if path and Path(path).exists():
            try:
                self.texture = Image.open(path).convert("RGBA")
                return
            except Exception: pass
        img = Image.new("RGBA", (64, 64), (70, 110, 85, 255))
        self.texture = img

    @staticmethod
    def rot(x, y, z, yaw, pitch):
        cx, sx = math.cos(yaw), math.sin(yaw)
        x, z = x * cx - z * sx, x * sx + z * cx
        cy, sy = math.cos(pitch), math.sin(pitch)
        y, z = y * cy - z * sy, y * sy + z * cy
        return x, y, z

    def proj(self, x, y, z, cx=85, cy=105):
        p = 75.0 / (75.0 + z)
        return cx + x * 4.2 * p, cy - (y - 16) * 4.2 * p, z

    def boxes(self):
        # name, x0,x1, y0,y1, z0,z1, uv(front,back,left,right,top,bottom)
        return [
            ("head", -4,4, 24,32, -4,4, (8,8,16,16),(24,8,32,16),(16,8,24,16),(0,8,8,16),(8,0,16,8),(16,0,24,8)),
            ("body", -4,4, 12,24, -2,2, (20,20,28,32),(32,20,40,32),(28,20,32,32),(16,20,20,32),(20,16,28,20),(28,16,36,20)),
            ("rarm", -8,-4, 12,24, -2,2, (44,20,48,32),(52,20,56,32),(48,20,52,32),(40,20,44,32),(44,16,48,20),(48,16,52,20)),
            ("larm", 4,8, 12,24, -2,2, (36,52,40,64),(44,52,48,64),(40,52,44,64),(32,52,36,64),(36,48,40,52),(40,48,44,52)),
            ("rleg", -4,0, 0,12, -2,2, (4,20,8,32),(12,20,16,32),(8,20,12,32),(0,20,4,32),(4,16,8,20),(8,16,12,20)),
            ("lleg", 0,4, 0,12, -2,2, (20,52,24,64),(28,52,32,64),(24,52,28,64),(16,52,20,64),(20,48,24,52),(24,48,28,52)),
        ]

    def render(self, canvas):
        canvas.delete("all")
        if not self.drag:
            self.yaw += 0.025
        self.t += 0.08
        items = []
        tex = self.texture
        # 1. Грани скина (сетка 4x4 блока)
        for _, x0,x1,y0,y1,z0,z1, *uvs in self.boxes():
            faces = [
                ((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1), uvs[0], 0,0, 1.05), # front +Z
                ((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0), uvs[1], 0,0, 0.75), # back -Z
                ((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0), uvs[2], 0,0, 0.88), # -X
                ((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1), uvs[3], 0,0, 0.95), # +X
                ((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1), uvs[4], 0,0, 1.15), # +Y
                ((x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0), uvs[5], 0,0, 0.55), # -Y
            ]
            for p0,p1,p2,p3, uv, _, _, shade in faces:
                u0,v0,u1,v1 = uv
                steps = 4
                for i in range(steps):
                    for j in range(steps):
                        fu0, fu1 = i/steps, (i+1)/steps
                        fv0, fv1 = j/steps, (j+1)/steps
                        def lerp4(a,b,c,d, fu, fv):
                            ax = a[0]+(b[0]-a[0])*fu; ay = a[1]+(b[1]-a[1])*fu; az = a[2]+(b[2]-a[2])*fu
                            bx = d[0]+(c[0]-d[0])*fu; by = d[1]+(c[1]-d[1])*fu; bz = d[2]+(c[2]-d[2])*fu
                            return (ax+(bx-ax)*fv, ay+(by-ay)*fv, az+(bz-az)*fv)
                        q = [lerp4(p0,p1,p2,p3, fu0,fv0), lerp4(p0,p1,p2,p3, fu1,fv0),
                             lerp4(p0,p1,p2,p3, fu1,fv1), lerp4(p0,p1,p2,p3, fu0,fv1)]
                        # цвет из текстуры
                        u = int(u0 + (u1-u0)*(i+0.5)/steps); v = int(v0 + (v1-v0)*(j+0.5)/steps)
                        px = tex.getpixel((min(63,max(0,u)), min(63,max(0,v))))
                        if px[3] < 30: continue
                        r, g, b = int(px[0]*shade), int(px[1]*shade), int(px[2]*shade)
                        col = f"#{r:02x}{g:02x}{b:02x}"
                        pts, zs = [], []
                        for vx,vy,vz in q:
                            rx,ry,rz = self.rot(vx,vy,vz, self.yaw, self.pitch)
                            sx,sy,sz = self.proj(rx,ry,rz)
                            pts.extend([sx,sy]); zs.append(sz)
                        items.append((sum(zs)/4, "poly", pts, col))
        # 2. Зелёная 3D-спираль частиц вокруг скина
        for k in range(36):
            ang = k * 0.35 + self.t
            y = -4 + (k / 35.0) * 38
            rad = 13.5 + 2.0 * math.sin(k * 0.6 + self.t)
            vx, vz = rad * math.cos(ang), rad * math.sin(ang)
            rx,ry,rz = self.rot(vx, y, vz, self.yaw, self.pitch)
            sx,sy,sz = self.proj(rx,ry,rz)
            r_px = max(1.5, 3.2 * (75.0 / (75.0 + rz)))
            col = "#76ff03" if k % 3 == 0 else ("#2ecc71" if k % 3 == 1 else "#1e8449")
            items.append((sz, "dot", (sx, sy, r_px), col))
        items.sort(key=lambda x: x[0], reverse=True)
        for _, typ, data, col in items:
            if typ == "poly":
                canvas.create_polygon(*data, fill=col, outline=col, width=1)
            else:
                x, y, r = data
                canvas.create_oval(x-r, y-r, x+r, y+r, fill=col, outline="")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SANTA BARBARA #STB")
        self.geometry("940x620")
        self.configure(fg_color="#050806")
        self.resizable(False, False)
        self.phase = 0
        self.pulse_jar = None
        self.cheat_unlocked = False
        self.skin3d = Skin3D()
        if LOGO.exists():
            try:
                self._ic = ImageTk.PhotoImage(Image.open(LOGO).resize((64, 64)))
                self.iconphoto(True, self._ic)
            except Exception: pass

        # Сайдбар
        self.side = ctk.CTkFrame(self, width=230, fg_color="#080e0a", corner_radius=0)
        self.side.pack(side="left", fill="y"); self.side.pack_propagate(False)
        hdr = ctk.CTkFrame(self.side, fg_color="transparent"); hdr.pack(pady=12, padx=12, fill="x")
        if LOGO.exists():
            im = Image.open(LOGO).resize((58, 58))
            self.limg = ctk.CTkImage(light_image=im, dark_image=im, size=(58, 58))
            ctk.CTkLabel(hdr, image=self.limg, text="").pack(side="left", padx=(0, 8))
        ctk.CTkLabel(hdr, text="SANTA\nBARBARA #STB", font=ctk.CTkFont(family="Consolas", size=13, weight="bold"), text_color="#2ecc71", justify="left").pack(side="left")

        box = ctk.CTkFrame(self.side, fg_color="#0c140e", border_color="#184d2c", border_width=1)
        box.pack(padx=10, pady=4, fill="x")
        ctk.CTkLabel(box, text="НИК:", text_color="#6b8f77").pack(anchor="w", padx=8, pady=(4, 0))
        self.nick = ctk.CTkEntry(box, fg_color="#050a06", border_color="#1e8449"); self.nick.insert(0, "ol1ve_kill"); self.nick.pack(padx=8, pady=3, fill="x")
        self.ram_lbl = ctk.CTkLabel(box, text="ОЗУ: 4 ГБ", text_color="#76ff03", font=ctk.CTkFont(weight="bold"))
        self.ram_lbl.pack(anchor="w", padx=8)
        self.ram_slider = ctk.CTkSlider(box, from_=1, to=12, number_of_steps=11, progress_color="#2ecc71", button_color="#76ff03", command=lambda v: self.ram_lbl.configure(text=f"ОЗУ: {int(v)} ГБ"))
        self.ram_slider.set(4); self.ram_slider.pack(padx=8, pady=(2, 8), fill="x")

        self.skin_on = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.side, text="Скины STB", variable=self.skin_on, text_color="#9ed4ad").pack(padx=14, pady=4, anchor="w")

        self.nav = {}
        for k, t in [("main", "▶ ГЛАВНАЯ"), ("clients", "⚡ КЛИЕНТЫ"), ("mods", "📦 МОДЫ"), ("files", "📁 ФАЙЛЫ"), ("promo", "🔑 ПРОМО"), ("april", "☠ 1 АПРЕЛЯ")]:
            b = ctk.CTkButton(self.side, text=t, anchor="w", height=34, fg_color="transparent", hover_color="#102417", text_color="#b8d8c2", command=lambda x=k: self.go(x))
            b.pack(padx=10, pady=2, fill="x"); self.nav[k] = b

        # Правая часть
        self.right = ctk.CTkFrame(self, fg_color="transparent"); self.right.pack(side="left", fill="both", expand=True)
        self.top_cv = tk.Canvas(self.right, height=38, bg="#040a06", highlightthickness=0); self.top_cv.pack(fill="x")
        self.title_lbl = ctk.CTkLabel(self.right, text="ГЛАВНАЯ", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color="#2ecc71")
        self.title_lbl.pack(anchor="w", padx=16, pady=4)

        self.body = ctk.CTkFrame(self.right, fg_color="transparent"); self.body.pack(fill="both", expand=True, padx=14)
        self.pages = {}
        self.build_main(); self.build_clients(); self.build_mods(); self.build_files(); self.build_promo(); self.build_april()

        foot = ctk.CTkFrame(self.right, height=74, fg_color="#07100a"); foot.pack(fill="x", side="bottom"); foot.pack_propagate(False)
        lf = ctk.CTkFrame(foot, fg_color="transparent"); lf.pack(side="left", fill="both", expand=True, padx=14, pady=8)
        self.status = ctk.CTkLabel(lf, text="Готов", font=ctk.CTkFont(family="Consolas", size=11), text_color="#9ed4ad"); self.status.pack(anchor="w")
        self.bar = ctk.CTkProgressBar(lf, progress_color="#2ecc71", fg_color="#122418"); self.bar.pack(fill="x", pady=(8, 0)); self.bar.set(0)
        self.go_btn = ctk.CTkButton(foot, text="🚀 ЗАПУСТИТЬ", width=190, height=46, fg_color="#145a32", border_color="#2ecc71", border_width=2, font=ctk.CTkFont(size=14, weight="bold"), command=self.launch)
        self.go_btn.pack(side="right", padx=14, pady=14)

        self.go("main")
        self.sk_cv.bind("<Button-1>", lambda e: setattr(self.skin3d, "drag", True))
        self.sk_cv.bind("<B1-Motion>", self.drag_skin)
        self.sk_cv.bind("<ButtonRelease-1>", lambda e: setattr(self.skin3d, "drag", False))
        self.load_skin(); self.anim()

    def drag_skin(self, e):
        dx = e.x - self.skin3d.last[0]; dy = e.y - self.skin3d.last[1]
        self.skin3d.yaw += dx * 0.03; self.skin3d.pitch = max(-0.8, min(0.8, self.skin3d.pitch + dy * 0.02))
        self.skin3d.last = (e.x, e.y)

    def build_main(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["main"] = p
        l = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); l.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(l, text="3D СКИН (КРУТИ МЫШКОЙ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(pady=(8, 2))
        self.sk_cv = tk.Canvas(l, width=170, height=215, bg="#040805", highlightthickness=1, highlightbackground="#1e8449"); self.sk_cv.pack(pady=2)
        self.sk_cv.bind("<Button-1>", lambda e: (setattr(self.skin3d, "last", (e.x, e.y)), setattr(self.skin3d, "drag", True)))
        ctk.CTkButton(l, text="🔄 Обновить скин", height=26, fg_color="#102a18", command=self.load_skin).pack(pady=4)

        r = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); r.pack(side="left", fill="both", expand=True, padx=(6, 0))
        ctk.CTkLabel(r, text="БЫСТРЫЙ ЗАПУСК (ПИРАТКА)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        ctk.CTkLabel(r, text="Версия Minecraft:").pack(anchor="w", padx=14)
        vers = self.get_vers()
        self.rel_combo = ctk.CTkComboBox(r, values=vers, fg_color="#050a06", border_color="#1e8449"); self.rel_combo.set("1.21.11" if "1.21.11" in vers else vers[0]); self.rel_combo.pack(padx=14, pady=6, fill="x")
        self.opt_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(r, text="Оптимизация (Fabric + Sodium/Lithium)", variable=self.opt_var, text_color="#9ed4ad").pack(anchor="w", padx=14, pady=8)
        ctk.CTkLabel(r, text="Нажми «ЗАПУСТИТЬ» внизу справа.\nЕсли активирован промокод «чит», мод STB Client\nподставится автоматически.", text_color="#6b8f77", justify="left").pack(anchor="w", padx=14, pady=14)

    def build_clients(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1); self.pages["clients"] = p
        ctk.CTkLabel(p, text="КЛИЕНТЫ И STB CLIENT (RIGHT SHIFT В ИГРЕ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        self.cl_combo = ctk.CTkComboBox(p, values=["STB Client (меню Right Shift)", "Pojavly Optimize (Sodium+)", "Pulse Visuals (JAR)"], fg_color="#050a06", border_color="#1e8449")
        self.cl_combo.pack(padx=14, pady=6, fill="x")
        vers = [v for v in self.get_vers() if v.startswith(("1.21.11", "1.21", "1.19.4"))] or self.get_vers()
        self.cl_ver = ctk.CTkComboBox(p, values=vers, fg_color="#050a06", border_color="#1e8449"); self.cl_ver.set("1.19.4" if "1.19.4" in vers else vers[0]); self.cl_ver.pack(padx=14, pady=6, fill="x")
        ctk.CTkButton(p, text="Выбрать JAR Pulse Visuals...", fg_color="#102a18", command=self.pick_jar).pack(padx=14, pady=8, anchor="w")

    def build_mods(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["mods"] = p
        top = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1); top.pack(fill="x", pady=(0, 8))
        self.mq = ctk.CTkEntry(top, placeholder_text="Мод (sodium, iris, create...)", fg_color="#050a06", border_color="#1e8449"); self.mq.pack(side="left", fill="x", expand=True, padx=10, pady=10)
        self.mv = ctk.CTkComboBox(top, values=self.get_vers()[:15], width=105, fg_color="#050a06"); self.mv.pack(side="left", padx=6)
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

    def build_promo(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1); self.pages["promo"] = p
        ctk.CTkLabel(p, text="ПРОМО-КОД STB (ОТКРЫВАЕТ БОЕВЫЕ МОДУЛИ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        row = ctk.CTkFrame(p, fg_color="transparent"); row.pack(fill="x", padx=14, pady=6)
        self.promo_entry = ctk.CTkEntry(row, placeholder_text="Введи код...", fg_color="#050a06", border_color="#1e8449"); self.promo_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(row, text="Активировать", fg_color="#1e8449", command=self.check_promo).pack(side="left")
        self.promo_lbl = ctk.CTkLabel(p, text="Статус: ЗАБЛОКИРОВАНО", text_color="#a93226", font=ctk.CTkFont(family="Consolas", size=13, weight="bold"))
        self.promo_lbl.pack(anchor="w", padx=14, pady=10)
        self.cheat_box = ctk.CTkFrame(p, fg_color="#08120a", border_color="#2ecc71", border_width=1)
        ctk.CTkLabel(self.cheat_box, text="🔥 МОДУЛИ STB COMBAT / VISUALS:\n• Aimbot — плавное наведение на цель\n• KillAura — авто-удары в радиусе 3.5 блока\n• AutoTotem — авто-замена тотема в левой руке\n• ESP / Tracers / Fullbright / HUD\n\nМеню в игре: ПРАВЫЙ SHIFT (стиль STB)", text_color="#76ff03", justify="left", font=ctk.CTkFont(family="Consolas", size=11)).pack(padx=12, pady=10)

    def build_april(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent"); self.pages["april"] = p
        sc = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1); sc.pack(fill="both", expand=True)
        for v in APRIL:
            row = ctk.CTkFrame(sc, fg_color="#0c1810"); row.pack(fill="x", padx=6, pady=4)
            ctk.CTkLabel(row, text=v, text_color="#76ff03", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(side="left", padx=10, pady=8)
            ctk.CTkButton(row, text="Запустить", width=90, height=28, fg_color="#1e8449", command=lambda x=v: self.launch(ver=x, mode="april")).pack(side="right", padx=8, 

                def check_promo(self):
        code = self.promo_entry.get().strip().lower()
        if code == "чит":
            self.cheat_unlocked = True
            self.promo_lbl.configure(text="Статус: ✅ ПРОМО «ЧИТ» АКТИВИРОВАН", text_color="#76ff03")
            self.cheat_box.pack(fill="x", padx=14, pady=8)
            self.save_stb_config()
            self.set_st("Промокод «чит» принят! Aimbot/KillAura/AutoTotem разблокированы.")
        else:
            self.promo_lbl.configure(text="Статус: ❌ Неверный код", text_color="#a93226")

    def save_stb_config(self):
        cfg_dir = Path(MC_DIR) / "config"; cfg_dir.mkdir(exist_ok=True)
        cfg = {"unlocked": self.cheat_unlocked, "aimbot": self.cheat_unlocked, "killaura": self.cheat_unlocked,
               "autototem": self.cheat_unlocked, "esp": True, "tracers": True, "fullbright": True}
        (cfg_dir / "stb_client.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    def get_vers(self):
        try:
            vs = [v["id"] for v in minecraft_launcher_lib.utils.get_version_list() if v["type"] == "release"]
            for pref in ("1.21.11", "1.19.4"):
                if pref in vs: vs.remove(pref); vs.insert(0, pref)
            return vs[:40]
        except Exception: return ["1.21.11", "1.19.4", "1.20.1"]

    def go(self, key):
        titles = {"main": "ГЛАВНАЯ / 3D СКИН", "clients": "КЛИЕНТЫ", "mods": "МОДЫ (MODRINTH)", "files": "ФАЙЛЫ", "promo": "ПРОМО-КОД", "april": "1 АПРЕЛЯ"}
        self.title_lbl.configure(text=titles[key])
        for k, b in self.nav.items():
            b.configure(fg_color="#143d23" if k == key else "transparent", text_color="#fff" if k == key else "#b8d8c2")
        for k, pg in self.pages.items():
            pg.pack(fill="both", expand=True) if k == key else pg.pack_forget()
        if key == "files": self.ref_files()

    def ref_files(self):
        for w in self.vlist.winfo_children(): w.destroy()
        vdir = Path(MC_DIR) / "versions"; vdir.mkdir(exist_ok=True)
        for v in (sorted([x.name for x in vdir.iterdir() if x.is_dir()], reverse=True) or ["Нет версий"])[:40]:
            ctk.CTkLabel(self.vlist, text=v, text_color="#b8f5c8").pack(anchor="w", padx=8, pady=4)
        for w in self.mlist.winfo_children(): w.destroy()
        mdir = Path(MC_DIR) / "mods"; mdir.mkdir(exist_ok=True)
        for j in sorted(mdir.glob("*.jar"))[:50]:
            r = ctk.CTkFrame(self.mlist, fg_color="#0c1810"); r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text=j.name[:26], text_color="#b8f5c8", font=ctk.CTkFont(size=10)).pack(side="left", padx=6)
            ctk.CTkButton(r, text="✕", width=26, height=22, fg_color="#5c1a1a", command=lambda p=j: (p.unlink(missing_ok=True), self.ref_files())).pack(side="right", padx=4)

    def load_skin(self):
        nick = self.nick.get().strip() or "ol1ve_kill"
        def worker():
            path = Path(MC_DIR) / "stb_cache" / f"{nick}.png"; path.parent.mkdir(exist_ok=True)
            try:
                r = requests.get(f"{SITE}{nick}.png", timeout=6)
                if r.status_code == 200 and len(r.content) > 100: path.write_bytes(r.content)
            except Exception: pass
            self.skin3d.load(path if path.exists() else None)
        threading.Thread(target=worker, daemon=True).start()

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
        for h in hits:
            r = ctk.CTkFrame(self.mres, fg_color="#0c1810"); r.pack(fill="x", pady=3, padx=4)
            ctk.CTkLabel(r, text=h["title"], text_color="#76ff03", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=8, pady=(4, 0))
            ctk.CTkLabel(r, text=(h.get("description") or "")[:85], text_color="#9ed4ad", font=ctk.CTkFont(size=10)).pack(anchor="w", padx=8)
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
        self.phase += 0.1; w = (math.sin(self.phase) + 1) / 2
        self.go_btn.configure(fg_color=f"#{int(20+25*w):02x}{int(90+110*w):02x}{int(45+55*w):02x}")
        self.top_cv.delete("all")
        tw = max(self.top_cv.winfo_width(), 600)
        for i in range(42):
            y = (self.phase * 22 + i * 15) % 38
            self.top_cv.create_text(i * (tw / 42), y, text=random.choice("01STB#"), fill="#1e8449", font=("Consolas", 9))
        self.skin3d.render(self.sk_cv)
        self.after(55, self.anim)

    def launch(self, ver=None, mode=None):
        nick, ram = self.nick.get().strip() or "ol1ve_kill", int(self.ram_slider.get() or 4)
        cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
        if not ver:
            if cur == "clients": ver, mode = self.cl_ver.get(), "client"
            elif cur == "april": ver, mode = APRIL[1], "april"
            else: ver, mode = self.rel_combo.get(), "client"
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
                if self.cheat_unlocked or "STB" in self.cl_combo.get():
                    install_stb_client(ver, mdir, self.set_st)
                for m in OPT_MODS: dl_mod(m, ver, mdir, self.set_st)
                try: dl_mod("fabric-api", ver, mdir)
                except Exception: pass
            if self.skin_on.get() and mode != "april":
                self.set_st("Настраиваю скины STB..."); self.set_bar(0.75); install_skins()
            if self.cheat_unlocked: self.save_stb_config()
            opt = minecraft_launcher_lib.utils.generate_test_options()
            opt.update({"username": nick, "uuid": offline_uuid(nick), "token": "0",
                        "jvmArguments": [f"-Xmx{ram}G", f"-Xms{max(1, ram//2)}G", "-XX:+UseG1GC", "-Dfile.encoding=UTF-8"]})
            self.set_st("Запускаю..."); self.set_bar(0.95)
            subprocess.Popen(minecraft_launcher_lib.command.get_minecraft_command(lv, MC_DIR, opt))
            self.set_bar(1.0); self.set_st("Игра запущена! Меню: Right Shift"); self.after(2000, self.destroy)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
            self.set_st(f"Ошибка: {e}"); self.set_bar(0); self.after(0, lambda: self.go_btn.configure(state="normal"))

if __name__ == "__main__":
    App().mainloop()
