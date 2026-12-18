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
            self.promo_lbl.configure(text="Статус: ✅ ПРОМО «ЧИТ» АКТИВИРОВАН", text_color="#76ff03")
            self.cheat_box.pack(fill="x", padx=14, pady=8)
            self.save_stb_config()
            self.set_st("Промокод «чит» принят! Aimbot/KillAura/AutoTotem разблокированы.")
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
            "fullbright": True
        }
        (cfg_dir / "stb_client.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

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
        titles = {"main": "ГЛАВНАЯ / 3D СКИН", "clients": "КЛИЕНТЫ", "mods": "МОДЫ (MODRINTH)", "files": "ФАЙЛЫ", "promo": "ПРОМО-КОД", "april": "1 АПРЕЛЯ"}
        self.title_lbl.configure(text=titles[key])
        for k, b in self.nav.items():
            b.configure(fg_color="#143d23" if k == key else "transparent", text_color="#fff" if k == key else "#b8d8c2")
        for k, pg in self.pages.items():
            pg.pack(fill="both", expand=True) if k == key else pg.pack_forget()
        if key == "files":
            self.ref_files()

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
                data = Path(p).read_bytes()
                cache = self.save_skin_bytes(data, nick)
                self.skin3d.load(cache)
                self.set_st(f"Скин загружен из файла: {os.path.basename(p)}")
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
                self.set_st(f"Скин успешно скачан ({src})")
            except Exception as e:
                self.set_st(f"Ошибка скачивания скина: {e}")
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
            self.set_st(f"Pulse: {os.path.basename(p)}")

    def set_st(self, t):
        self.after(0, lambda: self.status.configure(text=t))

    def set_bar(self, v):
        self.after(0, lambda: self.bar.set(max(0.0, min(1.0, v))))

    def anim(self):
        try:
            self.phase += 0.1
            w = (math.sin(self.phase) + 1) / 2
            self.go_btn.configure(fg_color=f"#{int(20+25*w):02x}{int(90+110*w):02x}{int(45+55*w):02x}")
            self.top_cv.delete("all")
            tw = max(self.top_cv.winfo_width(), 600)
            for i in range(42):
                y = (self.phase * 22 + i * 15) % 38
                self.top_cv.create_text(i * (tw / 42), y, text=random.choice("01STB#"), fill="#1e8449", font=("Consolas", 9))
            self.skin3d.render(self.sk_cv)
        except Exception:
            pass
        try:
            self.after(38, self.anim)
        except Exception:
            pass

    def launch(self, ver=None, mode=None):
        nick = self.nick.get().strip() or "ol1ve_kill"
        ram = int(self.ram_slider.get() or 4)
        cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
        client_name = self.cl_combo.get()
        if not ver:
            if cur == "clients":
                ver, mode = self.cl_ver.get(), "client"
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
            self.set_st(f"Качаю Minecraft {real_ver}...")
            self.set_bar(0.2)
            minecraft_launcher_lib.install.install_minecraft_version(real_ver, MC_DIR)
            lv = real_ver

            if mode == "client":
                self.set_st("Ставлю Fabric...")
                self.set_bar(0.4)
                lv = minecraft_launcher_lib.fabric.install_fabric(real_ver, MC_DIR)
                mdir = Path(MC_DIR) / "mods"
                mdir.mkdir(exist_ok=True)

                if "Meteor" in client_name:
                    self.set_st("Качаю Meteor Client...")
                    dl_meteor(mdir, self.set_st)
                    try:
                        dl_mod("fabric-api", real_ver, mdir)
                    except Exception:
                        pass
                elif "Pulse" in client_name:
                    if not self.pulse_jar or not os.path.exists(self.pulse_jar):
                        raise RuntimeError("Выбери JAR Pulse Visuals во вкладке КЛИЕНТЫ!")
                    self.set_st("Копирую Pulse Visuals...")
                    shutil.copy(self.pulse_jar, mdir / os.path.basename(self.pulse_jar))
                    try:
                        dl_mod("fabric-api", real_ver, mdir)
                    except Exception:
                        pass
                elif "Pojavly" in client_name:
                    for m in OPT_MODS:
                        self.set_st(f"Качаю {m}...")
                        dl_mod(m, real_ver, mdir, self.set_st)
                else:
                    # STB Client + оптимизация
                    install_stb_client(real_ver, mdir, self.set_st)
                    for m in OPT_MODS:
                        self.set_st(f"Качаю {m}...")
                        dl_mod(m, real_ver, mdir, self.set_st)

            if self.skin_on.get() and mode != "april":
                self.set_st("Настраиваю скины (LocalSkin + GitHub)...")
                self.set_bar(0.75)
                install_skins(nick)

            if self.cheat_unlocked or mode == "client":
                self.save_stb_config()

            opt = minecraft_launcher_lib.utils.generate_test_options()
            opt.update({
                "username": nick,
                "uuid": offline_uuid(nick),
                "token": "0",
                "jvmArguments": [f"-Xmx{ram}G", f"-Xms{max(1, ram//2)}G", "-XX:+UseG1GC", "-Dfile.encoding=UTF-8"]
            })
            self.set_st("Запускаю...")
            self.set_bar(0.95)
            subprocess.Popen(minecraft_launcher_lib.command.get_minecraft_command(lv, MC_DIR, opt))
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
