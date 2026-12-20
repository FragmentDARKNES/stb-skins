import os
import shutil
import subprocess
import sys
import textwrap
import zipfile
from pathlib import Path
from PIL import Image

for f in ("part1.py", "part2.py", "part3.py"):
    p = Path(f)
    if not p.exists() or p.stat().st_size < 50:
        raise SystemExit(f"Файл {f} отсутствует или пустой!")

if not Path("logo.png").exists() and Path("62376f0a1a5cd5be.png").exists():
    shutil.copy("62376f0a1a5cd5be.png", "logo.png")

p1 = Path("part1.py").read_text(encoding="utf-8")
p2 = Path("part2.py").read_text(encoding="utf-8")
p3 = Path("part3.py").read_text(encoding="utf-8")
lines = (p1 + "\n" + p2 + "\n" + p3).replace("\t", "    ").splitlines()

cut = None
for i, l in enumerate(lines):
    s = l.strip()
    if s.startswith("def find_java(") or s.startswith("def launch(") or s.startswith("def worker_launch("):
        cut = i
        break

if cut is not None:
    tail = textwrap.dedent("""\
        def find_java(self, real_ver):
            import re
            import subprocess as sp

            need = 17
            if str(real_ver).startswith(("1.21", "1.20.5", "1.20.6")):
                need = 21
            elif str(real_ver).startswith(("1.18", "1.19", "1.20")):
                need = 17
            else:
                need = 8

            cands = []

            try:
                ver_json = Path(MC_DIR) / "versions" / real_ver / f"{real_ver}.json"
                jvm_comp = None
                if ver_json.exists():
                    data = json.loads(ver_json.read_text(encoding="utf-8"))
                    jvm_comp = data.get("javaVersion", {}).get("component")
                if not jvm_comp:
                    if need == 21:
                        jvm_comp = "java-runtime-delta"
                    elif need == 17:
                        jvm_comp = "java-runtime-gamma"
                    else:
                        jvm_comp = "jre-legacy"
                if jvm_comp:
                    minecraft_launcher_lib.runtime.install_jvm_runtime(jvm_comp, MC_DIR)
                    exe = minecraft_launcher_lib.runtime.get_executable_path(jvm_comp, MC_DIR)
                    if exe and Path(exe).exists():
                        cands.append(str(exe))
            except Exception:
                pass

            jh = os.environ.get("JAVA_HOME")
            if jh:
                for n in ("javaw.exe", "java.exe"):
                    p = Path(jh) / "bin" / n
                    if p.exists():
                        cands.append(str(p))

            for name in ("javaw", "java"):
                exe = shutil.which(name)
                if exe and Path(exe).exists():
                    cands.append(exe)

            roots = [
                Path(MC_DIR) / "runtime",
                Path("C:/Program Files/Eclipse Adoptium"),
                Path("C:/Program Files/Java"),
                Path("C:/Program Files/Microsoft"),
                Path("C:/Program Files/Zulu"),
                Path("C:/Program Files/Amazon Corretto"),
                Path("C:/Program Files/BellSoft"),
                Path("C:/Program Files/Oracle"),
                Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Eclipse Adoptium",
            ]
            for root in roots:
                if root and root.exists():
                    for exe_name in ("javaw.exe", "java.exe"):
                        for found in root.rglob(exe_name):
                            cands.append(str(found))

            seen = set()
            uniq = []
            for c in cands:
                low = c.lower()
                if low not in seen:
                    seen.add(low)
                    uniq.append(c)

            def major_of(exe):
                try:
                    flags = 0x08000000 if os.name == "nt" else 0
                    out = sp.check_output([exe, "-version"], stderr=sp.STDOUT, timeout=5, creationflags=flags)
                    txt = out.decode("utf-8", "ignore")
                    m = re.search(r'version "(\\d+)', txt)
                    if m:
                        return int(m.group(1))
                except Exception:
                    pass
                low = exe.lower()
                for v in ("21", "17", "8"):
                    if f"-{v}" in low or f"jdk{v}" in low or f"jre{v}" in low or f"{v}." in low:
                        return int(v)
                return None

            for exe in uniq:
                if major_of(exe) == need:
                    return exe

            return uniq[0] if uniq else None

        def launch(self, ver=None, mode=None):
            nick = self.nick.get().strip() or "ol1ve_kill"
            ram = int(self.ram_slider.get() or 4)
            cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
            client_name = self.cl_combo.get() if hasattr(self, "cl_combo") else "STB Client (меню Right Shift)"
            if not ver:
                if cur == "clients":
                    ver, mode = self.selected_version, "client"
                    client_name = self.cl_combo.get()
                elif cur == "april":
                    ver, mode = APRIL[1], "april"
                else:
                    ver = self.selected_version
                    mode = "client" if self.opt_var.get() else "normal"
                    client_name = "STB Client (меню Right Shift)" if self.cheat_unlocked else "Pojavly Optimize (Sodium + Lithium)"
            self.go_btn.configure(state="disabled")
            self.set_bar(0.1)
            threading.Thread(target=self.worker_launch, args=(ver, mode, nick, ram, client_name), daemon=True).start()

        def worker_launch(self, ver, mode, nick, ram, client_name):
            try:
                real_ver = ver if mode == "april" else resolve_real_version(ver)
                if not real_ver:
                    real_ver = "1.19.4"
                self.set_st(f"Качаю Minecraft {real_ver}...")
                self.set_bar(0.2)
                minecraft_launcher_lib.install.install_minecraft_version(real_ver, MC_DIR)
                lv = real_ver

                if mode == "client":
                    self.set_st(f"Клиент: {client_name} — ставлю Fabric...")
                    self.set_bar(0.4)
                    fab_ver = None
                    try:
                        fab_ver = minecraft_launcher_lib.fabric.install_fabric(real_ver, MC_DIR)
                    except Exception as fe:
                        self.set_st(f"Fabric: {fe}")
                    if isinstance(fab_ver, str) and fab_ver.strip():
                        lv = fab_ver
                    else:
                        try:
                            installed = minecraft_launcher_lib.utils.get_installed_versions(MC_DIR)
                            cands = [v["id"] for v in installed if str(v.get("id", "")).startswith("fabric-loader") and real_ver in str(v.get("id", ""))]
                            lv = cands[-1] if cands else real_ver
                        except Exception:
                            lv = real_ver

                    mdir = Path(MC_DIR) / "mods"
                    mdir.mkdir(exist_ok=True)

                    if "Pulse" in client_name:
                        if not self.pulse_jar or not os.path.exists(self.pulse_jar):
                            raise RuntimeError("Выбери JAR Pulse Visuals во вкладке КЛИЕНТЫ!")
                        self.set_st("Копирую Pulse Visuals...")
                        shutil.copy(self.pulse_jar, mdir / os.path.basename(self.pulse_jar))
                    elif "Meteor" in client_name:
                        self.set_st("Качаю Meteor Client...")
                        dl_meteor(mdir, self.set_st)
                    elif "Pojavly" in client_name:
                        for m in OPT_MODS:
                            self.set_st(f"Качаю {m}...")
                            dl_mod(m, real_ver, mdir, self.set_st)
                    else:
                        self.set_st("Качаю STB Client + оптимизацию...")
                        install_stb_client(real_ver, mdir, self.set_st)
                        target_jar = "1.19.4" if str(real_ver).startswith("1.19") else "1.21.11"
                        if not (mdir / f"stb-client-{target_jar}.jar").exists():
                            raise RuntimeError(f"stb-client-{target_jar}.jar не скачался! Проверь сборку мода в Actions.")
                        for m in OPT_MODS:
                            self.set_st(f"Качаю {m}...")
                            dl_mod(m, real_ver, mdir, self.set_st)

                    try:
                        dl_mod("fabric-api", real_ver, mdir)
                    except Exception:
                        pass

                if self.skin_on.get() and mode != "april":
                    self.set_st("Настраиваю скины (LocalSkin + GitHub)...")
                    self.set_bar(0.75)
                    install_skins(nick)

                self.set_st("Проверяю Java...")
                self.set_bar(0.82)
                java_exe = self.find_java(real_ver)
                if not java_exe or not Path(java_exe).exists():
                    raise RuntimeError("Java не найдена! Установи Java 17 (для 1.19.4) или Java 21 (для 1.21.x) с adoptium.net и перезапусти лаунчер.")

                self.save_profile()
                self.save_stb_config()

                opt = minecraft_launcher_lib.utils.generate_test_options()
                opt.update({
                    "username": nick,
                    "uuid": offline_uuid(nick),
                    "token": "0",
                    "executablePath": str(java_exe),
                    "jvmArguments": [f"-Xmx{ram}G", f"-Xms{max(1, ram//2)}G", "-XX:+UseG1GC", "-Dfile.encoding=UTF-8"]
                })
                self.set_st("Запускаю...")
                self.set_bar(0.95)
                cmd = minecraft_launcher_lib.command.get_minecraft_command(lv, MC_DIR, opt)
                subprocess.Popen(cmd)
                self.set_bar(1.0)
                self.set_st("Игра запущена! Меню: Right Shift")
                self.after(2000, self.destroy)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Ошибка запуска", str(e)))
                self.set_st(f"Ошибка: {e}")
                self.set_bar(0)
                self.after(0, lambda: self.go_btn.configure(state="normal"))
        """)
    tail_lines = [("    " + l if l.strip() else "") for l in tail.splitlines()]
    tail_lines += ["", 'if __name__ == "__main__":', "    App().mainloop()"]
    lines = lines[:cut] + tail_lines

Path("launcher.py").write_text("\n".join(lines) + "\n", encoding="utf-8")

chk = subprocess.run([sys.executable, "-m", "py_compile", "launcher.py"], capture_output=True, text=True)
if chk.returncode != 0:
    print(chk.stderr)
    raise SystemExit(1)

if Path("logo.png").exists():
    im = Image.open("logo.png").convert("RGBA")
    im.save("icon.ico", sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
else:
    Image.new("RGBA", (64, 64), (46, 204, 113, 255)).save("icon.ico", sizes=[(64,64),(32,32),(16,16)])

res = subprocess.run([
    sys.executable, "-m", "PyInstaller",
    "--noconfirm", "--clean", "--onedir", "--noconsole",
    "--icon=icon.ico",
    "--add-data", "logo.png;.",
    "--add-data", "icon.ico;.",
    "--collect-all", "customtkinter",
    "--collect-all", "minecraft_launcher_lib",
    "--collect-all", "PIL",
    "--hidden-import", "darkdetect",
    "--hidden-import", "packaging",
    "--name", "SantaBarbara_STB",
    "launcher.py"
])
if res.returncode != 0:
    raise SystemExit("PyInstaller failed")

dist_dir = Path("dist/SantaBarbara_STB")
zip_path = Path("SantaBarbara_STB.zip")
if zip_path.exists():
    zip_path.unlink()
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for root_dir, dirs, files in os.walk(dist_dir):
        for f in files:
            p = Path(root_dir) / f
            z.write(p, p.relative_to(dist_dir))
print("[STB] Packed SantaBarbara_STB.zip")
