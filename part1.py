import hashlib, io, json, math, os, random, shutil, subprocess, sys, threading, time, uuid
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
LOGO = BASE / "logo.png"; ICON = BASE / "icon.ico"
PROFILE_PATH = Path(MC_DIR) / "config" / "astral_profile.json"
SITE = "https://fragmentdarknes.github.io/astral-l/"
RAW = "https://raw.githubusercontent.com/FragmentDARKNES/astral-l/main/"
APRIL = ["25w14craftmine","24w14potato","23w13a_or_b","22w13oneBlockAtATime","20w14∞","2.0"]

SHOP_ITEMS = [
    ("Аксессуары","Корона Astral",5000,"Фиолетово-неоновая корона"),
    ("Аксессуары","Звёздные крылья",7000,"Сияющие крылья"),
    ("Аксессуары","Кибер-очки",3000,"Светящийся визор"),
    ("Аксессуары","Кошка-неко",4500,"Ушки кота"),
    ("Аксессуары","Ореол Святости",6000,"Парящий нимб"),
    ("Аксессуары","Рога Демона",5500,"Тёмно-фиолетовые рога"),
    ("Аксессуары","Плащ Astral",4000,"Фиолетовый плащ"),
    ("Аксессуары","Хало Матрицы",6500,"Кольцо из кода"),
    ("Анимации ников","Пульс Фиолета",3500,"Ник пульсирует фиолетом"),
    ("Анимации ников","RGB Киберпанк",5000,"Переливание цветов"),
    ("Анимации ников","Матрица Поток",4500,"Бегущие символы"),
    ("Анимации ников","Волна Astral",4000,"Волновая подсветка"),
    ("Эмоции","Танец Astral",3000,"Эмоция танца"),
    ("Эмоции","Смех 67",2500,"Смех с эхом"),
    ("Эмоции","Крик Ярости",3000,"Крик и тряска"),
    ("Эмоции","Салют Фиолет",3500,"Взрыв фиолетовых частиц"),
    ("Эмоции","Дэш Вперёд",4000,"Рывок с шлейфом"),
    ("Рамки аватарок","Рамка Неон Astral",3000,"Фиолетовая рамка"),
    ("Рамки аватарок","Рамка Матрица",4000,"Цифровой код"),
    ("Рамки аватарок","Рамка Призрак",5000,"Прозрачное пламя"),
    ("Рамки аватарок","Рамка Огонь",4500,"Огненный контур"),
]

_VERS_CACHE = None
def get_real_releases():
    global _VERS_CACHE
    if _VERS_CACHE is None:
        try: _VERS_CACHE = [v["id"] for v in minecraft_launcher_lib.utils.get_version_list() if v["type"] == "release"]
        except Exception: _VERS_CACHE = ["1.21.4","1.20.1","1.19.4","1.16.5"]
    return _VERS_CACHE

def resolve_real_version(ver):
    rels = get_real_releases()
    if ver in rels: return ver
    if str(ver).startswith("1.21.11"):
        for c in ("1.21.4","1.21.1","1.21"):
            if c in rels: return c
    for r in rels:
        if str(ver).startswith(r): return r
    return rels[0] if rels else "1.21.4"

def offline_uuid(name):
    h = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30; h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))

def dl_mod(slug, ver, mods_dir, cb=None):
    r = requests.get(f"https://api.modrinth.com/v2/project/{slug}/version",
                     params={"loaders": '["fabric"]', "game_versions": f'["{ver}"]'}, timeout=15).json()
    if not r: raise RuntimeError(f"Нет мода {slug} для {ver}")
    f = r[0]["files"][0]; dst = mods_dir / f["filename"]
    if not dst.exists():
        if cb: cb(f"Качаю {f['filename']}...")
        dst.write_bytes(requests.get(f["url"], timeout=40).content)
    return dst

def dl_meteor(mods_dir, cb=None):
    r = requests.get("https://api.github.com/repos/MeteorDevelopment/meteor-client/releases/latest", timeout=15).json()
    jar = next((a for a in r.get("assets", []) if a["name"].endswith(".jar")), None)
    if not jar: raise RuntimeError("Meteor Client JAR не найден")
    dst = mods_dir / jar["name"]
    if not dst.exists():
        if cb: cb(f"Качаю {jar['name']}...")
        dst.write_bytes(requests.get(jar["browser_download_url"], timeout=40).content)
    return dst

def install_astral_client(ver, mods_dir, cb=None):
    target = "1.19.4" if str(ver).startswith("1.19") else "1.21.11"
    fname = f"astral-client-{target}.jar"; dst = mods_dir / fname
    if cb: cb(f"Качаю свежий Astral Client ({target})...")
    ts = str(int(time.time()))
    for url in (RAW + fname + "?t=" + ts, SITE + fname + "?t=" + ts):
        try:
            r = requests.get(url, timeout=30)
            if r.status_code == 200 and len(r.content) > 1000 and r.content[:2] == b"PK":
                if dst.exists():
                    try: dst.unlink()
                    except Exception: pass
                dst.write_bytes(r.content); return dst
        except Exception: pass
    raise RuntimeError(f"Не удалось скачать {fname}!")

def install_skins(nick="ol1ve_kill"):
    mods, csl = Path(MC_DIR) / "mods", Path(MC_DIR) / "CustomSkinLoader"
    local_skins = csl / "LocalSkin" / "skins"
    mods.mkdir(exist_ok=True); local_skins.mkdir(parents=True, exist_ok=True)
    cached = Path(MC_DIR) / "astral_cache" / f"{nick}.png"
    if cached.exists(): shutil.copy(cached, local_skins / f"{nick}.png")
    jar = mods / "CustomSkinLoader_Universal.jar"
    if not jar.exists():
        try:
            r = requests.get("https://api.github.com/repos/xfl03/CustomSkinLoader/releases/latest", timeout=15).json()
            a = next((x for x in r.get("assets", []) if "Fabric" in x["name"] and x["name"].endswith(".jar")), None) or next((x for x in r.get("assets", []) if x["name"].endswith(".jar")), None)
            if a: jar.write_bytes(requests.get(a["browser_download_url"], timeout=40).content)
        except Exception: pass
    cfg = {"version":"14.10","loadlist":[
        {"name":"LocalSkin","type":"Legacy","checkPNG":False,"skin":"LocalSkin/skins/{USERNAME}.png","model":"auto","hash":True},
        {"name":"Astral","type":"CustomSkinAPI","root":SITE}],"enableCape":False,"enableDynamicSkull":False,"enableTransparentSkin":True}
    (csl / "CustomSkinLoader.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

class Skin3D:
    def __init__(self):
        self.yaw, self.pitch, self.t = 0.35, 0.12, 0.0
        self.drag = False; self.last = (0, 0); self.cosmetic = ""
        self.texture = Image.new("RGBA", (64, 64), (70, 45, 110, 255))
    def load(self, path):
        d = Image.new("RGBA", (64, 64), (70, 45, 110, 255))
        if path and Path(path).exists():
            try:
                img = Image.open(path).convert("RGBA")
                if img.size == (64, 32):
                    n = Image.new("RGBA", (64, 64), (0,0,0,0)); n.paste(img, (0,0)); img = n
                elif img.size != (64, 64): img = img.resize((64, 64), Image.NEAREST)
                self.texture = img; return
            except Exception: pass
        self.texture = d
    @staticmethod
    def rot(x, y, z, yaw, pitch):
        cx, sx = math.cos(yaw), math.sin(yaw); x, z = x*cx - z*sx, x*sx + z*cx
        cy, sy = math.cos(pitch), math.sin(pitch); y, z = y*cy - z*sy, y*sy + z*cy
        return x, y, z
    @staticmethod
    def proj(x, y, z, cx=85, cy=108, scale=4.4):
        p = 210.0 / (210.0 + z); return cx + x*scale*p, cy - (y - 16)*scale*p, z
    def parts(self):
        return [(-4,4,24,32,-4,4,(8,8,16,16),(24,8,32,16),(0,8,8,16),(16,8,24,16),(8,0,16,8),(16,0,24,8)),
                (-4.45,4.45,23.55,32.45,-4.45,4.45,(40,8,48,16),(56,8,64,16),(32,8,40,16),(48,8,56,16),(40,0,48,8),(48,0,56,8)),
                (-4,4,12,24,-2,2,(20,20,28,32),(32,20,40,32),(16,20,20,32),(28,20,32,32),(20,16,28,20),(28,16,36,20)),
                (-8,-4,12,24,-2,2,(44,20,48,32),(52,20,56,32),(40,20,44,32),(48,20,52,32),(44,16,48,20),(48,16,52,20)),
                (4,8,12,24,-2,2,(36,52,40,64),(44,52,48,64),(32,52,36,64),(40,52,44,64),(36,48,40,52),(40,48,44,52)),
                (-4,0,0,12,-2,2,(4,20,8,32),(12,20,16,32),(0,20,4,32),(8,20,12,32),(4,16,8,20),(8,16,12,20)),
                (0,4,0,12,-2,2,(20,52,24,64),(28,52,32,64),(16,52,20,64),(24,52,28,64),(20,48,24,52),(24,48,28,52))]
    def render(self, canvas, flags=None):
        flags = flags or {}
        if self.texture is None: self.load(None)
        if flags.get("spin", True) and not self.drag: self.yaw += 0.032
        self.t += 0.07
        img = Image.new("RGBA", (170, 215), (14, 8, 24, 255)); draw = ImageDraw.Draw(img, "RGBA")
        for y in range(215):
            t = y/215.0; draw.line((0, y, 170, y), fill=(int(14+30*t), int(8+14*t), int(24+50*t), 255))
        draw.rounded_rectangle((2, 2, 167, 212), radius=10, outline=(179, 136, 255, 150), width=1)
        if flags.get("glow", True):
            for r in range(150, 40, -20):
                a = max(0, 16 - (150-r)//12); draw.ellipse((85-r//2, 105-r//2, 85+r//2, 105+r//2), fill=(120, 70, 200, a))
        tex = self.texture; items = []
        normals = [(0,0,1,1.0),(0,0,-1,0.72),(1,0,0,0.90),(-1,0,0,0.82),(0,1,0,1.16),(0,-1,0,0.60)]
        for x0,x1,y0,y1,z0,z1,*uvs in self.parts():
            faces = [((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),uvs[0]),
                     ((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),uvs[1]),
                     ((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),uvs[2]),
                     ((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),uvs[3]),
                     ((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1),uvs[4]),
                     ((x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0),uvs[5])]
            for idx,(p0,p1,p2,p3,uv) in enumerate(faces):
                nx,ny,nz,shade = normals[idx]
                if self.rot(nx,ny,nz,self.yaw,self.pitch)[2] <= 0.02: continue
                u0,v0,u1,v1 = uv
                for i in range(2):
                    for j in range(2):
                        fu0,fu1 = i/2,(i+1)/2; fv0,fv1 = j/2,(j+1)/2
                        def L(a,b,c,d,fu,fv):
                            ax=a[0]+(b[0]-a[0])*fu; ay=a[1]+(b[1]-a[1])*fu; az=a[2]+(b[2]-a[2])*fu
                            bx=d[0]+(c[0]-d[0])*fu; by=d[1]+(c[1]-d[1])*fu; bz=d[2]+(c[2]-d[2])*fu
                            return (ax+(bx-ax)*fv, ay+(by-ay)*fv, az+(bz-az)*fv)
                        q = [L(p0,p1,p2,p3,fu0,fv0),L(p0,p1,p2,p3,fu1,fv0),L(p0,p1,p2,p3,fu1,fv1),L(p0,p1,p2,p3,fu0,fv1)]
                        u = min(63,max(0,int(u0+(u1-u0)*(i+0.5)/2))); v = min(63,max(0,int(v0+(v1-v0)*(j+0.5)/2)))
                        px = tex.getpixel((u,v))
                        if px[3] < 25: continue
                        col = (min(255,int(px[0]*shade)),min(255,int(px[1]*shade)),min(255,int(px[2]*shade)),px[3])
                        pts, zs = [], []
                        for vx,vy,vz in q:
                            rx,ry,rz = self.rot(vx,vy,vz,self.yaw,self.pitch); sx,sy,sz = self.proj(rx,ry,rz)
                            pts.append((sx,sy)); zs.append(sz)
                        items.append((sum(zs)/4.0,"poly",pts,col))
        items.sort(key=lambda x: x[0], reverse=True)
        for _,typ,data,col in items:
            if typ == "poly": draw.polygon(data, fill=col, outline=col)
        self._photo = ImageTk.PhotoImage(img)
        canvas.delete("all"); canvas.create_image(85, 108, image=self._photo)
