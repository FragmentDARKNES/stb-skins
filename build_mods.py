import json
import pathlib
import subprocess
import requests

TARGETS = ["1.19.4", "1.21.11"]

FALLBACKS = {
    "1.19.4": ("1.19.4", "1.19.4+build.2", "0.14.24", "0.87.2+1.19.4"),
    "1.21.11": ("1.21.4", "1.21.4+build.8", "0.16.10", "0.119.2+1.21.4"),
}

def resolve_versions(target_ver):
    build_ver = target_ver
    try:
        yarn_list = requests.get(f"https://meta.fabricmc.net/v2/versions/yarn/{build_ver}", timeout=20).json()
        if not yarn_list:
            for fallback in ("1.21.4", "1.21.1", "1.21"):
                yarn_list = requests.get(f"https://meta.fabricmc.net/v2/versions/yarn/{fallback}", timeout=20).json()
                if yarn_list:
                    build_ver = fallback
                    break
        if not yarn_list:
            return FALLBACKS[target_ver]

        yarn_ver = yarn_list[0]["version"]
        loaders = requests.get("https://meta.fabricmc.net/v2/versions/loader", timeout=20).json()
        loader_ver = loaders[0]["version"]

        modrinth = requests.get(
            "https://api.modrinth.com/v2/project/fabric-api/version",
            params={"game_versions": json.dumps([build_ver]), "loaders": json.dumps(["fabric"])},
            timeout=20,
        ).json()
        if not modrinth:
            return FALLBACKS[target_ver]
        api_ver = modrinth[0]["version_number"]
        return build_ver, yarn_ver, loader_ver, api_ver
    except Exception:
        return FALLBACKS[target_ver]

for target in TARGETS:
    try:
        build_ver, yarn_ver, loader_ver, api_ver = resolve_versions(target)
    except Exception:
        build_ver, yarn_ver, loader_ver, api_ver = FALLBACKS[target]

    jver = "17" if target.startswith("1.19") else "21"
    mc_dep = f"~{build_ver}" if target.startswith("1.19") else ">=1.21 <1.22"

    print(f"[STB] Building {target}: mc={build_ver}, yarn={yarn_ver}, loader={loader_ver}, api={api_ver}")

    root = pathlib.Path(f"mod_{target}")
    src = root / "src/main/java/ru/stb/client"
    res = root / "src/main/resources"
    src.mkdir(parents=True, exist_ok=True)
    res.mkdir(parents=True, exist_ok=True)

    (root / "settings.gradle").write_text(f"""pluginManagement {{
    repositories {{
        maven {{ url = 'https://maven.fabricmc.net/' }}
        gradlePluginPortal()
    }}
}}
rootProject.name = 'stb-client-{target}'
""", encoding="utf-8")

    (root / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx2G\n", encoding="utf-8")

    (root / "build.gradle").write_text(f"""plugins {{
    id 'fabric-loom' version '1.7-SNAPSHOT'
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
    minecraft "com.mojang:minecraft:{build_ver}"
    mappings "net.fabricmc:yarn:{yarn_ver}:v2"
    modImplementation "net.fabricmc:fabric-loader:{loader_ver}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:{api_ver}"
}}
java {{
    sourceCompatibility = JavaVersion.VERSION_{jver}
    targetCompatibility = JavaVersion.VERSION_{jver}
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
    "minecraft": "{mc_dep}",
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
            if (fullbright && client.options.getGamma().getValue() < 10.0) {
                client.options.getGamma().setValue(10.0);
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
    res = subprocess.run("gradle build --stacktrace --no-daemon", shell=True, cwd=root)
    if res.returncode != 0:
        print(f"[STB] Gradle failed for {target} with code {res.returncode}, skipping jar copy")
        continue

    copied = False
    libs_dir = root / "build/libs"
    if libs_dir.exists():
        for jar in libs_dir.glob("*.jar"):
            if "sources" not in jar.name:
                pathlib.Path(f"stb-client-{target}.jar").write_bytes(jar.read_bytes())
                print(f"[STB] Saved stb-client-{target}.jar")
                copied = True
                break
    if not copied:
        print(f"[STB] No jar produced for {target}")
