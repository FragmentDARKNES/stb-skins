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
SITE = "https://fragmentdarknes.github.io/stb-skins/"
RAW = "https://raw.githubusercontent.com/FragmentDARKNES/stb-skins/main/"
OPT_MODS = ["sodium", "lithium", "ferrite-core", "immediatelyfast", "fabric-api"]
APRIL = ["25w14craftmine", "24w14potato", "23w13a_or_b", "22w13oneBlockAtATime", "20w14∞", "2.0"]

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
    if not dst.exists():
        if cb: cb(f"Качаю STB Client ({target})...")
        for url in (SITE + fname, RAW + fname):
            try:
                r = requests.get(url, timeout=25)
                if r.status_code == 200 and len(r.content) > 1000:
                    dst.write_bytes(r.content)
                    break
            except Exception:
                pass
    return dst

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
            {
                "name": "LocalSkin",
                "type": "Legacy",
                "checkPNG": False,
                "skin": "LocalSkin/skins/{USERNAME}.png",
                "model": "auto",
                "hash": True
            },
            {
                "name": "SantaBarbaraSTB",
                "type": "CustomSkinAPI",
                "root": SITE
            }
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
        self.texture = Image.new("RGBA", (64, 64), (60, 100, 75, 255))

    def load(self, path):
        default_img = Image.new("RGBA", (64, 64), (60, 100, 75, 255))
        if path and Path(path).exists():
            try:
                img = Image.open(path).convert("RGBA")
                if img.size == (64, 32):
                    new_img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
                    new_img.paste(img, (0, 0))
                    img = new_img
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
    def proj(x, y, z, cx=170, cy=230, scale=9.2):
        p = 210.0 / (210.0 + z)
        return cx + x * scale * p, cy - (y - 16) * scale * p, z

    def parts(self):
        # x0,x1, y0,y1, z0,z1, UVs: (front, back, right, left, top, bottom)
        return [
            # Голова + шапка (2-й слой)
            (-4,4, 24,32, -4,4, (8,8,16,16),(24,8,32,16),(0,8,8,16),(16,8,24,16),(8,0,16,8),(16,0,24,8)),
            (-4.45,4.45, 23.55,32.45, -4.45,4.45, (40,8,48,16),(56,8,64,16),(32,8,40,16),(48,8,56,16),(40,0,48,8),(48,0,56,8)),
            # Тело + куртка
            (-4,4, 12,24, -2,2, (20,20,28,32),(32,20,40,32),(16,20,20,32),(28,20,32,32),(20,16,28,20),(28,16,36,20)),
            (-4.25,4.25, 11.75,24.25, -2.25,2.25, (20,36,28,48),(32,36,40,48),(16,36,20,48),(28,36,32,48),(20,32,28,36),(28,32,36,36)),
            # Правая рука + рукав
            (-8,-4, 12,24, -2,2, (44,20,48,32),(52,20,56,32),(40,20,44,32),(48,20,52,32),(44,16,48,20),(48,16,52,20)),
            (-8.25,-3.75, 11.75,24.25, -2.25,2.25, (44,36,48,48),(52,36,56,48),(40,36,44,48),(48,36,52,48),(44,32,48,36),(48,32,52,36)),
            # Левая рука + рукав
            (4,8, 12,24, -2,2, (36,52,40,64),(44,52,48,64),(32,52,36,64),(40,52,44,64),(36,48,40,52),(40,48,44,52)),
            (3.75,8.25, 11.75,24.25, -2.25,2.25, (52,52,56,64),(60,52,64,64),(48,52,52,64),(56,52,60,64),(52,48,56,52),(56,48,60,52)),
            # Правая нога + штаны
            (-4,0, 0,12, -2,2, (4,20,8,32),(12,20,16,32),(0,20,4,32),(8,20,12,32),(4,16,8,20),(8,16,12,20)),
            (-4.25,0.25, -0.25,12.25, -2.25,2.25, (4,36,8,48),(12,36,16,48),(0,36,4,48),(8,36,12,48),(4,32,8,36),(8,32,12,36)),
            # Левая нога + штаны
            (0,4, 0,12, -2,2, (20,52,24,64),(28,52,32,64),(16,52,20,64),(24,52,28,64),(20,48,24,52),(24,48,28,52)),
            (-0.25,4.25, -0.25,12.25, -2.25,2.25, (4,52,8,64),(12,52,16,64),(0,52,4,64),(8,52,12,64),(4,48,8,52),(8,48,12,52)),
        ]

    def render(self, canvas):
        if self.texture is None:
            self.load(None)
        if not self.drag:
            self.yaw += 0.022
        self.t += 0.065

        W, H = 340, 430
        img = Image.new("RGBA", (W, H), (4, 8, 5, 255))
        draw = ImageDraw.Draw(img, "RGBA")
        tex = self.texture

        # Лёгкое зелёное свечение на фоне
        for r in range(180, 40, -20):
            a = max(0, 14 - (180 - r) // 12)
            draw.ellipse((170 - r, 230 - r, 170 + r, 230 + r), fill=(20, 90, 45, a))

        items = []
        normal_list = [
            (0, 0, 1, 1.0),    # front
            (0, 0, -1, 0.72),  # back
            (1, 0, 0, 0.90),   # right
            (-1, 0, 0, 0.82),  # left
            (0, 1, 0, 1.16),   # top
            (0, -1, 0, 0.60),  # bottom
        ]

        for x0,x1,y0,y1,z0,z1, *uvs in self.parts():
            face_defs = [
                ((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1), uvs[0]),
                ((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0), uvs[1]),
                ((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1), uvs[2]),
                ((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0), uvs[3]),
                ((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1), uvs[4]),
                ((x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0), uvs[5]),
            ]
            for idx, (p0,p1,p2,p3, uv) in enumerate(face_defs):
                nx, ny, nz, shade = normal_list[idx]
                rnx, rny, rnz = self.rot(nx, ny, nz, self.yaw, self.pitch)
                if rnz <= 0.02:
                    continue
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
                        q = [
                            lerp4(p0,p1,p2,p3, fu0,fv0),
                            lerp4(p0,p1,p2,p3, fu1,fv0),
                            lerp4(p0,p1,p2,p3, fu1,fv1),
                            lerp4(p0,p1,p2,p3, fu0,fv1),
                        ]
                        u = int(u0 + (u1-u0)*(i+0.5)/steps)
                        v = int(v0 + (v1-v0)*(j+0.5)/steps)
                        px = tex.getpixel((min(63, max(0, u)), min(63, max(0, v))))
                        if px[3] < 25:
                            continue
                        r_c = min(255, int(px[0] * shade))
                        g_c = min(255, int(px[1] * shade))
                        b_c = min(255, int(px[2] * shade))
                        col = (r_c, g_c, b_c, px[3])
                        pts, zs = [], []
                        for vx,vy,vz in q:
                            rx,ry,rz = self.rot(vx,vy,vz, self.yaw, self.pitch)
                            sx,sy,sz = self.proj(rx,ry,rz)
                            pts.append((sx, sy)); zs.append(sz)
                        items.append((sum(zs)/4.0, "poly", pts, col))

        # 140 зелёных частиц по двойной 3D-спирали
        for k in range(140):
            strand = k % 2
            ang = k * 0.22 + self.t * 1.5 + strand * math.pi
            y = -4 + (k / 139.0) * 42
            rad = 14.5 + 3.4 * math.sin(k * 0.35 + self.t * 2.0)
            vx, vz = rad * math.cos(ang), rad * math.sin(ang)
            rx,ry,rz = self.rot(vx, y, vz, self.yaw, self.pitch)
            sx,sy,sz = self.proj(rx,ry,rz)
            pscale = 210.0 / (210.0 + rz)
            r_px = max(2.0, 7.2 * pscale)
            if k % 3 == 0:
                col = (118, 255, 3, 255)
            elif k % 3 == 1:
                col = (46, 204, 113, 240)
            else:
                col = (0, 230, 118, 220)
            items.append((sz, "dot", (sx, sy, r_px), col))

        items.sort(key=lambda x: x[0], reverse=True)
        for _, typ, data, col in items:
            if typ == "poly":
                draw.polygon(data, fill=col, outline=col)
            else:
                x, y, r = data
                # Внешнее свечение + яркое ядро
                draw.ellipse((x-r*1.6, y-r*1.6, x+r*1.6, y+r*1.6), fill=(46, 204, 113, 55))
                draw.ellipse((x-r, y-r, x+r, y+r), fill=col)

        final_img = img.resize((170, 215), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(final_img)
        canvas.delete("all")
        canvas.create_image(85, 108, image=self._photo)
