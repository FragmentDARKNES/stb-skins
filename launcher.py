import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk

import customtkinter as ctk
import minecraft_launcher_lib
import requests
from PIL import Image, ImageDraw, ImageTk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

BASE_DIR = Path(sys._MEIPASS) if hasattr(sys, "_MEIPASS") else Path(__file__).parent
EXE_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent

MC_DIR = minecraft_launcher_lib.utils.get_minecraft_directory()
LOGO_PATH = BASE_DIR / "logo.png"
AUTHLIB_JAR = EXE_DIR / "authlib-injector.jar"

STB_SKIN_ROOT = "https://fragmentdarknes.github.io/stb-skins/"
DEFAULT_NICK = "ol1ve_kill"

APRIL_FOOLS = [
    ("25w14craftmine", "Craftmine Update — создание собственных шахт"),
    ("24w14potato", "Poisonous Potato — картофельное измерение и 100+ предметов"),
    ("23w13a_or_b", "The Vote Update — голосование за правила мира"),
    ("22w13oneBlockAtATime", "One Block at a Time — один блок в руке"),
    ("20w14∞", "Ultimate Content — бесконечные измерения"),
    ("3D Shareware v1.34", "3D Minecraft — шуточная версия 2019 года"),
    ("2.0", "Minecraft 2.0 — классика 2013 года (нужна Java 8)"),
]

OPTIMIZE_MODS = ["sodium", "lithium", "ferrite-core", "immediatelyfast", "fabric-api"]


def offline_uuid(username: str) -> str:
    data = f"OfflinePlayer:{username}".encode("utf-8")
    h = bytearray(hashlib.md5(data).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def resample_nearest():
    return getattr(Image, "Resampling", Image).NEAREST


def download_file_with_progress(url: str, dest: Path, status_cb=None):
    r = requests.get(url, stream=True, timeout=60)
    r.raise_for_status()
    total = int(r.headers.get("content-length", 0))
    done = 0
    tmp = dest.with_suffix(dest.suffix + ".part")
    with open(tmp, "wb") as f:
        for chunk in r.iter_content(8192):
            if not chunk:
                continue
            f.write(chunk)
            done += len(chunk)
            if status_cb and total:
                status_cb(int(done * 100 / total))
    tmp.replace(dest)
    return dest


def download_modrinth_mod(slug: str, mc_version: str, mods_dir: Path, status_cb=None):
    url = f"https://api.modrinth.com/v2/project/{slug}/version"
    params = {"loaders": '["fabric"]', "game_versions": f'["{mc_version}"]'}
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    versions = r.json()
    if not versions:
        raise RuntimeError(f"Нет версии мода {slug} для {mc_version}")
    file_info = versions[0]["files"][0]
    dest = mods_dir / file_info["filename"]
    if not dest.exists():
        if status_cb:
            status_cb(f"Качаю {file_info['filename']}...")
        download_file_with_progress(file_info["url"], dest)
    return dest


def download_meteor(mods_dir: Path, status_cb=None):
    r = requests.get(
        "https://api.github.com/repos/MeteorDevelopment/meteor-client/releases/latest",
        timeout=15
    )
    r.raise_for_status()
    assets = r.json().get("assets", [])
    jar = next((a for a in assets if a["name"].endswith(".jar")), None)
    if not jar:
        raise RuntimeError("Не найден JAR Meteor Client")
    dest = mods_dir / jar["name"]
    if not dest.exists():
        if status_cb:
            status_cb(f"Качаю {jar['name']}...")
        download_file_with_progress(jar["browser_download_url"], dest)
    return dest


def install_stb_skin_support():
    mods_dir = Path(MC_DIR) / "mods"
    csl_dir = Path(MC_DIR) / "CustomSkinLoader"
    mods_dir.mkdir(exist_ok=True)
    csl_dir.mkdir(exist_ok=True)

    dest_jar = mods_dir / "CustomSkinLoader_Universal.jar"
    if not dest_jar.exists():
        try:
            r = requests.get(
                "https://api.github.com/repos/xfl03/CustomSkinLoader/releases/latest",
                timeout=15
            )
            assets = r.json().get("assets", [])
            jar = next(
                (a for a in assets if "Universal" in a["name"] and a["name"].endswith(".jar")),
                None
            ) or next((a for a in assets if a["name"].endswith(".jar")), None)
            if jar:
                download_file_with_progress(jar["browser_download_url"], dest_jar)
        except Exception:
            pass

    cfg = {
        "version": "14.10",
        "loadlist": [
            {
                "name": "SantaBarbaraSTB",
                "type": "CustomSkinAPI",
                "root": STB_SKIN_ROOT
            }
        ],
        "enableCape": False,
        "enableDynamicSkull": False
    }
    (csl_dir / "CustomSkinLoader.json").write_text(
        json.dumps(cfg, indent=2), encoding="utf-8"
    )


class MatrixCanvas(tk.Canvas):
    """Анимированная шапка с падающими зелёными частицами."""
    def __init__(self, master, height=54, **kwargs):
        super().__init__(master, height=height, bg="#040a06", highlightthickness=0, **kwargs)
        self.cols = 70
        self.drops = [random.randint(0, 15) for _ in range(self.cols)]
        self.chars = [random.choice("01STB#*)!?") for _ in range(self.cols)]
        self._running = True
        self.after(80, self._tick)

    def _tick(self):
        if not self._running:
            return
        self.delete("all")
        w = max(self.winfo_width(), 600)
        h = max(self.winfo_height(), 54)
        step_x = w / self.cols
        for i in range(self.cols):
            x = i * step_x
            y = self.drops[i] * 14
            alpha_col = "#2ecc71" if i % 3 == 0 else "#1e8449"
            self.create_text(x, y, text=self.chars[i], fill=alpha_col, font=("Consolas", 11, "bold"))
            self.drops[i] += 1
            if y > h + 10:
                self.drops[i] = random.randint(-5, 0)
                self.chars[i] = random.choice("01STB#*)!?")
        self.after(90, self._tick)


class SantaBarbaraLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SANTA BARBARA #STB")
        self.geometry("940x640")
        self.minsize(900, 620)
        self.configure(fg_color="#050806")
        self.resizable(False, False)

        self._icon_img = None
        if LOGO_PATH.exists():
            try:
                self._icon_img = ImageTk.PhotoImage(Image.open(LOGO_PATH).resize((64, 64)))
                self.iconphoto(True, self._icon_img)
            except Exception:
                pass

        self.pulse_phase = 0.0
        self.scan_y = 0
        self.particles = [{"x": random.randint(10, 140), "y": random.randint(10, 200), "v": random.uniform(0.4, 1.2)} for _ in range(12)]
        self.pulse_path = None

        self.installed_versions_list = []
        self.releases_cache = []
        self.all_version_ids = []

        self._load_versions_data()
        self._build_layout()
        self._show_section("launch")
        self._animate_loop()

    def _load_versions_data(self):
        try:
            data = minecraft_launcher_lib.utils.get_version_list()
            self.all_version_ids = [v["id"] for v in data]
            self.releases_cache = [v["id"] for v in data if v["type"] == "release"][:50]
        except Exception:
            self.releases_cache = ["1.21.1", "1.20.1", "1.19.2", "1.16.5"]

    def _build_layout(self):
        # Боковая панель
        self.sidebar = ctk.CTkFrame(self, width=230, fg_color="#080e0a", corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Логотип
        logo_block = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_block.pack(pady=(18, 10), padx=14, fill="x")
        if LOGO_PATH.exists():
            try:
                pil_logo = Image.open(LOGO_PATH).resize((64, 64))
                self.logo_ctk = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(64, 64))
                ctk.CTkLabel(logo_block, image=self.logo_ctk, text="").pack(side="left", padx=(0, 10))
            except Exception:
                pass
        tbox = ctk.CTkFrame(logo_block, fg_color="transparent")
        tbox.pack(side="left", fill="x")
        ctk.CTkLabel(tbox, text="SANTA\nBARBARA", font=ctk.CTkFont(family="Consolas", size=16, weight="bold"), text_color="#2ecc71", justify="left").pack(anchor="w")
        ctk.CTkLabel(tbox, text="#STB", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color="#76ff03").pack(anchor="w")

        # Ник и память
        user_card = ctk.CTkFrame(self.sidebar, fg_color="#0c140e", border_color="#184d2c", border_width=1, corner_radius=10)
        user_card.pack(padx=12, pady=8, fill="x")
        ctk.CTkLabel(user_card, text="ИГРОК", font=ctk.CTkFont(size=10, weight="bold"), text_color="#6b8f77").pack(anchor="w", padx=10, pady=(8, 0))
        self.user_entry = ctk.CTkEntry(user_card, height=32, fg_color="#050a06", border_color="#1e8449")
        self.user_entry.insert(0, DEFAULT_NICK)
        self.user_entry.pack(padx=10, pady=(4, 6), fill="x")

        ctk.CTkLabel(user_card, text="ОЗУ ДЛЯ ИГРЫ (ГБ)", font=ctk.CTkFont(size=10, weight="bold"), text_color="#6b8f77").pack(anchor="w", padx=10)
        self.ram_combo = ctk.CTkComboBox(user_card, values=["2", "4", "6", "8", "12"], height=30, fg_color="#050a06", border_color="#1e8449")
        self.ram_combo.set("4")
        self.ram_combo.pack(padx=10, pady=(4, 10), fill="x")

        # Навигация
        ctk.CTkLabel(self.sidebar, text="НАВИГАЦИЯ", font=ctk.CTkFont(size=10, weight="bold"), text_color="#4c6b56").pack(anchor="w", padx=18, pady=(8, 4))

        self.nav_buttons = {}
        nav_items = [
            ("launch", "▶  ГЛАВНАЯ / ЗАПУСК"),
            ("clients", "⚡  КЛИЕНТЫ"),
            ("mods", "📦  МОДЫ (MODRINTH)"),
            ("files", "📁  ФАЙЛЫ И ВЕРСИИ"),
            ("april", "☠  ПЕРВОАПРЕЛЬСКИЕ"),
        ]
        for key, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w", height=40, corner_radius=8,
                fg_color="transparent", hover_color="#102417", text_color="#b8d8c2",
                font=ctk.CTkFont(size=12, weight="bold"),
                command=lambda k=key: self._show_section(k)
            )
            btn.pack(padx=12, pady=3, fill="x")
            self.nav_buttons[key] = btn

        # Чекбокс скинов внизу сайдбара
        bottom_card = ctk.CTkFrame(self.sidebar, fg_color="#0c140e", border_color="#184d2c", border_width=1, corner_radius=10)
        bottom_card.pack(side="bottom", padx=12, pady=12, fill="x")
        self.skin_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            bottom_card, text="Скины STB (GitHub)", variable=self.skin_var,
            checkbox_width=18, checkbox_height=18, text_color="#9ed4ad"
        ).pack(padx=10, pady=10, anchor="w")

        # Правая часть
        self.right = ctk.CTkFrame(self, fg_color="#050806", corner_radius=0)
        self.right.pack(side="left", fill="both", expand=True)

        # Анимированная шапка
        self.matrix = MatrixCanvas(self.right, height=54)
        self.matrix.pack(fill="x")

        self.header_bar = ctk.CTkFrame(self.right, height=40, fg_color="#08100a", corner_radius=0)
        self.header_bar.pack(fill="x")
        self.section_title = ctk.CTkLabel(
            self.header_bar, text="ГЛАВНАЯ", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color="#2ecc71"
        )
        self.section_title.pack(side="left", padx=18, pady=8)
        self.skin_status_lbl = ctk.CTkLabel(
            self.header_bar, text="● STB CATALOG ONLINE", font=ctk.CTkFont(family="Consolas", size=11), text_color="#76ff03"
        )
        self.skin_status_lbl.pack(side="right", padx=18)

        # Контейнер страниц
        self.content_area = ctk.CTkFrame(self.right, fg_color="transparent")
        self.content_area.pack(fill="both", expand=True, padx=16, pady=12)

        self.pages = {}
        self._build_launch_page()
        self._build_clients_page()
        self._build_mods_page()
        self._build_files_page()
        self._build_april_page()

        # Нижняя панель прогресса и статуса
        self.footer = ctk.CTkFrame(self.right, height=76, fg_color="#07100a", corner_radius=0)
        self.footer.pack(fill="x", side="bottom")
        self.footer.pack_propagate(False)

        self.status_label = ctk.CTkLabel(
            self.footer, text="Готов к запуску", font=ctk.CTkFont(family="Consolas", size=12), text_color="#9ed4ad"
        )
        self.status_label.pack(anchor="w", padx=18, pady=(8, 2))

        self.progress_bar = ctk.CTkProgressBar(self.footer, height=10, progress_color="#2ecc71", fg_color="#122418")
        self.progress_bar.pack(fill="x", padx=18, pady=(2, 6))
        self.progress_bar.set(0)

        # Главная кнопка запуска внизу
        self.launch_btn = ctk.CTkButton(
            self.footer, text="🚀  ЗАПУСТИТЬ MINECRAFT", height=0,
            fg_color="#145a32", hover_color="#1e8449",
            border_color="#2ecc71", border_width=2,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_launch
        )
        # В footer не влезет всё сразу, поэтому кнопку вынесем поверх нижней зоны в главную страницу + закрепим в шапке?
        # Лучше сделаем компактную панель: прогресс слева, кнопка запуска справа.
        self.footer.pack_forget()
        self.footer = ctk.CTkFrame(self.right, height=86, fg_color="#07100a", corner_radius=0)
        self.footer.pack(fill="x", side="bottom")
        self.footer.pack_propagate(False)

        left_f = ctk.CTkFrame(self.footer, fg_color="transparent")
        left_f.pack(side="left", fill="both", expand=True, padx=(18, 10), pady=8)
        self.status_label = ctk.CTkLabel(left_f, text="Готов к запуску", font=ctk.CTkFont(family="Consolas", size=12), text_color="#9ed4ad")
        self.status_label.pack(anchor="w")
        self.progress_bar = ctk.CTkProgressBar(left_f, height=10, progress_color="#2ecc71", fg_color="#122418")
        self.progress_bar.pack(fill="x", pady=(8, 0))
        self.progress_bar.set(0)

        self.launch_btn = ctk.CTkButton(
            self.footer, text="🚀  ЗАПУСТИТЬ", width=210, height=48,
            fg_color="#145a32", hover_color="#1e8449",
            border_color="#2ecc71", border_width=2,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_launch
        )
        self.launch_btn.pack(side="right", padx=18, pady=16)

    # ---------- Страницы ----------
    def _build_launch_page(self):
        page = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.pages["launch"] = page

        left = ctk.CTkFrame(page, fg_color="#0a120c", border_color="#184d2c", border_width=1, corner_radius=14)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        ctk.CTkLabel(left, text="ПРЕВЬЮ СКИНА И ПРОФИЛЬ", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color="#2ecc71").pack(anchor="w", padx=14, pady=(12, 4))

        self.skin_canvas = tk.Canvas(left, width=190, height=220, bg="#040805", highlightthickness=1, highlightbackground="#1e8449")
        self.skin_canvas.pack(pady=8)

        self.skin_file_lbl = ctk.CTkLabel(left, text="Скин: ol1ve_kill (STB)", font=ctk.CTkFont(family="Consolas", size=11), text_color="#8ab899")
        self.skin_file_lbl.pack(pady=(0, 6))

        ctk.CTkButton(
            left, text="🔄 Обновить скин с сайта", height=30, fg_color="#102a18", hover_color="#184d2c",
            border_color="#1e8449", border_width=1, command=self.refresh_skin_preview
        ).pack(padx=14, pady=(0, 10), fill="x")

        right = ctk.CTkFrame(page, fg_color="#0a120c", border_color="#184d2c", border_width=1, corner_radius=14)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))

        ctk.CTkLabel(right, text="БЫСТРЫЙ ЗАПУСК (ОФФЛАЙН / ПИРАТКА)", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color="#2ecc71").pack(anchor="w", padx=14, pady=(14, 6))
        ctk.CTkLabel(right, text="Выбери релиз Minecraft. Fabric и оптимизация включаются во вкладке «Клиенты».", text_color="#7da389", wraplength=380, justify="left").pack(anchor="w", padx=14, pady=(0, 10))

        ctk.CTkLabel(right, text="ВЕРСИЯ MINECRAFT:", font=ctk.CTkFont(size=11, weight="bold"), text_color="#6b8f77").pack(anchor="w", padx=14)
        self.release_combo = ctk.CTkComboBox(right, values=self.releases_cache, height=36, fg_color="#050a06", border_color="#1e8449")
        if self.releases_cache:
            self.release_combo.set(self.releases_cache[0])
        self.release_combo.pack(padx=14, pady=(4, 14), fill="x")

        self.quick_optimize_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            right, text="Оптимизация (Fabric + Sodium / Lithium / FerriteCore)",
            variable=self.quick_optimize_var, checkbox_width=18, checkbox_height=18, text_color="#9ed4ad"
        ).pack(anchor="w", padx=14, pady=6)

        ctk.CTkLabel(
            right,
            text="Память и ник меняются слева.\nНажми «ЗАПУСТИТЬ» внизу справа — лаунчер сам скачает игру, Fabric и моды.",
            text_color="#5f806a", justify="left"
        ).pack(anchor="w", padx=14, pady=(18, 0))

        self.refresh_skin_preview()

    def _build_clients_page(self):
        page = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.pages["clients"] = page

        card = ctk.CTkFrame(page, fg_color="#0a120c", border_color="#184d2c", border_width=1, corner_radius=14)
        card.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(card, text="ВЫБОР КЛИЕНТА / СБОРКИ (FABRIC)", font=ctk.CTkFont(family="Consolas", size=13, weight="bold"), text_color="#2ecc71").pack(anchor="w", padx=16, pady=(14, 8))

        self.client_var = ctk.StringVar(value="Pojavly Optimize (Sodium + Lithium...)")
        self.client_combo = ctk.CTkComboBox(
            card,
            values=[
                "Pojavly Optimize (Sodium + Lithium...)",
                "Meteor Client (чит-клиент, свежий релиз)",
                "Pulse Visuals (выбрать JAR вручную)",
            ],
            variable=self.client_var,
            height=36, fg_color="#050a06", border_color="#1e8449"
        )
        self.client_combo.pack(padx=16, pady=6, fill="x")

        ctk.CTkLabel(card, text="Версия Minecraft под клиент:", text_color="#6b8f77").pack(anchor="w", padx=16, pady=(10, 2))
        client_versions = [v for v in self.releases_cache if v.startswith(("1.21", "1.20", "1.19"))] or self.releases_cache
        self.client_mc_combo = ctk.CTkComboBox(card, values=client_versions, height=34, fg_color="#050a06", border_color="#1e8449")
        if client_versions:
            self.client_mc_combo.set(client_versions[0])
        self.client_mc_combo.pack(padx=16, pady=(0, 10), fill="x")

        self.pulse_btn = ctk.CTkButton(
            card, text="Выбрать локальный JAR для Pulse Visuals...", height=34,
            fg_color="#102a18", hover_color="#184d2c", border_color="#1e8449", border_width=1,
            command=self.pick_pulse_jar
        )
        self.pulse_btn.pack(padx=16, pady=(0, 14), anchor="w")

        info = ctk.CTkFrame(page, fg_color="#08100a", border_color="#143d23", border_width=1, corner_radius=12)
        info.pack(fill="x")
        ctk.CTkLabel(
            info,
            text="• Pojavly Optimize — автоматически ставит Fabric и качает Sodium, Lithium, FerriteCore, ImmediatelyFast и Fabric API.\n"
                 "• Meteor Client — качает последний JAR с GitHub + Fabric API (выбирай свежую версию игры).\n"
                 "• Pulse Visuals — закрытый/платный клиент, поэтому его JAR нужно указать вручную.",
            justify="left", text_color="#8ab899"
        ).pack(padx=16, pady=12, anchor="w")

    def _bui
