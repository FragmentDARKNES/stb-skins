import json, re, shutil, subprocess as sp
from pathlib import Path

def _java_major(exe):
    try:
        flags = 0x08000000 if os.name == "nt" else 0
        out = sp.check_output([exe, "-version"], stderr=sp.STDOUT, timeout=6, creationflags=flags)
        m = re.search(r'version "(\d+)', out.decode("utf-8", "ignore"))
        if m: return int(m.group(1))
    except Exception: pass
    low = str(exe).lower()
    for v in ("21","17","8"):
        if f"-{v}" in low or f"jdk{v}" in low or f"jre{v}" in low or f"{v}." in low: return int(v)
    return None

class LaunchMixin:
    def find_java(self, real_ver):
        need = 21 if str(real_ver).startswith(("1.21","1.20.5","1.20.6")) else 17 if str(real_ver).startswith(("1.18","1.19","1.20")) else 8
        cands = []
        try:
            vj = Path(MC_DIR)/"versions"/real_ver/f"{real_ver}.json"; jc = None
            if vj.exists(): jc = json.loads(vj.read_text(encoding="utf-8")).get("javaVersion",{}).get("component")
            if not jc: jc = {21:"java-runtime-delta",17:"java-runtime-gamma"}.get(need,"jre-legacy")
            minecraft_launcher_lib.runtime.install_jvm_runtime(jc, MC_DIR)
            ex = minecraft_launcher_lib.runtime.get_executable_path(jc, MC_DIR)
            if ex and Path(ex).exists(): cands.append(str(ex))
        except Exception: pass
        jh = os.environ.get("JAVA_HOME")
        if jh:
            for n in ("javaw.exe","java.exe"):
                p = Path(jh)/"bin"/n
                if p.exists(): cands.append(str(p))
        for n in ("javaw","java"):
            ex = shutil.which(n)
            if ex and Path(ex).exists(): cands.append(ex)
        for root in [Path(MC_DIR)/"runtime", Path("C:/Program Files/Eclipse Adoptium"), Path("C:/Program Files/Java"), Path("C:/Program Files/Microsoft"), Path("C:/Program Files/Zulu"), Path("C:/Program Files/Amazon Corretto"), Path("C:/Program Files/BellSoft"), Path(os.environ.get("LOCALAPPDATA",""))/"Programs"/"Eclipse Adoptium"]:
            if root and root.exists():
                for en in ("javaw.exe","java.exe"):
                    for f in root.rglob(en): cands.append(str(f))
        seen, uniq = set(), []
        for c in cands:
            if c.lower() not in seen: seen.add(c.lower()); uniq.append(c)
        for ex in uniq:
            if _java_major(ex) == need: return ex
        return uniq[0] if uniq else None

    def launch(self, ver=None, mode=None):
        nick = self.nick.get().strip() or "ol1ve_kill"; ram = int(self.ram_slider.get() or 4)
        cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
        cn = self.cl_combo.get() if hasattr(self,"cl_combo") else "Astral Client (меню Right Shift)"
        if not ver:
            if cur == "clients": ver, mode = self.selected_version, "client"; cn = self.cl_combo.get()
            elif cur == "april": ver, mode = APRIL[1], "april"
            else: ver = self.selected_version; mode = "client" if self.opt_var.get() else "normal"; cn = "Astral Client (меню Right Shift)" if self.cheat_unlocked else "Astral Optimize (OneClient-набор)"
        self.go_btn.configure(state="disabled"); self.set_bar(0.1)
        threading.Thread(target=self.worker_launch, args=(ver, mode, nick, ram, cn), daemon=True).start()

    def worker_launch(self, ver, mode, nick, ram, cn):
        try:
            rv = ver if mode == "april" else resolve_real_version(ver)
            if not rv: rv = "1.19.4"
            self.set_st(f"Качаю Minecraft {rv}..."); self.set_bar(0.2)
            minecraft_launcher_lib.install.install_minecraft_version(rv, MC_DIR); lv = rv
            if mode == "client":
                self.set_st(f"Клиент: {cn} — Fabric..."); self.set_bar(0.4)
                fv = None
                try: fv = minecraft_launcher_lib.fabric.install_fabric(rv, MC_DIR)
                except Exception as fe: self.set_st(f"Fabric: {fe}")
                if isinstance(fv, str) and fv.strip(): lv = fv
                else:
                    try:
                        inst = minecraft_launcher_lib.utils.get_installed_versions(MC_DIR)
                        cs = [v["id"] for v in inst if str(v.get("id","")).startswith("fabric-loader") and rv in str(v.get("id",""))]
                        lv = cs[-1] if cs else rv
                    except Exception: lv = rv
                md = Path(MC_DIR)/"mods"; md.mkdir(exist_ok=True)
                if "Pulse" in cn:
                    if not self.pulse_jar or not os.path.exists(self.pulse_jar): raise RuntimeError("Выбери JAR Pulse!")
                    shutil.copy(self.pulse_jar, md/os.path.basename(self.pulse_jar))
                elif "Meteor" in cn:
                    self.set_st("Качаю Meteor..."); dl_meteor(md, self.set_st)
                elif "Optimize" in cn:
                    self.set_st("Astral Optimize (OneClient-набор)..."); install_optimizations(rv, md, dl_mod, self.set_st)
                else:
                    self.set_st("Astral Client + оптимизация..."); install_astral_client(rv, md, self.set_st); install_optimizations(rv, md, dl_mod, self.set_st)
                try: dl_mod("fabric-api", rv, md)
                except Exception: pass
            if hasattr(self, "plugin_entries") and self.plugin_entries:
                for name, api, err in call_hooks(self.plugin_entries, "on_before_launch", self, rv):
                    if err: self.set_st(f"Плагин {name}: {err}")
                    if api.bg_color:
                        try: self.configure(fg_color=api.bg_color)
                        except Exception: pass
            if self.skin_on.get() and mode != "april":
                self.set_st("Скины Astral..."); self.set_bar(0.75); install_skins(nick)
            self.set_st("Проверяю Java..."); self.set_bar(0.82)
            jx = self.find_java(rv)
            if not jx or not Path(jx).exists(): raise RuntimeError("Java не найдена! Установи Java 17 для 1.19.4 или 21 для 1.21.x.")
            self.save_profile(); self.save_stb_config()
            extra = []
            if hasattr(self, "plugin_entries") and self.plugin_entries:
                for name, api, err in call_hooks(self.plugin_entries, "on_before_launch", self, rv): extra.extend(api.jvm_args)
            opt = minecraft_launcher_lib.utils.generate_test_options()
            opt.update({"username":nick,"uuid":offline_uuid(nick),"token":"0","executablePath":str(jx),
                        "jvmArguments":[f"-Xmx{ram}G",f"-Xms{max(1,ram//2)}G","-XX:+UseG1GC","-Dfile.encoding=UTF-8"]+extra})
            self.set_st("Запускаю..."); self.set_bar(0.95)
            subprocess.Popen(minecraft_launcher_lib.command.get_minecraft_command(lv, MC_DIR, opt))
            self.set_bar(1.0); self.set_st("Игра запущена! H — голо-HUD, Right Shift — меню"); self.after(2000, self.destroy)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Ошибка запуска", str(e)))
            self.set_st(f"Ошибка: {e}"); self.set_bar(0)
            self.after(0, lambda: self.go_btn.configure(state="normal"))
