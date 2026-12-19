import pathlib
import shutil
import subprocess

build_ver = "1.19.4"
yarn_ver = "1.19.4+build.2"
loader_ver = "0.14.24"
api_ver = "0.87.2+1.19.4"
loom_ver = "1.2-SNAPSHOT"

root = pathlib.Path("mod_1.19.4")
src = root / "src/main/java/ru/stb/client"
res = root / "src/main/resources"
src.mkdir(parents=True, exist_ok=True)
res.mkdir(parents=True, exist_ok=True)

(root / "settings.gradle").write_text("""pluginManagement {
    repositories {
        maven { url = 'https://maven.fabricmc.net/' }
        gradlePluginPortal()
    }
}
rootProject.name = 'stb-client-1.19.4'
""", encoding="utf-8")

(root / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx2G\norg.gradle.daemon=false\n", encoding="utf-8")

(root / "build.gradle").write_text(f"""plugins {{
    id 'fabric-loom' version '{loom_ver}'
    id 'maven-publish'
}}
version = '1.0.0'
group = 'ru.stb'
repositories {{
    mavenCentral()
    maven {{ url = 'https://maven.fabricmc.net/' }}
}}
dependencies {{
    minecraft "com.mojang:minecraft:{build_ver}"
    mappings "net.fabricmc:yarn:{yarn_ver}:v2"
    modImplementation "net.fabricmc:fabric-loader:{loader_ver}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:{api_ver}"
}}
java {{
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}}
""", encoding="utf-8")

(res / "fabric.mod.json").write_text(f"""{{
  "schemaVersion": 1,
  "id": "stbclient",
  "version": "1.0.0",
  "name": "STB Client",
  "environment": "client",
  "entrypoints": {{ "client": ["ru.stb.client.StbClientMod"] }},
  "depends": {{
    "fabricloader": ">={loader_ver}",
    "minecraft": "~{build_ver}",
    "fabric-api": "*"
  }}
}}""", encoding="utf-8")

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
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Items;
import net.minecraft.util.Hand;
import net.minecraft.screen.slot.SlotActionType;

public class CombatManager {
    public static void tick(MinecraftClient mc) {
        if (mc.player == null || mc.world == null) return;
        if (!StbConfig.unlocked && !StbClientMod.aimbot) return;

        LivingEntity target = null;
        double best = 5.0;
        for (Entity e : mc.world.getEntities()) {
            if (e instanceof LivingEntity) {
                LivingEntity le = (LivingEntity) e;
                if (le != mc.player && le.isAlive() && !(le instanceof PlayerEntity && ((PlayerEntity) le).isCreative())) {
                    double d = mc.player.distanceTo(le);
                    if (d < best) { best = d; target = le; }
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

(src / "StbMenuScreen.java").write_text("""package ru.stb.client;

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

        addDrawableChild(ButtonWidget.builder(Text.literal("Aimbot: " + (StbClientMod.aimbot ? "ON" : "OFF")), b -> { StbClientMod.aimbot = !StbClientMod.aimbot; }).dimensions(x, y, w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("KillAura: " + (StbClientMod.killaura ? "ON" : "OFF")), b -> { StbClientMod.killaura = !StbClientMod.killaura; }).dimensions(x, y + (h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("AutoTotem: " + (StbClientMod.autototem ? "ON" : "OFF")), b -> { StbClientMod.autototem = !StbClientMod.autototem; }).dimensions(x, y + 2*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Fullbright: " + (StbClientMod.fullbright ? "ON" : "OFF")), b -> { StbClientMod.fullbright = !StbClientMod.fullbright; }).dimensions(x, y + 3*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("X-Ray: " + (StbClientMod.xray ? "ON" : "OFF")), b -> { StbClientMod.xray = !StbClientMod.xray; }).dimensions(x, y + 4*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("ClickTP: " + (StbClientMod.clicktp ? "ON" : "OFF")), b -> { StbClientMod.clicktp = !StbClientMod.clicktp; }).dimensions(x, y + 5*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("CustomHand: " + (StbClientMod.customHand ? "ON" : "OFF")), b -> { StbClientMod.customHand = !StbClientMod.customHand; }).dimensions(x, y + 6*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Scale +"), b -> { StbClientMod.handScale += 0.1f; }).dimensions(x, y + 7*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Hand Scale -"), b -> { StbClientMod.handScale = Math.max(0.1f, StbClientMod.handScale - 0.1f); }).dimensions(x, y + 8*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("CustomSword: " + (StbClientMod.customSword ? "ON" : "OFF")), b -> { StbClientMod.customSword = !StbClientMod.customSword; }).dimensions(x, y + 9*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Effect: " + (StbClientMod.effect ? "ON" : "OFF")), b -> { StbClientMod.effect = !StbClientMod.effect; }).dimensions(x, y + 10*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Trail: " + (StbClientMod.trail ? "ON" : "OFF")), b -> { StbClientMod.trail = !StbClientMod.trail; }).dimensions(x, y + 11*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Triangle: " + (StbClientMod.triangle ? "ON" : "OFF")), b -> { StbClientMod.triangle = !StbClientMod.triangle; }).dimensions(x, y + 12*(h + gap), w, h).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Закрыть [Right Shift]"), b -> { this.close(); }).dimensions(x, y + 13*(h + gap), w, h).build());
    }

    @Override
    public void render(MatrixStack ms, int mx, int my, float d) {
        this.renderBackground(ms);
        this.textRenderer.drawWithShadow(ms, Text.literal("SANTA BARBARA #STB"), (float)(width / 2 - 60), (float)(height / 2 - 158), 0xFF2ECC71);
        super.render(ms, mx, my, d);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
""", encoding="utf-8")

gradle_cmd = shutil.which("gradle") or "gradle"
print(f"[STB] Using gradle: {gradle_cmd}")
res = subprocess.run(f'"{gradle_cmd}" build --no-daemon', shell=True, cwd=root, capture_output=True, text=True)
out = (res.stdout or "") + "\n" + (res.stderr or "")
lines = out.splitlines()

print("=== COMPILER ERRORS ===")
for i, l in enumerate(lines):
    if "error:" in l.lower() or "Compilation failed" in l:
        print("\n".join(lines[max(0, i - 2):i + 8]))
        print("---")

if res.returncode != 0:
    print("\n".join(lines[:100]))
    raise SystemExit(f"[STB] Gradle failed with code {res.returncode}")

for jar in (root / "build/libs").glob("*.jar"):
    if "sources" not in jar.name:
        pathlib.Path("stb-client-1.19.4.jar").write_bytes(jar.read_bytes())
        print("[STB] Saved stb-client-1.19.4.jar")
        break
