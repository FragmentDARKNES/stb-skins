class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SANTA BARBARA #STB")
        self.geometry("960x640")
        self.configure(fg_color="#050806")
        self.resizable(False, False)
        self.phase = 0
        self.pulse_jar = None
        self.cheat_unlocked = False
        self.skin3d = Skin3D()
        if LOGO.exists():
            try:
                self._ic = ImageTk.PhotoImage(Image.open(LOGO).resize((64, 64)))
                self.iconphoto(True, self._ic)
            except Exception:
                pass

        self.side = ctk.CTkFrame(self, width=230, fg_color="#080e0a", corner_radius=0)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        hdr = ctk.CTkFrame(self.side, fg_color="transparent")
        hdr.pack(pady=12, padx=12, fill="x")
        if LOGO.exists():
            im = Image.open(LOGO).resize((58, 58))
            self.limg = ctk.CTkImage(light_image=im, dark_image=im, size=(58, 58))
            ctk.CTkLabel(hdr, image=self.limg, text="").pack(side="left", padx=(0, 8))
        ctk.CTkLabel(hdr, text="SANTA\nBARBARA #STB", font=ctk.CTkFont(family="Consolas", size=13, weight="bold"), text_color="#2ecc71", justify="left").pack(side="left")

        box = ctk.CTkFrame(self.side, fg_color="#0c140e", border_color="#184d2c", border_width=1)
        box.pack(padx=10, pady=4, fill="x")
        ctk.CTkLabel(box, text="НИК:", text_color="#6b8f77").pack(anchor="w", padx=8, pady=(4, 0))
        self.nick = ctk.CTkEntry(box, fg_color="#050a06", border_color="#1e8449")
        self.nick.insert(0, "ol1ve_kill")
        self.nick.pack(padx=8, pady=3, fill="x")
        self.ram_lbl = ctk.CTkLabel(box, text="ОЗУ: 4 ГБ", text_color="#76ff03", font=ctk.CTkFont(weight="bold"))
        self.ram_lbl.pack(anchor="w", padx=8)
        self.ram_slider = ctk.CTkSlider(box, from_=1, to=12, number_of_steps=11, progress_color="#2ecc71", button_color="#76ff03", command=lambda v: self.ram_lbl.configure(text=f"ОЗУ: {int(v)} ГБ"))
        self.ram_slider.set(4)
        self.ram_slider.pack(padx=8, pady=(2, 8), fill="x")

        self.skin_on = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.side, text="Скины STB (в игре)", variable=self.skin_on, text_color="#9ed4ad").pack(padx=14, pady=4, anchor="w")

        self.nav = {}
        for k, t in [("main", "▶ ГЛАВНАЯ"), ("clients", "⚡ КЛИЕНТЫ"), ("mods", "📦 МОДЫ"), ("files", "📁 ФАЙЛЫ"), ("promo", "🔑 ПРОМО"), ("april", "☠ 1 АПРЕЛЯ")]:
            b = ctk.CTkButton(self.side, text=t, anchor="w", height=34, fg_color="transparent", hover_color="#102417", text_color="#b8d8c2", command=lambda x=k: self.go(x))
            b.pack(padx=10, pady=2, fill="x")
            self.nav[k] = b

        self.right = ctk.CTkFrame(self, fg_color="transparent")
        self.right.pack(side="left", fill="both", expand=True)
        self.top_cv = tk.Canvas(self.right, height=38, bg="#040a06", highlightthickness=0)
        self.top_cv.pack(fill="x")
        self.title_lbl = ctk.CTkLabel(self.right, text="ГЛАВНАЯ", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color="#2ecc71")
        self.title_lbl.pack(anchor="w", padx=16, pady=4)

        self.body = ctk.CTkFrame(self.right, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=14)
        self.pages = {}
        self.build_main()
        self.build_clients()
        self.build_mods()
        self.build_files()
        self.build_promo()
        self.build_april()

        foot = ctk.CTkFrame(self.right, height=74, fg_color="#07100a")
        foot.pack(fill="x", side="bottom")
        foot.pack_propagate(False)
        lf = ctk.CTkFrame(foot, fg_color="transparent")
        lf.pack(side="left", fill="both", expand=True, padx=14, pady=8)
        self.status = ctk.CTkLabel(lf, text="Готов", font=ctk.CTkFont(family="Consolas", size=11), text_color="#9ed4ad")
        self.status.pack(anchor="w")
        self.bar = ctk.CTkProgressBar(lf, progress_color="#2ecc71", fg_color="#122418")
        self.bar.pack(fill="x", pady=(8, 0))
        self.bar.set(0)
        self.go_btn = ctk.CTkButton(foot, text="🚀 ЗАПУСТИТЬ", width=190, height=46, fg_color="#145a32", border_color="#2ecc71", border_width=2, font=ctk.CTkFont(size=14, weight="bold"), command=self.launch)
        self.go_btn.pack(side="right", padx=14, pady=14)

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

    def build_main(self):
        p = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages["main"] = p

        l = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        l.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(l, text="3D СКИН (КРУТИ МЫШКОЙ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(pady=(8, 2))
        self.sk_cv = tk.Canvas(l, width=170, height=215, bg="#040805", highlightthickness=1, highlightbackground="#1e8449")
        self.sk_cv.pack(pady=2)

        ctk.CTkLabel(l, text="Источник скина:", text_color="#6b8f77", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(6, 0))
        self.skin_src_combo = ctk.CTkComboBox(
            l,
            values=["STB GitHub", "Minotar (Mojang)", "Ely.by", "Прямая ссылка (URL)", "Локальный PNG"],
            height=28, fg_color="#050a06", border_color="#1e8449"
        )
        self.skin_src_combo.set("STB GitHub")
        self.skin_src_combo.pack(padx=12, pady=2, fill="x")

        self.skin_input = ctk.CTkEntry(l, placeholder_text="Ник или URL к .png...", height=28, fg_color="#050a06", border_color="#1e8449")
        self.skin_input.pack(padx=12, pady=2, fill="x")

        row_sk = ctk.CTkFrame(l, fg_color="transparent")
        row_sk.pack(padx=12, pady=4, fill="x")
        ctk.CTkButton(row_sk, text="📥 Скачать скин", height=26, fg_color="#1e8449", hover_color="#2ecc71", command=self.download_external_skin).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(row_sk, text="🔄", width=38, height=26, fg_color="#102a18", command=self.load_skin).pack(side="left")

        r = ctk.CTkFrame(p, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        r.pack(side="left", fill="both", expand=True, padx=(6, 0))
        ctk.CTkLabel(r, text="БЫСТРЫЙ ЗАПУСК (ПИРАТКА)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        ctk.CTkLabel(r, text="Версия Minecraft:", text_color="#9ed4ad").pack(anchor="w", padx=14)
        vers = self.get_vers()
        self.rel_combo = ctk.CTkComboBox(r, values=vers, fg_color="#050a06", border_color="#1e8449")
        self.rel_combo.set(vers[0] if vers else "1.21.4")
        self.rel_combo.pack(padx=14, pady=6, fill="x")
        self.opt_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(r, text="Оптимизация (Fabric + Sodium/Lithium)", variable=self.opt_var, text_color="#9ed4ad").pack(anchor="w", padx=14, pady=8)
        ctk.CTkLabel(r, text="Скины можно качать прямо отсюда:\n• Minotar / Mojang — для лицензионных ников\n• Ely.by — бесплатные скины\n• URL — прямая ссылка на PNG 64×64\n• Локальный PNG — файл с ПК\n\nПри запуске скин копируется в LocalSkin и CustomSkinLoader.", text_color="#6b8f77", justify="left").pack(anchor="w", padx=14, pady=14)

    def build_clients(self):
        p = ctk.CTkFrame(self.body, fg_color="#0a120c", border_color="#184d2c", border_width=1)
        self.pages["clients"] = p
        ctk.CTkLabel(p, text="КЛИЕНТЫ И STB CLIENT (RIGHT SHIFT В ИГРЕ)", text_color="#2ecc71", font=ctk.CTkFont(family="Consolas", weight="bold")).pack(anchor="w", padx=14, pady=12)
        self.cl_combo = ctk.CTkComboBox(
            p,
            values=[
                "STB Client (меню Right Shift)",
                "Pojavly Optimize (Sodium + Lithium)",
                "Meteor Client (Fabric)",
                "Pulse Visuals (JAR вручную)"
            ],
            fg_color="#050a06", border_color="#1e8449"
        )
        self.cl_combo.pack(padx=14, pady=6, fill="x")
        ctk.CTkLabel(p, text="Версия Minecraft под клиент:", text_color="#9ed4ad").pack(anchor="w", padx=14, pady=(6, 0))
        vers = [v for v in self.get_vers() if v.startswith(("1.21", "1.19.4", "1.20"))] or self.get_vers()
        self.cl_ver = ctk.CTkComboBox(p, values=vers, fg_color="#050a06", border_color="#1e8449")
        self.cl_ver.set("1.21.4" if "1.21.4" in vers else vers[0])
        self.cl_ver.pack(padx=14, pady=6, fill="x")
        ctk.CTkButton(p, text="Выбрать JAR Pulse Visuals...", fg_color="#102a18", command=self.pick_jar).pack(padx=14, pady=8, anchor="w")
        ctk.CTkLabel(p, text="STB Client идёт для 1.21.4 (сборка 1.21.11) и 1.19.4.\nPojavly Optimize ставит Sodium, Lithium, FerriteCore, ImmediatelyFast.\nMeteor Client качает свежий JAR с GitHub.\nPulse Visuals копируется из выбранного вручную JAR.", text_color="#6b8f77", justify="left").pack(anchor="w", padx=14, pady=8)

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
        ctk.CTkLabel(self.cheat_box, text="🔥 МОДУЛИ STB COMBAT / VISUALS:\n• Aimbot — плавное наведение на цель\n• KillAura — авто-удары в радиусе 3.5 блока\n• AutoTotem — авто-замена тотема в левой руке\n• ESP / Tracers / Fullbright / HUD\n\nМеню в игре: ПРАВЫЙ SHIFT (стиль STB)", text_color="#76ff03", justify="left", font=ctk.CTkFont(family="Consolas", size=11)).pack(padx=12, pady=10)
