class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SANTA BARBARA #STB")
        self.geometry("980x650")
        self.configure(fg_color="#050806")
        self.resizable(False, False)
        self.phase = 0
        self.pulse_jar = None
        self.cheat_unlocked = False
        self.skin3d = Skin3D()
        self.anim_flags = {"matrix": True, "pulse": True, "spin": True, "particles": True, "glow": True, "scan": True}

        self.profile = self.load_profile()
        self.coins = int(self.profile.get("coins", 20000))
        self.owned = set(self.profile.get("owned", ["Рамка Неон #STB"]))
        self.equipped = self.profile.get("equipped", "")
        self.skin3d.cosmetic = self.equipped

        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ru.stb.santabarbara")
        except Exception:
            pass
        if LOGO.exists():
            try:
                self._ic = ImageTk.PhotoImage(Image.open(LOGO).resize((64, 64)))
                self.iconphoto(True, self._ic)
            except Exception:
                pass
        if ICON.exists():
            try:
                self.iconbitmap(str(ICON))
            except Exception:
                pass

        self.side = ctk.CTkFrame(self, width=230, fg_color="#080e0a", corner_radius=0)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        hdr = ctk.CTkFrame(self.side, fg_color="transparent")
        hdr.pack(pady=10, padx=12, fill="x")
        if LOGO.exists():
            im = Image.open(LOGO).resize((52, 52))
            self.limg = ctk.CTkImage(light_image=im, dark_image=im, size=(52, 52))
            ctk.CTkLabel(hdr, image=self.limg, text="").pack(side="left", padx=(0, 8))
        ctk.CTkLabel(hdr, text="SANTA\nBARBARA #STB", font=ctk.CTkFont(family="Consolas", size=13, weight="bold"), text_color="#2ecc71", justify="left").pack(side="left")

        box = ctk.CTkFrame(self.side, fg_color="#0c140e", border_color="#184d2c", border_width=1)
        box.pack(padx=10, pady=3, fill="x")
        ctk.CTkLabel(box, text="НИК:", text_color="#6b8f77").pack(anchor="w", padx=8, pady=(3, 0))
        self.nick = ctk.CTkEntry(box, fg_color="#050a06", border_color="#1e8449")
        self.nick.insert(0, "ol1ve_kill")
        self.nick.pack(padx=8, pady=2, fill="x")
        self.ram_lbl = ctk.CTkLabel(box, text="ОЗУ: 4 ГБ", text_color="#76ff03", font=ctk.CTkFont(weight="bold"))
        self.ram_lbl.pack(anchor="w", padx=8)
        self.ram_slider = ctk.CTkSlider(box, from_=1, to=12, number_of_steps=11, progress_color="#2ecc71", button_color="#76ff03", command=lambda v: self.ram_lbl.configure(text=f"ОЗУ: {int(v)} ГБ"))
        self.ram_slider.set(4)
        self.ram_slider.pack(padx=8, pady=(2, 6), fill="x")

        self.skin_on = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.side, text="Скины STB", variable=self.skin_on, text_color="#9ed4ad").pack(padx=14, pady=2, anchor="w")

        self.nav = {}
        nav_list = [
            ("main", "▶ ГЛАВНАЯ"),
            ("clients", "⚡ КЛИЕНТЫ"),
            ("mods", "📦 МОДЫ"),
            ("files", "📁 ФАЙЛЫ"),
            ("shop", "🛒 МАГАЗИН"),
            ("cosmetics", "✨ КОСМЕТИКА"),
            ("anims", "🎬 АНИМАЦИИ"),
            ("promo", "🔑 ПРОМО"),
            ("april", "☠ 1 АПРЕЛЯ"),
        ]
        for k, t in nav_list:
            b = ctk.CTkButton(self.side, text=t, anchor="w", height=28, fg_color="transparent", hover_color="#102417", text_color="#b8d8c2", font=ctk.CTkFont(size=11, weight="bold"), command=lambda x=k: self.go(x))
            b.pack(padx=10, pady=1, fill="x")
            self.nav[k] = b

        self.right = ctk.CTkFrame(self, fg_color="transparent")
        self.right.pack(side="left", fill="both", expand=True)
        self.top_cv = tk.Canvas(self.right, height=34, bg="#040a06", highlightthickness=0)
        self.top_cv.pack(fill="x")
        self.title_lbl = ctk.CTkLabel(self.right, text="ГЛАВНАЯ", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color="#2ecc71")
        self.title_lbl.pack(anchor="w", padx=16, pady=3)

        self.body = ctk.CTkFrame(self.right, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=14)
        self.pages = {}
        self.build_main()
        self.build_clients()
        self.build_mods()
        self.build_files()
        self.build_shop()
        self.build_cosmetics()
        self.build_anims()
        self.build_promo()
        self.build_april()

        foot = ctk.CTkFrame(self.right, height=70, fg_color="#07100a")
        foot.pack(fill="x", side="bottom")
        foot.pack_propagate(False)
        lf = ctk.CTkFrame(foot, fg_color="transparent")
        lf.pack(side="left", fill="both", expand=True, padx=14, pady=8)
        self.status = ctk.CTkLabel(lf, text="Готов", font=ctk.CTkFont(family="Consolas", size=11), text_color="#9ed4ad")
        self.status.pack(anchor="w")
        self.bar = ctk.CTkProgressBar(lf, progress_color="#2ecc71", fg_color="#122418")
        self.bar.pack(fill="x", pady=(6, 0))
        self.bar.set(0)
        self.go_btn = ctk.CTkButton(foot, text="🚀 ЗАПУСТИТЬ", width=220, height=46, fg_color="#145a32", border_color="#2ecc71", border_width=2, font=ctk.CTkFont(size=13, weight="bold"), command=self.launch)
        self.go_btn.pack(side="right", padx=14, pady=12)

        self.go("main")
        self.sk_cv.bind("<Button-1>", lambda e: (setattr(self.skin3d, "last", (e.x, e.y)), setattr(self.skin3d, "drag", True)))
        self.sk_cv.bind("<B1-Motion>", self.drag_skin)
        self.sk_cv.bind("<ButtonRelease-1>", lambda e: setattr(self.skin3d, "drag", False))
        self.load_skin()
        self.anim()

    def drag_skin(self, e):
        dx = e.x - self.skin3d.last[0]
        dy = e.y - self.skin3d.last[1]
        self.skin3d.yaw += dx * 0.035
        self.skin3d.pitch = max(-0.85, min(0.85, self.skin3d.pitch + dy * 0.025))
        self.skin3d.last = (e.x, e.y)

    def on_client_change(self, val=None):
        name = val or self.cl_combo.get()
        short = "STB CLIENT"
        if "Pojavly" in name:
            short = "POJAVLY OPTIMIZE"
        elif "Meteor" in name:
            short = "METEOR CLIENT"
        elif "Pulse" in name:
            short = "PULSE VISUALS"
        if hasattr(self, "cl_active_lbl"):
            self.cl_active_lbl.configure(text=f"Выбранный клиент: {short}")
        if hasattr(self, "go_btn"):
            self.go_btn.configure(text=f"🚀 ЗАПУСТИТЬ: {short}")

    def update_launch_btn(self):
        cur = next((k for k, p in self.pages.items() if p.winfo_ismapped()), "main")
        if cur == "clients":
            self.on_client_change(self.cl_combo.get())
        elif cur == "main":
            short = "STB CLIENT" if self.cheat_unlocked else "POJAVLY OPTIMIZE"
            self.go_btn.configure(text=f"🚀 ЗАПУСТИТЬ: {short}")
        elif cur == "april":
            self.go_btn.configure(text="🚀 ЗАПУСТИТЬ 1 АПРЕЛЯ")
        else:
            self.go_btn.configure(text="🚀 ЗАПУСТИТЬ MINECRAFT")

    def build_main(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages["main"] = p
        l = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        l.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(l, text="3D СКИН (КРУТИ МЫШКОЙ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(pady=(6, 0))
        self.sk_cv = tk.Canvas(l, width=170, height=215, bg="#040805", highlightthickness=1, highlightbackground="#1e8449")
        self.sk_cv.pack(pady=2)

        ctk.CTkLabel(l, text="Источник скина:", text_color="#6b8f77", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(4, 0))
        self.skin_src_combo = ctk.CTkComboBox(l, values=["STB GitHub", "Minotar (Mojang)", "Ely.by", "Прямая ссылка (URL)", "Локальный PNG"], height=26, fg_color="#050a06", border_color="#1e8449")
        self.skin_src_combo.set("STB GitHub")
        self.skin_src_combo.pack(padx=12, pady=2, fill="x")
        self.skin_input = ctk.CTkEntry(l, placeholder_text="Ник или URL к .png...", height=26, fg_color="#050a06", border_color="#1e8449")
        self.skin_input.pack(padx=12, pady=2, fill="x")
        row_sk = ctk.CTkFrame(l, fg_color="transparent")
        row_sk.pack(padx=12, pady=4, fill="x")
        ctk.CTkButton(row_sk, text="📥 Скачать скин", height=26, fg_color="#1e8449", hover_color="#2ecc71", command=self.download_external_skin).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(row_sk, text="🔄", width=38, height=26, fg_color="#102a18", command=self.load_skin).pack(side="left")

        r = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        r.pack(side="left", fill="both", expand=True, padx=(6, 0))
        ctk.CTkLabel(r, text="БЫСТРЫЙ ЗАПУСК (ПИРАТКА)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=10)
        ctk.CTkLabel(r, text="Версия Minecraft:", text_color="#9ed4ad").pack(anchor="w", padx=14)
        vers = self.get_vers()
        self.rel_combo = ctk.CTkComboBox(r, values=vers, fg_color="#050a06", border_color="#1e8449")
        self.rel_combo.set(vers[0] if vers else "1.21.4")
        self.rel_combo.pack(padx=14, pady=6, fill="x")
        self.opt_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(r, text="Оптимизация (Fabric + Sodium/Lithium)", variable=self.opt_var, text_color="#9ed4ad").pack(anchor="w", padx=14, pady=6)
        ctk.CTkLabel(r, text="Скины можно качать прямо отсюда:\n• Minotar / Mojang — лицензионные ники\n• Ely.by — бесплатные скины\n• URL — прямая ссылка на PNG 64×64\n• Локальный PNG — файл с ПК\n\nСпираль частиц — 4 скрещённых спирали (крест).", text_color="#6b8f77", justify="left").pack(anchor="w", padx=14, pady=10)

    def build_clients(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        self.pages["clients"] = p
        ctk.CTkLabel(p, text="КЛИЕНТЫ (RIGHT SHIFT В ИГРЕ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=10)
        self.cl_combo = ctk.CTkComboBox(
            p,
            values=[
                "STB Client (меню Right Shift)",
                "Pojavly Optimize (Sodium + Lithium)",
                "Meteor Client (Fabric)",
                "Pulse Visuals (JAR вручную)"
            ],
            fg_color="#050a06", border_color="#1e8449", command=self.on_client_change
        )
        self.cl_combo.set("STB Client (меню Right Shift)")
        self.cl_combo.pack(padx=14, pady=6, fill="x")
        self.cl_active_lbl = ctk.CTkLabel(p, text="Выбранный клиент: STB CLIENT", text_color="#76ff03", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"))
        self.cl_active_lbl.pack(anchor="w", padx=14, pady=4)

        ctk.CTkLabel(p, text="Версия Minecraft под клиент:", text_color="#9ed4ad").pack(anchor="w", padx=14, pady=(4, 0))
        vers = [v for v in self.get_vers() if v.startswith(("1.21", "1.19.4", "1.20"))] or self.get_vers()
        self.cl_ver = ctk.CTkComboBox(p, values=vers, fg_color="#050a06", border_color="#1e8449")
        self.cl_ver.set("1.21.4" if "1.21.4" in vers else vers[0])
        self.cl_ver.pack(padx=14, pady=6, fill="x")
        row_p = ctk.CTkFrame(p, fg_color="transparent")
        row_p.pack(padx=14, pady=6, fill="x")
        ctk.CTkButton(row_p, text="Выбрать JAR Pulse Visuals...", fg_color="#102a18", command=self.pick_jar).pack(side="left")
        self.pulse_lbl = ctk.CTkLabel(row_p, text="JAR не выбран", text_color="#6b8f77", font=ctk.CTkFont(size=11))
        self.pulse_lbl.pack(side="left", padx=10)
        ctk.CTkLabel(p, text="При выборе клиента меняется кнопка ЗАПУСК внизу.\n• STB Client — ставит stb-client + оптимизацию\n• Pojavly — Sodium/Lithium/FerriteCore/ImmediatelyFast\n• Meteor — качает Meteor Client + Fabric API\n• Pulse Visuals — копирует выбранный JAR", text_color="#6b8f77", justify="left").pack(anchor="w", padx=14, pady=6)

    def build_mods(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages["mods"] = p
        top = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        top.pack(fill="x", pady=(0, 8))
        self.mq = ctk.CTkEntry(top, placeholder_text="Мод (sodium, iris, create...)", fg_color="#050a06", border_color="#1e8449")
        self.mq.pack(side="left", fill="x", expand=True, padx=10, pady=10)
        self.mv = ctk.CTkComboBox(top, values=self.get_vers()[:15], width=105, fg_color="#050a06")
        self.mv.pack(side="left", padx=6)
        ctk.CTkButton(top, text="🔍 Найти", width=90, fg_color="#1e8449", command=self.search_mods).pack(side="left", padx=10)
        self.mres = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1)
        self.mres.pack(fill="both", expand=True)

    def build_files(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages["files"] = p
        top = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        top.pack(fill="x", pady=(0, 8))
        for txt, sub in [("📂 .minecraft", ""), ("🧩 mods", "mods"), ("🗂 versions", "versions"), ("👕 LocalSkin", "CustomSkinLoader/LocalSkin/skins")]:
            ctk.CTkButton(top, text=txt, height=30, fg_color="#102a18", command=lambda s=sub: self.open_folder(s)).pack(side="left", padx=6, pady=8)
        ctk.CTkButton(top, text="🔄 Обновить", height=30, fg_color="#1e8449", command=self.ref_files).pack(side="right", padx=8)
        cols = ctk.CTkFrame(p, fg_color="transparent")
        cols.pack(fill="both", expand=True)
        self.vlist = ctk.CTkScrollableFrame(cols, fg_color="#08100a", border_color="#143d23", border_width=1)
        self.vlist.pack(side="left", fill="both", expand=True, padx=(0, 4))
        self.mlist = ctk.CTkScrollableFrame(cols, fg_color="#08100a", border_color="#143d23", border_width=1)
        self.mlist.pack(side="left", fill="both", expand=True, padx=(4, 0))
        self.ref_files()

    def build_shop(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        self.pages["shop"] = p
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=10)
        ctk.CTkLabel(top, text="🛒 МАГАЗИН SANTA BARBARA #STB", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", size=14, weight="bold")).pack(side="left")
        self.coins_lbl = ctk.CTkLabel(top, text=f"💰 STB Coins: {self.coins}", text_color="#76ff03", font=ctk.CTkFont(weight="bold"))
        self.coins_lbl.pack(side="right")
        ctk.CTkButton(top, text="+5000 бонус", width=100, height=26, fg_color="#145a32", command=self.bonus_coins).pack(side="right", padx=8)
        sc = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1)
        sc.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.shop_scroll = sc
        self.ref_shop()

    def build_cosmetics(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages["cosmetics"] = p
        ctk.CTkLabel(p, text="✨ КОСМЕТИКА (ДОСТУПНЫЕ АКСЕССУАРЫ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", size=13, weight="bold")).pack(anchor="w", padx=4, pady=(4, 6))
        self.cos_scroll = ctk.CTkScrollableFrame(p, fg_color="#08100a", border_color="#143d23", border_width=1)
        self.cos_scroll.pack(fill="both", expand=True)
        self.ref_cosmetics()

    def build_anims(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        self.pages["anims"] = p
        ctk.CTkLabel(p, text="🎬 АНИМАЦИИ ЛАУНЧЕРА (ВКЛ / ВЫКЛ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", size=13, weight="bold")).pack(anchor="w", padx=14, pady=12)
        rows = [
            ("matrix", "Матрица в верхней шапке"),
            ("pulse", "Пульсация кнопки ЗАПУСК"),
            ("spin", "Автовращение 3D-скина"),
            ("particles", "Спираль частиц-крестиков (на крест)"),
            ("glow", "Зелёное свечение фона"),
            ("scan", "Сканлайн по 3D-модели"),
        ]
        for key, label in rows:
            row = ctk.CTkFrame(p, fg_color="#0c1810", corner_radius=8)
            row.pack(fill="x", padx=14, pady=5)
            ctk.CTkLabel(row, text=label, text_color="#c8f5d4", font=ctk.CTkFont(size=12)).pack(side="left", padx=12, pady=10)
            var = ctk.BooleanVar(value=self.anim_flags[key])
            sw = ctk.CTkSwitch(row, text="", variable=var, progress_color="#2ecc71", command=lambda k=key, v=var: self.toggle_anim(k, v))
            sw.pack(side="right", padx=12)

    def build_promo(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        self.pages["promo"] = p
        ctk.CTkLabel(p, text="ПРОМО-КОД STB (ОТКРЫВАЕТ БОЕВЫЕ МОДУЛИ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=6)
        self.promo_entry = ctk.CTkEntry(row, placeholder_text="Введи код...", fg_color="#050a06", border_color="#1e8449")
        self.promo_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(row, text="Активировать", fg_color="#1e8449", command=self.check_promo).pack(side="left")
        self.promo_lbl = ctk.CTkLabel(p, text="Статус: ЗАБЛОКИРОВАНО", text_color="#a93226", font=ctk.CTkFont(family="Consolas", size=13, weight="bold"))
        self.promo_lbl.pack(anchor="w", padx=14, pady=10)
        self.cheat_box = ctk.CTkFrame(p, fg_color="#08120a", border_color="#2ecc71", border_width=1)
        ctk.CTkLabel(self.cheat_box, text="🔥 МОДУЛИ STB COMBAT / VISUALS:\n• Aimbot — плавное наведение\n• KillAura — авто-удары 3.5 блока\n• AutoTotem — авто-тотем\n• ESP / Tracers / Fullbright / HUD\n\nМеню в игре: ПРАВЫЙ SHIFT", text_color="#76ff03", justify="left", font=ctk.CTkFont(family="Consolas", size=11)).pack(padx=12, pady=10)
