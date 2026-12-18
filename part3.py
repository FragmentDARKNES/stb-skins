    def load_profile(self):
        try:
            if PROFILE_PATH.exists():
                return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
        return {"coins": 20000, "owned": ["Рамка Неон #STB"], "equipped": "", "nick_anim": "Пульс Зеленого", "emote": "Танец STB", "frame": "Рамка Неон #STB"}

    def save_profile(self):
        try:
            PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
            self.profile.update({"coins": self.coins, "owned": list(self.owned), "equipped": self.equipped})
            PROFILE_PATH.write_text(json.dumps(self.profile, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def bonus_coins(self):
        self.coins += 5000
        if hasattr(self, "coins_lbl"):
            self.coins_lbl.configure(text=f"💰 STB Coins: {self.coins}")
        self.save_profile()
        self.set_st("Начислено +5000 STB Coins!")

    def buy_item(self, name, price):
        if name in self.owned:
            self.set_st(f"«{name}» уже куплено")
            return
        if self.coins < price:
            self.set_st(f"Не хватает {price - self.coins} STB Coins!")
            return
        self.coins -= price
        self.owned.add(name)
        self.save_profile()
        if hasattr(self, "coins_lbl"):
            self.coins_lbl.configure(text=f"💰 STB Coins: {self.coins}")
        self.ref_shop()
        self.ref_cosmetics()
        self.set_st(f"Куплено: {name} (-{price} coins)")

    def ref_shop(self):
        if not hasattr(self, "shop_scroll"):
            return
        for w in self.shop_scroll.winfo_children():
            w.destroy()
        cur_cat = None
        for cat, name, price, desc in SHOP_ITEMS:
            if cat != cur_cat:
                cur_cat = cat
                ctk.CTkLabel(self.shop_scroll, text=f"— {cat.upper()} —", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=10, pady=(8, 2))
            row = ctk.CTkFrame(self.shop_scroll, fg_color="#0c1810")
            row.pack(fill="x", padx=6, pady=3)
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=8, pady=6)
            ctk.CTkLabel(info, text=name, text_color="#76ff03", font=ctk.CTkFont(weight="bold")).pack(anchor="w")
            ctk.CTkLabel(info, text=desc, text_color="#8ab899", font=ctk.CTkFont(size=10)).pack(anchor="w")
            owned = name in self.owned
            ctk.CTkButton(row, text="✅ Куплено" if owned else f"🪙 {price}", width=110, height=30, fg_color="#145a32" if owned else "#1e8449", state="disabled" if owned else "normal", command=lambda n=name, pr=price: self.buy_item(n, pr)).pack(side="right", padx=8)

    def equip_cosmetic(self, name):
        self.equipped = "" if name == "Снять" else name
        self.skin3d.cosmetic = self.equipped
        self.save_profile()
        self.save_stb_config()
        self.set_st(f"Косметика: {self.equipped or 'снята'}")
        self.ref_cosmetics()

    def ref_cosmetics(self):
        for w in self.cos_scroll.winfo_children():
            w.destroy()
        row_off = ctk.CTkFrame(self.cos_scroll, fg_color="#0c1810")
        row_off.pack(fill="x", padx=6, pady=3)
        ctk.CTkLabel(row_off, text="Без аксессуара", text_color="#c8f5d4").pack(side="left", padx=10, pady=8)
        ctk.CTkButton(row_off, text="Надеть" if self.equipped else "✅ Надето", width=100, height=28, fg_color="#1e8449", command=lambda: self.equip_cosmetic("Снять")).pack(side="right", padx=8)
        for cat, name, price, desc in SHOP_ITEMS:
            if cat != "Аксессуары":
                continue
            row = ctk.CTkFrame(self.cos_scroll, fg_color="#0c1810")
            row.pack(fill="x", padx=6, pady=3)
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=8, pady=6)
            ctk.CTkLabel(info, text=name, text_color="#76ff03", font=ctk.CTkFont(weight="bold")).pack(anchor="w")
            ctk.CTkLabel(info, text=desc, text_color="#8ab899", font=ctk.CTkFont(size=10)).pack(anchor="w")
            owned = name in self.owned
            if not owned:
                ctk.CTkButton(row, text=f"🔒 {price}", width=100, height=28, fg_color="#1f2a22", state="disabled").pack(side="right", padx=8)
            elif self.equipped == name:
                ctk.CTkButton(row, text="✅ Надето", width=100, height=28, fg_color="#145a32", command=lambda: self.equip_cosmetic("Снять")).pack(side="right", padx=8)
            else:
                ctk.CTkButton(row, text="Надеть", width=100, height=28, fg_color="#1e8449", command=lambda n=name: self.equip_cosmetic(n)).pack(side="right", padx=8)

    def toggle_anim(self, key, var):
        self.anim_flags[key] = bool(var.get())
        self.set_st(f"Анимация «{key}»: {'ВКЛ' if self.anim_flags[key] else 'ВЫКЛ'}")

    def open_folder(self, sub):
        target = Path(MC_DIR) / sub if sub else Path(MC_DIR)
        target.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(target))
        except Exception as e:
            self.set_st(f"Не удалось открыть: {e}")

    def build_april(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages["april"] = p
        sc = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1)
        sc.pack(fill="both", expand=True)
        for v in APRIL:
            row = ctk.CTkFrame(sc, fg_color="#0c1810")
            row.pack(fill="x", padx=6, pady=4)
            ctk.CTkLabel(row, text=v, text_color="#76ff03", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(side="left", padx=10, pady=8)
            ctk.CTkButton(row, text="Запустить", width=90, height=28, fg_color="#1e8449", command=lambda x=v: self.launch(ver=x, mode="april")).pack(side="right", padx=8, pady=4)

    def check_promo(self):
        code = self.promo_entry.get().strip().lower()
        if code == "чит":
            self.cheat_unlocked = True
            self.coins += 50000
            self.save_profile()
            self.promo_lbl.configure(text="Статус: ✅ ПРОМО «ЧИТ» АКТИВИРОВАН", text_color="#76ff03")
            self.cheat_box.pack(fill="x", padx=14, pady=8)
            self.save_stb_config()
            self.update_launch_btn()
            if hasattr(self, "coins_lbl"):
                self.coins_lbl.configure(text=f"💰 STB Coins: {self.coins}")
            self.set_st("Промокод «чит» принят! +50000 coins и боевые модули.")
        else:
            self.promo_lbl.configure(text="Статус: ❌ Неверный код", text_color="#a93226")

    def save_stb_config(self):
        cfg_dir = Path(MC_DIR) / "config"
        cfg_dir.mkdir(exist_ok=True)
        cfg = {
            "unlocked": self.cheat_unlocked,
            "aimbot": self.cheat_unlocked,
            "killaura": self.cheat_unlocked,
            "autototem": self.cheat_unlocked,
            "esp": True,
            "tracers": True,
            "fullbright": True,
            "cosmetic": self.equipped,
            "nick_anim": self.profile.get("nick_anim", "Пульс Зеленого"),
            "emote": self.profile.get("emote", "Танец STB"),
            "frame": self.profile.get("frame", "Рамка Неон #STB")
        }
        (cfg_dir / "stb_client.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")

    def get_vers(self):
        try:
            rels = get_real_releases()
            ordered = []
            for pref in ("1.21.4", "1.19.4", "1.20.1", "1.21.1"):
                if pref in rels:
                    ordered.append(pref)
            for r in rels:
                if r not in ordered:
                    ordered.append(r)
            return ordered[:40]
        except Exception:
            return ["1.21.4", "1.19.4", "1.20.1"]

    def go(self, key):
        titles = {
            "main": "ГЛАВНАЯ / 3D СКИН",
            "clients": "КЛИЕНТЫ",
            "mods": "МОДЫ (MODRINTH)",
            "files": "ФАЙЛЫ",
            "shop": "МАГАЗИН STB",
            "cosmetics": "КОСМЕТИКА",
            "anims": "АНИМАЦИИ ЛАУНЧЕРА",
            "promo": "ПРОМО-КОД",
            "april": "1 АПРЕЛЯ"
        }
        self.title_lbl.configure(text=titles.get(key, "STB"))
        for k, b in self.nav.items():
            b.configure(fg_color="#143d23" if k == key else "transparent", text_color="#fff" if k == key else "#b8d8c2")
        for k, pg in self.pages.items():
            pg.pack(fill="both", expand=True) if k == key else pg.pack_forget()
        if key == "files":
            self.ref_files()
        elif key == "shop":
            self.ref_shop()
        elif key == "cosmetics":
            self.ref_cosmetics()
        self.update_launch_btn()

    def ref_files(self):
        for w in self.vlist.winfo_children():
            w.destroy()
        vdir = Path(MC_DIR) / "versions"
        vdir.mkdir(exist_ok=True)
        for v in (sorted([x.name for x in vdir.iterdir() if x.is_dir()], reverse=True) or ["Нет версий"])[:40]:
            ctk.CTkLabel(self.vlist, text=v, text_color="#b8f5c8").pack(anchor="w", padx=8, pady=4)
        for w in self.mlist.winfo_children():
            w.destroy()
        mdir = Path(MC_DIR) / "mods"
        mdir.mkdir(exist_ok=True)
        for j in sorted(mdir.glob("*.jar"))[:60]:
            r = ctk.CTkFrame(self.mlist, fg_color="#0c1810")
            r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text=j.name[:26], text_color="#b8f5c8", font=ctk.CTkFont(size=10)).pack(side="left", padx=6)
            ctk.CTkButton(r, text="✕", width=26, height=22, fg_color="#5c1a1a", command=lambda p=j: (p.unlink(missing_ok=True), self.ref_files())).pack(side="right", padx=4)

    def save_skin_bytes(self, data, nick):
        cache = Path(MC_DIR) / "stb_cache" / f"{nick}.png"
        cache.parent.mkdir(exist_ok=True)
        img = Image.open(io.BytesIO(data)).convert("RGBA")
        if img.size == (64, 32):
            fixed = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            fixed.paste(img, (0, 0))
            img = fixed
        elif img.size != (64, 64):
            img = img.resize((64, 64), Image.NEAREST)
        img.save(cache)
        local_dir = Path(MC_DIR) / "CustomSkinLoader" / "LocalSkin" / "skins"
        local_dir.mkdir(parents=True, exist_ok=True)
        img.save(local_dir / f"{nick}.png")
        return cache

    def load_skin(self):
        nick = self.nick.get().strip() or "ol1ve_kill"
        def worker():
            path = Path(MC_DIR) / "stb_cache" / f"{nick}.png"
            path.parent.mkdir(exist_ok=True)
            try:
                r = requests.get(f"{SITE}{nick}.png", timeout=6)
                if r.status_code == 200 and len(r.content) > 100:
                    self.save_skin_bytes(r.content, nick)
            except Exception:
                pass
            self.skin3d.load(path if path.exists() else None)
        threading.Thread(target=worker, daemon=True).start()

    def download_external_skin(self):
        src = self.skin_src_combo.get()
        query = self.skin_input.get().strip()
        nick = self.nick.get().strip() or "ol1ve_kill"
        if src == "Локальный PNG":
            p = filedialog.askopenfilename(filetypes=[("PNG Skin", "*.png")])
            if not p:
                return
            try:
                cache = self.save_skin_bytes(Path(p).read_bytes(), nick)
                self.skin3d.load(cache)
                self.set_st(f"Скин загружен: {os.path.basename(p)}")
            except Exception as e:
                messagebox.showerror("Ошибка скина", str(e))
            return
        self.set_st(f"Качаю скин ({src})...")
        def worker():
            try:
                if src == "STB GitHub":
                    url = f"{SITE}{query or nick}.png"
                elif src == "Minotar (Mojang)":
                    url = f"https://minotar.net/skin/{query or nick}"
                elif src == "Ely.by":
                    url = f"https://authserver.ely.by/textures/skin/{query or nick}"
                else:
                    url = query
                if not url:
                    raise RuntimeError("Укажи ссылку или ник")
                r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code != 200 or len(r.content) < 64:
                    if src == "Ely.by":
                        r = requests.get(f"http://skinsystem.ely.by/skins/{query or nick}.png", timeout=15)
                    elif src == "Minotar (Mojang)":
                        r = requests.get(f"https://mc-heads.net/skin/{query or nick}", timeout=15)
                r.raise_for_status()
                cache = self.save_skin_bytes(r.content, nick)
                self.skin3d.load(cache)
                self.set_st(f"Скин скачан ({src})")
            except Exception as e:
                self.set_st(f"Ошибка скина: {e}")
        threading.Thread(target=worker, daemon=True).start()

    def search_mods(self):
        q, ver = self.mq.get().strip(), self.mv.get()
        if not q:
            return
        self.set_st(f"Ищу {q}...")
        def worker():
            try:
                fac = json.dumps([["project_type:mod"], ["categories:fabric"], [f"versions:{ver}"]])
                hits = requests.get("https://api.modrinth.com/v2/search", params={"query": q, "facets": fac, "limit": 10}, timeout=15).json().get("hits", [])
                self.after(0, lambda: self.show_mods(hits, ver))
            except Exception as e:
                self.set_st(f"Ошибка: {e}")
        threading.Thread(target=worker, daemon=True).start()

    def show_mods(self, hits, ver):
        for w in self.mres.winfo_children():
            w.destroy()
        for h in hits:
            r = ctk.CTkFrame(self.mres, fg_color="#0c1810")
            r.pack(fill="x", pady=3, padx=4)
            ctk.CTkLabel(r, text=h["title"], text_color="#76ff03", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=8, pady=(4, 0))
            ctk.CTkLabel(r, text=(h.get("description") or "")[:85], text_color="#9ed4ad", font=ctk.CTkFont(size=10)).pack(anchor="w", padx=8)
            slug = h.get("slug") or h["project_id"]
            ctk.CTkButton(r, text="Установить", width=90, height=26, fg_color="#1e8449", command=lambda s=slug, v=ver: self.inst_mod(s, v)).pack(anchor="e", padx=8, pady=4)

    def inst_mod(self, slug, ver):
        self.set_st(f"Ставлю {slug}...")
        def worker():
            try:
                real_ver = resolve_real_version(ver)
                minecraft_launcher_lib.install.install_minecraft_version(real_ver, MC_DIR)
                minecraft_launcher_lib.fabric.install_fabric(real_ver, MC_DIR)
                mdir = Path(MC_DIR) / "mods"
                mdir.mkdir(exist_ok=True)
                dl_mod(slug, real_ver, mdir, self.set_st)
                try:
                    dl_mod("fabric-api", real_ver, mdir)
                except Exception:
                    pass
                self.set_bar(1.0)
                self.set_st(f"Мод {slug} установлен!")
                self.after(0, self.ref_files)
            except Exception as e:
                self.set_st(f"Ошибка: {e}")
                self.set_bar(0)
        threading.Thread(target=worker, daemon=True).start()

    def pick_jar(self):
        p = filedialog.askopenfilename(filetypes=[("JAR", "*.jar")])
        if p:
            self.pulse_jar = p
            if hasattr(self, "pulse_lbl"):
                self.pulse_lbl.configure(text=os.path.basename(p))
            self.set_st(f"Pulse JAR: {os.path.basename(p)}")

    def set_st(self, t):
        self.after(0, lambda: self.status.configure(text=t))

    def set_bar(self, v):
        self.after(0, lambda: self.bar.set(max(0.0, min(1.0, v))))

    def anim(self):
        delay = 110
        try:
            if self.state() != "iconic":
                self.phase += 0.1
                if self.anim_flags.get("pulse", True) and not self.skin3d.drag:
                    w = (math.sin(self.phase) + 1) / 2
                    self.go_btn.configure(fg_color=f"#{int(20+25*w):02x}{int(90+110*w):02x}{int(45+55*w):02x}")
                self.top_cv.delete("all")
                if self.anim_flags.get("matrix", True):
                    tw = max(self.top_cv.winfo_width(), 600)
                    for i in range(28):
                        y = (self.phase * 18 + i * 15) % 34
                        self.top_cv.create_text(i * (tw / 28), y, text=random.choice("01STB#"), fill="#1e8449", font=("Consolas", 9))
                self.skin3d.render(self.sk_cv, self.anim_flags)
                delay = 30 if self.skin3d.drag else 95
        except Exception:
            pass
        try:
            self.after(delay, self.anim)
        except Exception:
            pass

    def find_java(self, real_ver):
        # 1. Официальный runtime Mojang через библиотеку
        try:
            ver_json = Path(MC_DIR) / "versions" / real_ver / f"{real_ver}.json"
            jvm_comp = None
            if ver_json.exists():
                data = json.loads(ver_json.read_text(encoding="utf-8"))
                jvm_comp = data.get("javaVersion", {}).get("component")
            if not jvm_comp:
                if str(real_ver).startswith(("1.21", "1.20.5", "1.20.6")):
                    jvm_comp = "java-runtime-delta"
                elif str(real_ver).startswith(("1.20", "1.19", "1.18")):
                    jvm_comp = "java-runtime-gamma"
                else:
                    jvm_comp = "jre-legacy"
            if jvm_comp:
                minecraft_launcher_lib.runtime.install_jvm_runtime(jvm_comp, MC_DIR)
                exe = minecraft_launcher_lib.runtime.get_executable_path(jvm_comp, MC_DIR)
                if exe and Path(exe).exists():
                    return str(exe)
        except Exception:
            pass

        # 2. PATH
        for name in ("javaw", "java"):
            exe = shutil.which(name)
            if exe and Path(exe).exists():
                return exe

        # 3. Стандартные папки Windows и папка runtime
        roots = [
            Path(MC_DIR) / "runtime",
            Path("C:/Program Files/Eclipse Adoptium"),
            Path("C:/Program Files/Java"),
            Path("C:/Program Files/Microsoft"),
            Path("C:/Program Files/Zulu"),
            Path("C:/Program Files/Amazon Corretto"),
            Path("C:/Program Files/BellSoft"),
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Eclipse Adoptium",
        ]
        for root in roots:
            if root and root.exists():
                for exe_name in ("javaw.exe", "java.exe"):
                    found = list(root.rglob(exe_name))
                    if found:
                        return str(found[0])
        return None

    def launch(self, ver=None, mode=None):
        nick = self.nick.get().strip() or "ol1ve_kill"
        ram = int(self.ram_slider.get() or 4)
        cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
        client_name = self.cl_combo.get() if hasattr(self, "cl_combo") else "STB Client (меню Right Shift)"
        if not ver:
            if cur == "clients":
                ver, mode = self.cl_ver.get(), "client"
                client_name = self.cl_combo.get()
            elif cur == "april":
                ver, mode = APRIL[1], "april"
            else:
                ver = self.rel_combo.get()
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

if __name__ == "__main__":
    App().mainloop()
