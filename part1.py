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
    if not r:
        raise RuntimeError(f"Нет мода {slug} для {ver}")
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
            except Exception:
                pass
    return dst

def install_skins():
    mods, csl = Path(MC_DIR) / "mods", Path(MC_DIR) / "CustomSkinLoader"
    mods.mkdir(exist_ok=True)
    csl.mkdir(exist_ok=True)
    jar = mods / "CustomSkinLoader_Universal.jar"
    if not jar.exists():
        try:
            r = requests.get("https://api.github.com/repos/xfl03/CustomSkinLoader/releases/latest", timeout=15).json()
            a = next((x for x in r.get("assets", []) if x["name"].endswith(".jar")), None)
            if a:
                jar.write_bytes(requests.get(a["browser_download_url"], timeout=40).content)
        except Exception:
            pass
    cfg = {"version": "14.10", "loadlist": [{"name": "STB", "type": "CustomSkinAPI", "root": SITE}], "enableCape": False}
    (csl / "CustomSkinLoader.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

class Skin3D:
    def __init__(self):
        self.yaw, self.pitch, self.t = 0.0, 0.0, 0.0
        self.drag = False
        self.last = (0, 0)
        self.texture = Image.new("RGBA", (64, 64), (70, 110, 85, 255))

    def load(self, path):
        default_img = Image.new("RGBA", (64, 64), (70, 110, 85, 255))
        if path and Path(path).exists():
            try:
                img = Image.open(path).convert("RGBA")
                if img.size != (64, 64):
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

    def proj(self, x, y, z, cx=85, cy=105):
        p = 75.0 / (75.0 + z)
        return cx + x * 4.2 * p, cy - (y - 16) * 4.2 * p, z

    def boxes(self):
        return [
            ("head", -4,4, 24,32, -4,4, (8,8,16,16),(24,8,32,16),(16,8,24,16),(0,8,8,16),(8,0,16,8),(16,0,24,8)),
            ("body", -4,4, 12,24, -2,2, (20,20,28,32),(32,20,40,32),(28,20,32,32),(16,20,20,32),(20,16,28,20),(28,16,36,20)),
            ("rarm", -8,-4, 12,24, -2,2, (44,20,48,32),(52,20,56,32),(48,20,52,32),(40,20,44,32),(44,16,48,20),(48,16,52,20)),
            ("larm", 4,8, 12,24, -2,2, (36,52,40,64),(44,52,48,64),(40,52,44,64),(32,52,36,64),(36,48,40,52),(40,48,44,52)),
            ("rleg", -4,0, 0,12, -2,2, (4,20,8,32),(12,20,16,32),(8,20,12,32),(0,20,4,32),(4,16,8,20),(8,16,12,20)),
            ("lleg", 0,4, 0,12, -2,2, (20,52,24,64),(28,52,32,64),(24,52,28,64),(16,52,20,64),(20,48,24,52),(24,48,28,52)),
        ]

    def render(self, canvas):
        if self.texture is None:
            self.load(None)
        canvas.delete("all")
        if not self.drag:
            self.yaw += 0.025
        self.t += 0.08
        items, tex = [], self.texture
        for _, x0,x1,y0,y1,z0,z1, *uvs in self.boxes():
            faces = [
                ((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1), uvs[0], 1.05),
                ((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0), uvs[1], 0.75),
                ((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0), uvs[2], 0.88),
                ((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1), uvs[3], 0.95),
                ((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1), uvs[4], 1.15),
                ((x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0), uvs[5], 0.55),
            ]
            for p0,p1,p2,p3, uv, shade in faces:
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
                        u = int(u0 + (u1-u0)*(i+0.5)/steps)
                        v = int(v0 + (v1-v0)*(j+0.5)/steps)
                        px = tex.getpixel((min(63, max(0, u)), min(63, max(0, v))))
                        if px[3] < 30:
                            continue
                        col = f"#{int(px[0]*shade):02x}{int(px[1]*shade):02x}{int(px[2]*shade):02x}"
                        pts, zs = [], []
                        for vx,vy,vz in q:
                            rx,ry,rz = self.rot(vx,vy,vz, self.yaw, self.pitch)
                            sx,sy,sz = self.proj(rx,ry,rz)
                            pts.extend([sx,sy]); zs.append(sz)
                        items.append((sum(zs)/4, "poly", pts, col))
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
