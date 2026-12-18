import hashlib, io, json, math, os, random, shutil, subprocess, sys, threading, uuid
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk
import customtkinter as ctk
import minecraft_launcher_lib
import requests
from PIL import Image, ImageDraw, ImageTk

ctk.set_appearance_mode("dark")
BASE = Path(sys._MEIPASS) if hasattr(sys, "_MEIPASS") else Path(__file__).parent
MC_DIR = minecraft_launcher_lib.utils.get_minecraft_directory()
LOGO = BASE / "logo.png"
ICON = BASE / "icon.ico"
PROFILE_PATH = Path(MC_DIR) / "config" / "stb_profile.json"
SITE = "https://fragmentdarknes.github.io/stb-skins/"
RAW = "https://raw.githubusercontent.com/FragmentDARKNES/stb-skins/main/"
OPT_MODS = ["sodium", "lithium", "ferrite-core", "immediatelyfast", "fabric-api"]
APRIL = ["25w14craftmine", "24w14potato", "23w13a_or_b", "22w13oneBlockAtATime", "20w14∞", "2.0"]

SHOP_ITEMS = [
    ("Аксессуары", "Корона STB", 5000, "Золото-неоновая корона на голову"),
    ("Аксессуары", "Неоновые крылья", 7000, "Зелёные кибер-крылья за спиной"),
    ("Аксессуары", "Кибер-очки", 3000, "Светящийся визор на глаза"),
    ("Аксессуары", "Кошка-неко", 4500, "Ушки кота на голове"),
    ("Аксессуары", "Ореол Святости", 6000, "Парящий нимб над головой"),
    ("Аксессуары", "Рога Демона", 5500, "Тёмно-алые рога"),
    ("Аксессуары", "Плащ #STB", 4000, "Зелёный плащ с логотипом"),
    ("Аксессуары", "Хало Матрицы", 6500, "Вращающееся кольцо из кода"),
    ("Анимации ников", "Пульс Зеленого", 3500, "Ник плавно пульсирует изумрудом"),
    ("Анимации ников", "RGB Киберпанк", 5000, "Переливание всех цветов"),
    ("Анимации ников", "Матрица Поток", 4500, "Бегущие зелёные символы"),
    ("Анимации ников", "Волна STB", 4000, "Волновая подсветка ника"),
    ("Эмоции", "Танец STB", 3000, "Эмоция танца на Right Shift"),
    ("Эмоции", "Смех 67", 2500, "Смех с эхом"),
    ("Эмоции", "Крик Ярости", 3000, "Крик и тряска камеры"),
    ("Эмоции", "Салют Зелёный", 3500, "Взрыв зелёных частиц"),
    ("Эмоции", "Дэш Вперёд", 4000, "Рывок с шлейфом"),
    ("Рамки аватарок", "Рамка Неон #STB", 3000, "Зелёная неоновая рамка"),
    ("Рамки аватарок", "Рамка Матрица", 4000, "Цифровой код по краям"),
    ("Рамки аватарок", "Рамка Призрак", 5000, "Прозрачное зелёное пламя"),
    ("Рамки аватарок", "Рамка Огонь", 4500, "Огненный контур"),
]

_VERS_CACHE = None

def get_real_releases():
    global _VERS_CACHE
    if _VERS_CACHE is None:
        try:
            _VERS_CACHE = [v["id"] for v in minecraft_launcher_lib.utils.get_version_list() if v["type"] == "release"]
        except Exception:
            _VERS_CACHE = ["1.21.4", "1.20.1", "1.19.4", "1.16.5"]
    return _VERS_CACHE

def resolve_real_version(ver):
    rels = get_real_releases()
    if ver in rels:
        return ver
    if str(ver).startswith("1.21.11"):
        for cand in ("1.21.4", "1.21.1", "1.21"):
            if cand in rels:
                return cand
    for r in rels:
        if str(ver).startswith(r):
            return r
    return rels[0] if rels else "1.21.4"

def offline_uuid(name):
    h = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))

def dl_mod(slug, ver, mods_dir, cb=None):
    r = requests.get(f"https://api.modrinth.com/v2/project/{slug}/version",
                     params={"loaders": '["fabric"]', "game_versions": f'["{ver}"]'}, timeout=15).json()
    if not r:
        raise RuntimeError(f"Нет мода {slug} для {ver}")
    f = r[0]["files"][0]
    dst = mods_dir / f["filename"]
    if not dst.exists():
        if cb: cb(f"Качаю {f['filename']}...")
        dst.write_bytes(requests.get(f["url"], timeout=40).content)
    return dst

def dl_meteor(mods_dir, cb=None):
    r = requests.get("https://api.github.com/repos/MeteorDevelopment/meteor-client/releases/latest", timeout=15).json()
    jar = next((a for a in r.get("assets", []) if a["name"].endswith(".jar")), None)
    if not jar:
        raise RuntimeError("Meteor Client JAR не найден")
    dst = mods_dir / jar["name"]
    if not dst.exists():
        if cb: cb(f"Качаю {jar['name']}...")
        dst.write_bytes(requests.get(jar["browser_download_url"], timeout=40).content)
    return dst

def install_stb_client(ver, mods_dir, cb=None):
    target = "1.19.4" if str(ver).startswith("1.19") else "1.21.11"
    fname = f"stb-client-{target}.jar"
    dst = mods_dir / fname
    if dst.exists() and dst.stat().st_size > 1000:
        return dst
    if cb:
        cb(f"Качаю STB Client ({target})...")
    for url in (SITE + fname, RAW + fname):
        try:
            r = requests.get(url, timeout=30)
            if r.status_code == 200 and len(r.content) > 1000 and r.content[:2] == b"PK":
                dst.write_bytes(r.content)
                return dst
        except Exception:
            pass
    raise RuntimeError(f"Не удалось скачать {fname}! Проверь, что мод собран в GitHub Actions.")

def install_skins(nick="ol1ve_kill"):
    mods, csl = Path(MC_DIR) / "mods", Path(MC_DIR) / "CustomSkinLoader"
    local_skins = csl / "LocalSkin" / "skins"
    mods.mkdir(exist_ok=True)
    local_skins.mkdir(parents=True, exist_ok=True)
    cached = Path(MC_DIR) / "stb_cache" / f"{nick}.png"
    if cached.exists():
        shutil.copy(cached, local_skins / f"{nick}.png")
    jar = mods / "CustomSkinLoader_Universal.jar"
    if not jar.exists():
        try:
            r = requests.get("https://api.github.com/repos/xfl03/CustomSkinLoader/releases/latest", timeout=15).json()
            assets = r.get("assets", [])
            a = next((x for x in assets if "Fabric" in x["name"] and x["name"].endswith(".jar")), None)
            if not a:
                a = next((x for x in assets if x["name"].endswith(".jar")), None)
            if a:
                jar.write_bytes(requests.get(a["browser_download_url"], timeout=40).content)
        except Exception:
            pass
    cfg = {
        "version": "14.10",
        "loadlist": [
            {"name": "LocalSkin", "type": "Legacy", "checkPNG": False, "skin": "LocalSkin/skins/{USERNAME}.png", "model": "auto", "hash": True},
            {"name": "SantaBarbaraSTB", "type": "CustomSkinAPI", "root": SITE}
        ],
        "enableCape": False,
        "enableDynamicSkull": False,
        "enableTransparentSkin": True
    }
    (csl / "CustomSkinLoader.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

class Skin3D:
    def __init__(self):
        self.yaw, self.pitch, self.t = 0.35, 0.12, 0.0
        self.drag = False
        self.last = (0, 0)
        self.cosmetic = ""
        self.texture = Image.new("RGBA", (64, 64), (60, 100, 75, 255))
        self.bg = Image.new("RGBA", (170, 215), (4, 8, 5, 255))

    def load(self, path):
        default_img = Image.new("RGBA", (64, 64), (60, 100, 75, 255))
        if path and Path(path).exists():
            try:
                img = Image.open(path).convert("RGBA")
                if img.size == (64, 32):
                    n = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
                    n.paste(img, (0, 0))
                    img = n
                elif img.size != (64, 64):
                    img = img.resize((64, 64), Image.NEAREST)
                self.texture = img
                return
            except Exception:
                pass
        self.texture = default_img

    @staticmethod
    def rot(x, y, z, yaw, pitch):
        cx, sx = math.cos(yaw), math.sin(yaw)
        x, z = x * cx - z * sx, x * sx + z * cx
        cy, sy = math.cos(pitch), math.sin(pitch)
        y, z = y * cy - z * sy, y * sy + z * cy
        return x, y, z

    @staticmethod
    def proj(x, y, z, cx=85, cy=108, scale=4.4):
        p = 210.0 / (210.0 + z)
        return cx + x * scale * p, cy - (y - 16) * scale * p, z

    def parts(self):
        return [
            (-4,4, 24,32, -4,4, (8,8,16,16),(24,8,32,16),(0,8,8,16),(16,8,24,16),(8,0,16,8),(16,0,24,8)),
            (-4.45,4.45, 23.55,32.45, -4.45,4.45, (40,8,48,16),(56,8,64,16),(32,8,40,16),(48,8,56,16),(40,0,48,8),(48,0,56,8)),
            (-4,4, 12,24, -2,2, (20,20,28,32),(32,20,40,32),(16,20,20,32),(28,20,32,32),(20,16,28,20),(28,16,36,20)),
            (-4.25,4.25, 11.75,24.25, -2.25,2.25, (20,36,28,48),(32,36,40,48),(16,36,20,48),(28,36,32,48),(20,32,28,36),(28,32,36,36)),
            (-8,-4, 12,24, -2,2, (44,20,48,32),(52,20,56,32),(40,20,44,32),(48,20,52,32),(44,16,48,20),(48,16,52,20)),
            (-8.25,-3.75, 11.75,24.25, -2.25,2.25, (44,36,48,48),(52,36,56,48),(40,36,44,48),(48,36,52,48),(44,32,48,36),(48,32,52,36)),
            (4,8, 12,24, -2,2, (36,52,40,64),(44,52,48,64),(32,52,36,64),(40,52,44,64),(36,48,40,52),(40,48,44,52)),
            (3.75,8.25, 11.75,24.25, -2.25,2.25, (52,52,56,64),(60,52,64,64),(48,52,52,64),(56,52,60,64),(52,48,56,52),(56,48,60,52)),
            (-4,0, 0,12, -2,2, (4,20,8,32),(12,20,16,32),(0,20,4,32),(8,20,12,32),(4,16,8,20),(8,16,12,20)),
            (-4.25,0.25, -0.25,12.25, -2.25,2.25, (4,36,8,48),(12,36,16,48),(0,36,4,48),(8,36,12,48),(4,32,8,36),(8,32,12,36)),
            (0,4, 0,12, -2,2, (20,52,24,64),(28,52,32,64),(16,52,20,64),(24,52,28,64),(20,48,24,52),(24,48,28,52)),
            (-0.25,4.25, -0.25,12.25, -2.25,2.25, (4,52,8,64),(12,52,16,64),(0,52,4,64),(8,52,12,64),(4,48,8,52),(8,48,12,52)),
        ]

    def _add_cosmetic(self, items, draw):
        c = self.cosmetic
        if not c:
            return
        def poly3(pts3, col):
            pts, zs = [], []
            for vx, vy, vz in pts3:
                rx, ry, rz = self.rot(vx, vy, vz, self.yaw, self.pitch)
                sx, sy, sz = self.proj(rx, ry, rz)
                pts.append((sx, sy)); zs.append(sz)
            items.append((sum(zs)/len(zs) - 0.5, "poly", pts, col))
        if c == "Корона STB":
            poly3([(-4.5,32.5,-4.5),(4.5,32.5,-4.5),(4.5,37,-4.5),(-4.5,37,-4.5)], (46, 204, 113, 255))
            poly3([(-4.5,37,-4.5),(4.5,37,-4.5),(0,40,-4.5)], (118, 255, 3, 255))
        elif c == "Неоновые крылья":
            poly3([(-4,23,-2.5),(-14,17,-5),(-10,8,-5),(-4,13,-2.5)], (46, 204, 113, 210))
            poly3([(4,23,-2.5),(14,17,-5),(10,8,-5),(4,13,-2.5)], (46, 204, 113, 210))
        elif c == "Кибер-очки":
            poly3([(-4.2,26.5,4.3),(4.2,26.5,4.3),(4.2,28.5,4.3),(-4.2,28.5,4.3)], (0, 230, 255, 240))
        elif c == "Кошка-неко":
            poly3([(-4.5,32.5,-3),(-1.5,32.5,-3),(-3,36.5,-3)], (240, 120, 160, 255))
            poly3([(1.5,32.5,-3),(4.5,32.5,-3),(3,36.5,-3)], (240, 120, 160, 255))
        elif c in ("Ореол Святости", "Хало Матрицы"):
            col = (255, 235, 90, 255) if "Святости" in c else (118, 255, 3, 255)
            for a in range(0, 360, 45):
                r = math.radians(a + self.t * 90)
                poly3([(math.cos(r)*4, 35.5, math.sin(r)*4), (math.cos(r+0.4)*4, 35.5, math.sin(r+0.4)*4),
                       (math.cos(r+0.4)*4, 36.2, math.sin(r+0.4)*4), (math.cos(r)*4, 36.2, math.sin(r)*4)], col)
        elif c == "Рога Демона":
            poly3([(-4.2,31,-2),(-5.5,35,-2),(-3.2,32.5,-2)], (180, 30, 30, 255))
            poly3([(4.2,31,-2),(5.5,35,-2),(3.2,32.5,-2)], (180, 30, 30, 255))
        elif c == "Плащ #STB":
            poly3([(-4.5,23.5,-2.6),(4.5,23.5,-2.6),(5.5,6,-2.8),(-5.5,6,-2.8)], (20, 110, 55, 240))

    def render(self, canvas, flags=None):
        flags = flags or {}
        if self.texture is None:
            self.load(None)
        if flags.get("spin", True) and not self.drag:
            self.yaw += 0.032
        self.t += 0.07

        img = self.bg.copy()
        draw = ImageDraw.Draw(img, "RGBA")
        if flags.get("glow", True):
            for r in range(150, 40, -20):
                a = max(0, 12 - (150 - r) // 12)
                draw.ellipse((85 - r//2, 105 - r//2, 85 + r//2, 105 + r//2), fill=(20, 90, 45, a))

        tex = self.texture
        items = []
        normals = [(0,0,1,1.0),(0,0,-1,0.72),(1,0,0,0.90),(-1,0,0,0.82),(0,1,0,1.16),(0,-1,0,0.60)]
        for x0,x1,y0,y1,z0,z1, *uvs in self.parts():
            faces = [
                ((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1), uvs[0]),
                ((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0), uvs[1]),
                ((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1), uvs[2]),
                ((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0), uvs[3]),
                ((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1), uvs[4]),
                ((x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0), uvs[5]),
            ]
            for idx, (p0,p1,p2,p3, uv) in enumerate(faces):
                nx, ny, nz, shade = normals[idx]
                if self.rot(nx, ny, nz, self.yaw, self.pitch)[2] <= 0.02:
                    continue
                u0,v0,u1,v1 = uv
                steps = 2
                for i in range(steps):
                    for j in range(steps):
                        fu0, fu1 = i/steps, (i+1)/steps
                        fv0, fv1 = j/steps, (j+1)/steps
                        def L(a,b,c,d, fu, fv):
                            ax = a[0]+(b[0]-a[0])*fu; ay = a[1]+(b[1]-a[1])*fu; az = a[2]+(b[2]-a[2])*fu
                            bx = d[0]+(c[0]-d[0])*fu; by = d[1]+(c[1]-d[1])*fu; bz = d[2]+(c[2]-d[2])*fu
                            return (ax+(bx-ax)*fv, ay+(by-ay)*fv, az+(bz-az)*fv)
                        q = [L(p0,p1,p2,p3, fu0,fv0), L(p0,p1,p2,p3, fu1,fv0), L(p0,p1,p2,p3, fu1,fv1), L(p0,p1,p2,p3, fu0,fv1)]
                        u = min(63, max(0, int(u0 + (u1-u0)*(i+0.5)/steps)))
                        v = min(63, max(0, int(v0 + (v1-v0)*(j+0.5)/steps)))
                        px = tex.getpixel((u, v))
                        if px[3] < 25:
                            continue
                        col = (min(255, int(px[0]*shade)), min(255, int(px[1]*shade)), min(255, int(px[2]*shade)), px[3])
                        pts, zs = [], []
                        for vx,vy,vz in q:
                            rx,ry,rz = self.rot(vx,vy,vz, self.yaw, self.pitch)
                            sx,sy,sz = self.proj(rx,ry,rz)
                            pts.append((sx, sy)); zs.append(sz)
                        items.append((sum(zs)/4.0, "poly", pts, col))

        self._add_cosmetic(items, draw)

        if flags.get("particles", True):
            for k in range(220):
                strand = k % 4
                ang = k * 0.18 + self.t * 2.1 + strand * (math.pi / 2)
                y = -2 + (k / 219.0) * 40
                rad = 13.2 + 2.2 * math.sin(k * 0.25 + self.t * 2.4 + strand)
                vx, vz = rad * math.cos(ang), rad * math.sin(ang)
                rx, ry, rz = self.rot(vx, y, vz, self.yaw, self.pitch)
                sx, sy, sz = self.proj(rx, ry, rz)
                r_px = max(1.0, 1.9 * (210.0 / (210.0 + rz)))
                col = (118, 255, 3, 255) if k % 3 == 0 else ((46, 204, 113, 235) if k % 3 == 1 else (0, 210, 100, 210))
                items.append((sz, "cross", (sx, sy, r_px), col))

        items.sort(key=lambda x: x[0], reverse=True)
        for _, typ, data, col in items:
            if typ == "poly":
                draw.polygon(data, fill=col, outline=col)
            elif typ == "cross":
                x, y, r = data
                w = max(1, int(round(r * 0.75)))
                draw.line((x - r*1.5, y, x + r*1.5, y), fill=col, width=w)
                draw.line((x, y - r*1.5, x, y + r*1.5), fill=col, width=w)
                draw.rectangle((x - r*0.4, y - r*0.4, x + r*0.4, y + r*0.4), fill=(210, 255, 140, 255))

        if flags.get("scan", True):
            sy = int((self.t * 55) % 215)
            draw.line((0, sy, 170, sy), fill=(46, 204, 113, 95), width=1)

        self._photo = ImageTk.PhotoImage(img)
        canvas.delete("all")
        canvas.create_image(85, 108, image=self._photo)
