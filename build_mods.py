import os
import pathlib
import subprocess

TARGETS = [
    {
        "target": "1.19.4",
        "mc": "1.19.4",
        "yarn": "1.19.4+build.2",
        "loader": "0.14.24",
        "api": "0.87.2+1.19.4",
        "java": "17",
        "loom": "1.6-SNAPSHOT",
        "mc_dep": "~1.19.4",
        "java_home_env": "JAVA_HOME_17_X64",
    },
    {
        "target": "1.21.11",
        "mc": "1.21.4",
        "yarn": "1.21.4+build.8",
        "loader": "0.16.10",
        "api": "0.119.2+1.21.4",
        "java": "21",
        "loom": "1.9.2",
        "mc_dep": ">=1.21 <1.22",
        "java_home_env": "JAVA_HOME_21_X64",
    },
]

for cfg in TARGETS:
    target = cfg["target"]
    print(f"\n[STB] ===== Building {target} (MC {cfg['mc']}, Loom {cfg['loom']}) =====")

    env = os.environ.copy()
    java_home = os.environ.get(cfg["java_home_env"])
    if java_home:
        env["JAVA_HOME"] = java_home
        env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")
        print(f"[STB] Using JAVA_HOME={java_home}")
    else:
        print(f"[STB] WARNING: {cfg['java_home_env']} not set, using default Java")

    root = pathlib.Path(f"mod_{target}")
    src = root / "src/main/java/ru/stb/client"
    res = root / "src/main/resources"
    src.mkdir(parents=True, exist_ok=True)
    res.mkdir(parents=True, exist_ok=True)

    (root / "settings.gradle").write_text(
        "pluginManagement {\n"
        "    repositories {\n"
        "        maven { url = 'https://maven.fabricmc.net/' }\n"
        "        gradlePluginPortal()\n"
        "    }\n"
        "}\n"
        f"rootProject.name = 'stb-client-{target}'\n",
        encoding="utf-8",
    )

    (root / "gradle.properties").write_text(
        "org.gradle.jvmargs=-Xmx2G\norg.gradle.daemon=false\n",
        encoding="utf-8",
    )

    (root / "build.gradle").write_text(
        f"""plugins {{
    id 'fabric-loom' version '{cfg["loom"]}'
    id 'maven-publish'
}}
version = '1.0.0'
group = 'ru.stb'
base {{ archivesName = 'stb-client-{target}' }}
repositories {{
    mavenCentral()
    maven {{ url = 'https://maven.fabricmc.net/' }}
}}
dependencies {{
    minecraft "com.mojang:minecraft:{cfg["mc"]}"
    mappings "net.fabricmc:yarn:{cfg["yarn"]}:v2"
    modImplementation "net.fabricmc:fabric-loader:{cfg["loader"]}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:{cfg["api"]}"
}}
java {{
    sourceCompatibility = JavaVersion.VERSION_{cfg["java"]}
    targetCompatibility = JavaVersion.VERSION_{cfg["java"]}
}}
""",
        encoding="utf-8",
    )

    (res / "fabric.mod.json").write_text(
        f"""{{
  "schemaVersion": 1,
  "id": "stbclient",
  "version": "1.0.0",
  "name": "STB Client",
  "environment": "client",
  "entrypoints": {{ "client": ["ru.stb.client.StbClientMod"] }},
  "depends": {{
    "fabricloader": ">={cfg["loader"]}",
    "minecraft": "{cfg["mc_dep"]}",
    "fabric-api": "*"
  }}
}}""",
        encoding="utf-8",
    )

    (src / "StbClientMod.java").write_text("""package ru.stb.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

public class StbClientMod implements ClientModInitializer {
    public static KeyBinding openMenu;
    public static boolean aimbot = true;
    public static boolean killaura = true;
    public static boolean autototem = true;
    public static boolean fullbright = true;

    @Override
    public void onInitializeClient() {
        openMenu = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.stb.menu", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, "category.stb"
        ));
        StbConfig.load();

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (openMenu.wasPressed() && client.currentScreen == null) {
                client.setScreen(new StbMenuScreen());
            }
            if (client.player == null || client.world == null) return;
            if (fullbright) {
                try {
                    Object opt = client.options.getClass().getMethod("getGamma").invoke(client.options);
                    opt.getClass().getMethod("setValue", Object.class).invoke(opt, 10.0);
                } catch (Throwable ignored) {}
            }
            CombatManager.tick(client);
        });
    }
}
""", encoding="utf-8")

    (src / "StbConfig.java").write_text("""package ru.stb.client;

import net.fabricmc.loader.api.FabricLoader;
import java.nio.file.*;

public class StbConfig {
    public static boolean unlocked = true;

    public static void load() {
        try {
            Path p = FabricLoader.getInstance().getConfigDir().resolve("stb_client.json");
            if (Files.exists(p)) {
                String s = Files.readString(p);
                unlocked = s.contains("\\"unlocked\\": true");
            }
        } catch (Exception ignored) {}
    }
}
""", encoding="utf-8")

    (src / "CombatManager.java").write_text("""package ru.stb.client;

import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Items;
import net.minecraft.util.Hand;
import net.minecraft.screen.slot.SlotActionType;

public class CombatManager {
    public static void tick(MinecraftClient mc) {
        if (!StbConfig.unlocked && !StbClientMod.aimbot) return;

        LivingEntity target = null;
        double best = 5.0;

        for (var e : mc.world.getEntities()) {
            if (e instanceof LivingEntity le && le != mc.player && le.isAlive()
                    && !(le instanceof PlayerEntity pe && pe.isCreative())) {
                double d = mc.player.distanceTo(le);
                if (d < best) {
                    best = d;
                    target = le;
                }
            }
        }

        if (target != null) {
            if (StbClientMod.aimbot) {
                double dx = target.getX() - mc.player.getX();
                double dy = (target.getY() + target.getStandingEyeHeight())
                        - (mc.player.getY() + mc.player.getStandingEyeHeight());
                double dz = target.getZ() - mc.player.getZ();
                double dist = Math.sqrt(dx * dx + dz * dz);
                float yaw = (float) (Math.toDegrees(Math.atan2(dz, dx))) - 90f;
                float pitch = (float) (-Math.toDegrees(Math.atan2(dy, dist)));
                mc.player.setYaw(mc.player.getYaw() + (yaw - mc.player.getYaw()) * 0.25f);
                mc.player.setPitch(mc.player.getPitch() + (pitch - mc.player.getPitch()) * 0.25f);
            }

            if (StbClientMod.killaura && best <= 3.5 && mc.player.getAttackCooldownProgress(0.5f) >= 0.9f) {
                mc.interactionManager.attackEntity(mc.player, target);
                mc.player.swingHand(Hand.MAIN_HAND);
            }
        }

        if (StbClientMod.autototem && !mc.player.getOffHandStack().isOf(Items.TOTEM_OF_UNDYING)) {
            for (int i = 0; i < 36; i++) {
                if (mc.player.getInventory().getStack(i).isOf(Items.TOTEM_OF_UNDYING)) {
                    mc.interactionManager.clickSlot(
                        mc.player.playerScreenHandler.syncId, i, 40,
                        SlotActionType.SWAP, mc.player
                    );
                    break;
                }
            }
        }
    }
}
""", encoding="utf-8")

    if target.startswith("1.19"):
        screen_src = """package ru.stb.client;

import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.text.Text;
import net.minecraft.client.gui.widget.ButtonWidget;

public class StbMenuScreen extends Screen {
    public StbMenuScreen() {
        super(Text.literal("STB CLIENT"));
    }

    @Override
    protected void init() {
        int x = this.width / 2 - 90;
        int y = this.height / 2 - 80;

        addDrawableChild(ButtonWidget.builder(Text.literal("Aimbot: " + (StbClientMod.aimbot ? "ON" : "OFF")),
            b -> StbClientMod.aimbot = !StbClientMod.aimbot).dimensions(x, y, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("KillAura: " + (StbClientMod.killaura ? "ON" : "OFF")),
            b -> StbClientMod.killaura = !StbClientMod.killaura).dimensions(x, y + 24, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("AutoTotem: " + (StbClientMod.autototem ? "ON" : "OFF")),
            b -> StbClientMod.autototem = !StbClientMod.autototem).dimensions(x, y + 48, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Fullbright: " + (StbClientMod.fullbright ? "ON" : "OFF")),
            b -> StbClientMod.fullbright = !StbClientMod.fullbright).dimensions(x, y + 72, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Закрыть [Right Shift]"), b -> this.close())
            .dimensions(x, y + 104, 180, 20).build());
    }

    @Override
    public void render(MatrixStack ms, int mx, int my, float d) {
        this.renderBackground(ms);
        fill(ms, width / 2 - 110, height / 2 - 100, width / 2 + 110, height / 2 + 80, 0xD0050806);
        drawCenteredText(ms, this.textRenderer, "SANTA BARBARA #STB", width / 2, height / 2 - 90, 0xFF2ECC71);
        super.render(ms, mx, my, d);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
"""
    else:
        screen_src = """package ru.stb.client;

import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.text.Text;
import net.minecraft.client.gui.widget.ButtonWidget;

public class StbMenuScreen extends Screen {
    public StbMenuScreen() {
        super(Text.literal("STB CLIENT"));
    }

    @Override
    protected void init() {
        int x = this.width / 2 - 90;
        int y = this.height / 2 - 80;

        addDrawableChild(ButtonWidget.builder(Text.literal("Aimbot: " + (StbClientMod.aimbot ? "ON" : "OFF")),
            b -> StbClientMod.aimbot = !StbClientMod.aimbot).dimensions(x, y, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("KillAura: " + (StbClientMod.killaura ? "ON" : "OFF")),
            b -> StbClientMod.killaura = !StbClientMod.killaura).dimensions(x, y + 24, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("AutoTotem: " + (StbClientMod.autototem ? "ON" : "OFF")),
            b -> StbClientMod.autototem = !StbClientMod.autototem).dimensions(x, y + 48, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Fullbright: " + (StbClientMod.fullbright ? "ON" : "OFF")),
            b -> StbClientMod.fullbright = !StbClientMod.fullbright).dimensions(x, y + 72, 180, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Закрыть [Right Shift]"), b -> this.close())
            .dimensions(x, y + 104, 180, 20).build());
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float d) {
        this.renderBackground(ctx, mx, my, d);
        ctx.fill(width / 2 - 110, height / 2 - 100, width / 2 + 110, height / 2 + 80, 0xD0050806);
        ctx.drawCenteredTextWithShadow(this.textRenderer, "SANTA BARBARA #STB", width / 2, height / 2 - 90, 0xFF2ECC71);
        super.render(ctx, mx, my, d);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
"""
    (src / "StbMenuScreen.java").write_text(screen_src, encoding="utf-8")

    print(f"[STB] Running gradle build for {target}...")
    res = subprocess.run(
        "gradle build --stacktrace --no-daemon",
        shell=True,
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    if res.stdout:
        print(res.stdout[-6000:])
    if res.stderr:
        print(res.stderr[-3000:])

    if res.returncode != 0:
        raise SystemExit(f"[STB] Gradle failed for {target} with code {res.returncode}")

    copied = False
    libs_dir = root / "build/libs"
    if libs_dir.exists():
        for jar in libs_dir.glob("*.jar"):
            if "sources" not in jar.name:
                pathlib.Path(f"stb-client-{target}.jar").write_bytes(jar.read_bytes())
                print(f"[STB] Saved stb-client-{target}.jar ({jar.stat().st_size} bytes)")
                copied = True
                break
    if not copied:
        raise SystemExit(f"[STB] No jar produced for {target}")
