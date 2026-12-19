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
        "loom": "1.7.4",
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
    public static KeyBinding keyClickTP;
    public static KeyBinding keyXRay;

    public static boolean aimbot = true;
    public static boolean killaura = true;
    public static boolean autototem = true;
    public static boolean fullbright = true;
    public static boolean xray = false;
    public static boolean clicktp = false;
    public static boolean customHand = false;
    public static float handScale = 1.0f;
    public static float handX = 0f, handY = 0f, handZ = 0f;
    public static boolean customSword = false;
    public static boolean effect = false;
    public static boolean trail = false;
    public static boolean triangle = false;

    @Override
    public void onInitializeClient() {
        openMenu = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.stb.menu", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, "category.stb"
        ));
        keyClickTP = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.stb.clicktp", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_R, "category.stb"
        ));
        keyXRay = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.stb.xray", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_X, "category.stb"
        ));
        StbConfig.load();

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (openMenu.wasPressed() && client.currentScreen == null) {
                client.setScreen(new StbMenuScreen());
            }
            while (keyClickTP.wasPressed() && client.currentScreen == null && clicktp) {
                CombatManager.clickTP(client);
            }
            while (keyXRay.wasPressed()) {
                xray = !xray;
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
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.screen.slot.SlotActionType;

public class CombatManager {
    public static void tick(MinecraftClient mc) {
        if (mc.player == null || mc.world == null) return;
        if (!StbConfig.unlocked && !StbClientMod.aimbot) return;

        LivingEntity target = null;
        double best = 5.0;
        for (var e : mc.world.getEntities()) {
            if (e instanceof LivingEntity le && le != mc.player && le.isAlive()
                    && !(le instanceof PlayerEntity pe && pe.isCreative())) {
                double d = mc.player.distanceTo(le);
                if (d < best) { best = d; target = le; }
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

    public static void clickTP(MinecraftClient mc) {
        if (mc.player == null || mc.world == null) return;
        HitResult hit = mc.crosshairTarget;
        if (hit instanceof BlockHitResult bhr) {
            BlockPos pos = bhr.getBlockPos().up();
            mc.player.updatePosition(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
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
        int x = this.width / 2 - 115;
        int y = this.height / 2 - 150;
        int h = 18, w = 230, gap = 3;

        addDrawableChild(ButtonWidget.builder(Text.literal("Aimbot: " + (StbClientMod.aimbot ? "ON" : "OFF")), b -> StbClientMod.aimbot = !StbClientMod.aimbot).dimensions(x, y, w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("KillAura: " + (StbClientMod.killaura ? "ON" : "OFF")), b -> StbClientMod.killaura = !StbClientMod.killaura).dimensions(x, y + (h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("AutoTotem: " + (StbClientMod.autototem ? "ON" : "OFF")), b -> StbClientMod.autototem = !StbClientMod.autototem).dimensions(x, y + 2*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Fullbright: " + (StbClientMod.fullbright ? "ON" : "OFF")), b -> StbClientMod.fullbright = !StbClientMod.fullbright).dimensions(x, y + 3*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("X-Ray: " + (StbClientMod.xray ? "ON" : "OFF")), b -> StbClientMod.xray = !StbClientMod.xray).dimensions(x, y + 4*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("ClickTP: " + (StbClientMod.clicktp ? "ON" : "OFF")), b -> StbClientMod.clicktp = !StbClientMod.clicktp).dimensions(x, y + 5*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("CustomHand: " + (StbClientMod.customHand ? "ON" : "OFF")), b -> StbClientMod.customHand = !StbClientMod.customHand).dimensions(x, y + 6*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Scale +"), b -> StbClientMod.handScale += 0.1f).dimensions(x, y + 7*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Scale -"), b -> StbClientMod.handScale = Math.max(0.1f, StbClientMod.handScale - 0.1f)).dimensions(x, y + 8*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand X + / -"), b -> StbClientMod.handX += 0.1f).dimensions(x, y + 9*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("-"), b -> StbClientMod.handX -= 0.1f).dimensions(x + w / 2 + 2, y + 9*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Y + / -"), b -> StbClientMod.handY += 0.1f).dimensions(x, y + 10*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("-"), b -> StbClientMod.handY -= 0.1f).dimensions(x + w / 2 + 2, y + 10*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Z + / -"), b -> StbClientMod.handZ += 0.1f).dimensions(x, y + 11*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("-"), b -> StbClientMod.handZ -= 0.1f).dimensions(x + w / 2 + 2, y + 11*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("CustomSword: " + (StbClientMod.customSword ? "ON" : "OFF")), b -> StbClientMod.customSword = !StbClientMod.customSword).dimensions(x, y + 12*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Effect: " + (StbClientMod.effect ? "ON" : "OFF")), b -> StbClientMod.effect = !StbClientMod.effect).dimensions(x, y + 13*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Trail: " + (StbClientMod.trail ? "ON" : "OFF")), b -> StbClientMod.trail = !StbClientMod.trail).dimensions(x, y + 14*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Triangle: " + (StbClientMod.triangle ? "ON" : "OFF")), b -> StbClientMod.triangle = !StbClientMod.triangle).dimensions(x, y + 15*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Закрыть [Right Shift]"), b -> this.close()).dimensions(x, y + 16*(h + gap), w, h).build());
    }

    @Override
    public void render(MatrixStack ms, int mx, int my, float d) {
        this.renderBackground(ms);
        fill(ms, width / 2 - 135, height / 2 - 165, width / 2 + 135, height / 2 + 180, 0xD0050806);
        drawCenteredText(ms, this.textRenderer, "SANTA BARBARA #STB", width / 2, height / 2 - 158, 0xFF2ECC71);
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
        int x = this.width / 2 - 115;
        int y = this.height / 2 - 150;
        int h = 18, w = 230, gap = 3;

        addDrawableChild(ButtonWidget.builder(Text.literal("Aimbot: " + (StbClientMod.aimbot ? "ON" : "OFF")), b -> StbClientMod.aimbot = !StbClientMod.aimbot).dimensions(x, y, w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("KillAura: " + (StbClientMod.killaura ? "ON" : "OFF")), b -> StbClientMod.killaura = !StbClientMod.killaura).dimensions(x, y + (h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("AutoTotem: " + (StbClientMod.autototem ? "ON" : "OFF")), b -> StbClientMod.autototem = !StbClientMod.autototem).dimensions(x, y + 2*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Fullbright: " + (StbClientMod.fullbright ? "ON" : "OFF")), b -> StbClientMod.fullbright = !StbClientMod.fullbright).dimensions(x, y + 3*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("X-Ray: " + (StbClientMod.xray ? "ON" : "OFF")), b -> StbClientMod.xray = !StbClientMod.xray).dimensions(x, y + 4*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("ClickTP: " + (StbClientMod.clicktp ? "ON" : "OFF")), b -> StbClientMod.clicktp = !StbClientMod.clicktp).dimensions(x, y + 5*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("CustomHand: " + (StbClientMod.customHand ? "ON" : "OFF")), b -> StbClientMod.customHand = !StbClientMod.customHand).dimensions(x, y + 6*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Scale +"), b -> StbClientMod.handScale += 0.1f).dimensions(x, y + 7*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Scale -"), b -> StbClientMod.handScale = Math.max(0.1f, StbClientMod.handScale - 0.1f)).dimensions(x, y + 8*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand X + / -"), b -> StbClientMod.handX += 0.1f).dimensions(x, y + 9*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("-"), b -> StbClientMod.handX -= 0.1f).dimensions(x + w / 2 + 2, y + 9*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Y + / -"), b -> StbClientMod.handY += 0.1f).dimensions(x, y + 10*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("-"), b -> StbClientMod.handY -= 0.1f).dimensions(x + w / 2 + 2, y + 10*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Z + / -"), b -> StbClientMod.handZ += 0.1f).dimensions(x, y + 11*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("-"), b -> StbClientMod.handZ -= 0.1f).dimensions(x + w / 2 + 2, y + 11*(h + gap), w / 2 - 2, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("CustomSword: " + (StbClientMod.customSword ? "ON" : "OFF")), b -> StbClientMod.customSword = !StbClientMod.customSword).dimensions(x, y + 12*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Effect: " + (StbClientMod.effect ? "ON" : "OFF")), b -> StbClientMod.effect = !StbClientMod.effect).dimensions(x, y + 13*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Trail: " + (StbClientMod.trail ? "ON" : "OFF")), b -> StbClientMod.trail = !StbClientMod.trail).dimensions(x, y + 14*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Triangle: " + (StbClientMod.triangle ? "ON" : "OFF")), b -> StbClientMod.triangle = !StbClientMod.triangle).dimensions(x, y + 15*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Закрыть [Right Shift]"), b -> this.close()).dimensions(x, y + 16*(h + gap), w, h).build());
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float d) {
        this.renderBackground(ctx, mx, my, d);
        ctx.fill(width / 2 - 135, height / 2 - 165, width / 2 + 135, height / 2 + 180, 0xD0050806);
        ctx.drawCenteredTextWithShadow(this.textRenderer, "SANTA BARBARA #STB", width / 2, height / 2 - 158, 0xFF2ECC71);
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
    res = subprocess.run("gradle build --stacktrace --no-daemon", shell=True, cwd=root, env=env, capture_output=True, text=True)
    print((res.stdout or "")[-6000:])
    print((res.stderr or "")[-3000:])
    if res.returncode != 0:
        raise SystemExit(f"[STB] Gradle failed for {target} with code {res.returncode}")

    for jar in (root / "build/libs").glob("*.jar"):
        if "sources" not in jar.name:
            pathlib.Path(f"stb-client-{target}.jar").write_bytes(jar.read_bytes())
            print(f"[STB] Saved stb-client-{target}.jar")
            break
