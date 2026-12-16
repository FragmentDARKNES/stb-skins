import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import minecraft_launcher_lib
import requests
from PIL import Image, ImageTk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

BASE_DIR = Path(sys._MEIPASS) if hasattr(sys, "_MEIPASS") else Path(__file__).parent
EXE_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent

MC_DIR = minecraft_launcher_lib.utils.get_minecraft_directory()
LOGO_PATH = BASE_DIR / "logo.png"
AUTHLIB_JAR = EXE_DIR / "authlib-injector.jar"

STB_SKIN_ROOT = "https://fragmentdarknes.github.io/stb-skins/"

APRIL_FOOLS_IDS = [
    "25w14craftmine", "24w14potato", "23w13a_or_b",
    "22w13oneBlockAtATime", "20w14∞", "3D Shareware v1.34", "2.0"
]

OPTIMIZE_MODS = ["sodium", "lithium", "ferrite-core", "immediatelyfast", "fabric-api"]


def offline_uuid(username: str) -> str:
    data = f"OfflinePlayer:{username}".encode("utf-8")
    h = bytearray(hashlib.md5(data).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def download_modrinth_mod(slug: str, mc_version: str, mods_dir: Path):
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
        dest.write_bytes(requests.get(file_info["url"], timeout=30).content)
    return dest


def download_meteor(mods_dir: Path):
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
        dest.write_bytes(requests.get(jar["browser_download_url"], timeout=30).content)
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
                dest_jar.write_bytes(requests.get(jar["browser_download_url"], timeout=30).content)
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


class SantaBarbaraLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Santa Barbara #STB")
        self.geometry("600x660")
        self.resizable(False, False)

        if LOGO_PATH.exists():
            try:
                self._icon_img = ImageTk.PhotoImage(Image.open(LOGO_PATH).resize((64, 64)))
                self.iconphoto(True, self._icon_img)
            except Exception:
                pass

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(pady=(10, 5), padx=20, fill="x")

        if LOGO_PATH.exists():
            pil_logo = Image.open(LOGO_PATH).resize((90, 90))
            self.logo_ctk = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(90, 90))
            ctk.CTkLabel(header, image=self.logo_ctk, text="").pack(side="left", padx=(0, 15))

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            title_box, text="SANTA BARBARA #STB",
            font=ctk.CTkFont(size=24, weight="bold"), text_color="#2ecc71"
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box, text="WE ARE WAITING FOR YOU, DEAR FRIEND",
            font=ctk.CTkFont(size=10), text_color="gray"
        ).pack(anchor="w")

        top_frame = ctk.CTkFrame(self)
        top_frame.pack(pady=8, padx=20, fill="x")

        ctk.CTkLabel(top_frame, text="Ник:").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        self.user_entry = ctk.CTkEntry(top_frame, width=180)
        self.user_entry.insert(0, "ol1ve_kill")
        self.user_entry.grid(row=0, column=1, padx=8, pady=8)

        ctk.CTkLabel(top_frame, text="ОЗУ (ГБ):").grid(row=0, column=2, padx=8, pady=8, sticky="w")
        self.ram_combo = ctk.CTkComboBox(top_frame, values=["2", "4", "6", "8"], width=70)
        self.ram_combo.set("4")
        self.ram_combo.grid(row=0, column=3, padx=8, pady=8)

        self.skin_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            top_frame, text="Скины STB (CustomSkinLoader)",
            variable=self.skin_var
        ).grid(row=1, column=0, columnspan=4, padx=8, pady=(0, 8), sticky="w")

        self.tabs = ctk.CTkTabview(self, width=540, height=340)
        self.tabs.pack(pady=10, padx=20, fill="x")

        self.tab_release = self.tabs.add("Релизы")
        self.tab_april = self.tabs.add("Первоапрельские")
        self.tab_clients = self.tabs.add("Клиенты")

        all_versions_info = minecraft_launcher_lib.utils.get_version_list()
        all_ids = [v["id"] for v in all_versions_info]
        releases = [v["id"] for v in all_versions_info if v["type"] == "release"][:40]
        april = [vid for vid in APRIL_FOOLS_IDS if vid in all_ids]

        ctk.CTkLabel(self.tab_release, text="Выбери официальный релиз:").pack(pady=(10, 5), anchor="w", padx=10)
        self.release_combo = ctk.CTkComboBox(self.tab_release, values=releases, width=480)
        if releases:
            self.release_combo.set(releases[0])
        self.release_combo.pack(padx=10, pady=5)

        ctk.CTkLabel(self.tab_april, text="Первоапрельские версии Mojang:").pack(pady=(10, 5), anchor="w", padx=10)
        self.april_combo = ctk.CTkComboBox(self.tab_april, values=april or ["Нет доступных"], width=480)
        if april:
            self.april_combo.set(april[0])
        self.april_combo.pack(padx=10, pady=5)
        ctk.CTkLabel(
            self.tab_april,
            text="Старые шуточные версии могут требовать Java 8.",
            text_color="gray"
        ).pack(padx=10, pady=10, anchor="w")

        ctk.CTkLabel(self.tab_clients, text="Выбери клиент / сборку (Fabric):").pack(pady=(10, 5), anchor="w", padx=10)
        self.client_var = ctk.StringVar(value="Meteor Client")
        self.client_combo = ctk.CTkComboBox(
            self.tab_clients,
            values=["Meteor Client", "Pulse Visuals (вручную)", "Pojavly Optimize"],
            variable=self.client_var,
            width=480
        )
        self.client_combo.pack(padx=10, pady=5)

        ctk.CTkLabel(self.tab_clients, text="Версия Minecraft для клиента:").pack(pady=(10, 0), anchor="w", padx=10)
        client_versions = [v for v in releases if v.startswith(("1.20", "1.21"))] or releases
        self.client_mc_combo = ctk.CTkComboBox(self.tab_clients, values=client_versions, width=480)
        if client_versions:
            self.client_mc_combo.set(client_versions[0])
        self.client_mc_combo.pack(padx=10, pady=5)

        self.pulse_path = None
        ctk.CTkButton(
            self.tab_clients, text="Выбрать JAR Pulse Visuals...",
            command=self.pick_pulse_jar, height=30
        ).pack(padx=10, pady=5, anchor="w")

        self.launch_btn = ctk.CTkButton(
            self, text="🚀 ЗАПУСТИТЬ", height=48,
            font=ctk.CTkFont(size=17, weight="bold"),
            fg_color="#1e8449", hover_color="#145a32",
            command=self.start_launch
        )
        self.launch_btn.pack(pady=(10, 5), padx=20, fill="x")

        self.status_label = ctk.CTkLabel(self, text="Готов", text_color="gray")
        self.status_label.pack(pady=(0, 10))

    def set_status(self, text: str):
        self.after(0, lambda: self.status_label.configure(text=text))

    def pick_pulse_jar(self):
        path = filedialog.askopenfilename(title="Выбери JAR Pulse Visuals", filetypes=[("JAR files", "*.jar")])
        if path:
            self.pulse_path = path
            self.set_status(f"Pulse: {os.path.basename(path)}")

    def get_selected_mode(self):
        current_tab = self.tabs.get()
        if current_tab == "Релизы":
            return "normal", self.release_combo.get()
        if current_tab == "Первоапрельские":
            return "april", self.april_combo.get()
        return "client", self.client_mc_combo.get()

    def start_launch(self):
        username = self.user_entry.get().strip() or "ol1ve_kill"
        try:
            ram = int(self.ram_combo.get())
        except ValueError:
            ram = 4

        mode, mc_version = self.get_selected_mode()
        if not mc_version or mc_version == "Нет доступных":
            messagebox.showerror("Ошибка", "Выбери версию")
            return

        self.launch_btn.configure(state="disabled")
        threading.Thread(
            target=self._launch_thread,
            args=(mode, mc_version, username, ram),
            daemon=True
        ).start()

    def _launch_thread(self, mode, mc_version, username, ram_gb):
        try:
            self.set_status(f"Проверяю и качаю {mc_version}...")
            minecraft_launcher_lib.install.install_minecraft_version(mc_version, MC_DIR)

            launch_version = mc_version

            if mode == "client":
                self.set_status("Ставлю Fabric...")
                launch_version = minecraft_launcher_lib.fabric.install_fabric(mc_version, MC_DIR)
                mods_dir = Path(MC_DIR) / "mods"
                mods_dir.mkdir(exist_ok=True)

                client_name = self.client_var.get()
                if client_name == "Meteor Client":
                    self.set_status("Качаю Meteor Client...")
                    download_meteor(mods_dir)
                elif client_name == "Pojavly Optimize":
                    for slug in OPTIMIZE_MODS:
                        self.set_status(f"Качаю {slug}...")
                        download_modrinth_mod(slug, mc_version, mods_dir)
                elif client_name == "Pulse Visuals (вручную)":
                    if not self.pulse_path or not os.path.exists(self.pulse_path):
                        raise RuntimeError("Не выбран JAR Pulse Visuals")
                    self.set_status("Копирую Pulse Visuals...")
                    shutil.copy(self.pulse_path, mods_dir / os.path.basename(self.pulse_path))

                try:
                    download_modrinth_mod("fabric-api", mc_version, mods_dir)
                except Exception:
                    pass

            if self.skin_var.get() and mode != "april":
                self.set_status("Настраиваю скины STB...")
                install_stb_skin_support()

            options = minecraft_launcher_lib.utils.generate_test_options()
            options["username"] = username
            options["uuid"] = offline_uuid(username)
            options["token"] = "0"
            options["launcherName"] = "Santa Barbara #STB"
            options["launcherVersion"] = "1.0"

            jvm_args = [
                f"-Xmx{ram_gb}G", f"-Xms{max(1, ram_gb // 2)}G",
                "-XX:+UnlockExperimentalVMOptions",
                "-XX:+UseG1GC",
                "-XX:G1NewSizePercent=20",
                "-XX:G1ReservePercent=20",
                "-XX:MaxGCPauseMillis=50",
                "-XX:G1HeapRegionSize=32M",
                "-Dfile.encoding=UTF-8"
            ]

            if AUTHLIB_JAR.exists():
                jvm_args.append(f"-javaagent:{AUTHLIB_JAR}=ely.by")

            options["jvmArguments"] = jvm_args

            self.set_status("Запускаю Minecraft...")
            cmd = minecraft_launcher_lib.command.get_minecraft_command(launch_version, MC_DIR, options)
            subprocess.Popen(cmd)
            self.set_status("Игра запущена!")
            self.after(2500, self.destroy)

        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
            self.set_status("Ошибка")
            self.after(0, lambda: self.launch_btn.configure(state="normal"))


if __name__ == "__main__":
    SantaBarbaraLauncher().mainloop()
