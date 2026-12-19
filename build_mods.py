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
mix = root / "src/main/java/ru/stb/client/mixin"
res = root / "src/main/resources"
src.mkdir(parents=True, exist_ok=True)
mix.mkdir(parents=True, exist_ok=True)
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
  "mixins": ["stbclient.mixins.json"],
  "depends": {{
    "fabricloader": ">={loader_ver}",
    "minecraft": "~{build_ver}",
    "fabric-api": "*"
  }}
}}""", encoding="utf-8")

(res / "stbclient.mixins.json").write_text("""{
  "required": true,
  "package": "ru.stb.client.mixin",
  "compatibilityLevel": "JAVA_17",
  "client": ["BlockRenderManagerMixin", "HeldItemRendererMixin"],
  "injectors": { "defaultRequire": 1 }
}
""", encoding="utf-8")

(src / "StbClientMod.java").write_text("""package ru.stb.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawableHelper;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

public class StbClientMod implements ClientModInitializer {
    public static KeyBinding openMenu;
    public static KeyBinding keyClickTP;
    public static KeyBinding keyXRay;

    public static boolean aimbot = true;
    public static boolean killaura = false;
    public static boolean autototem = false;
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
    public static boolean autoSprint = false;
    public static boolean autoJump = false;
    public static boolean noFall = false;
    public static boolean fastPlace = false;
    public static boolean esp = false;
    public static boolean tracers = false;
    public static boolean nametags = false;
    public static boolean hud = true;
    public static boolean activeBinds = false;
    public static boolean potionHud = false;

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

        HudRenderCallback.EVENT.register((matrixStack, tickDelta) -> {
            if (!hud) return;
            MinecraftClient mc = MinecraftClient.getInstance();
            if (mc == null || mc.player == null) return;

            DrawableHelper.fill(matrixStack, 8, 8, 78, 44, 0xCC000000);

            long time = System.currentTimeMillis() / 180;
            for (int row = 0; row < 4; row++) {
                for (int col = 0; col < 10; col++) {
                    char ch = ((time + row * 3 + col) % 2 == 0) ? '0' : '1';
                    mc.textRenderer.drawWithShadow(matrixStack, Text.literal(String.valueOf(ch)),
                            10 + col * 6, 10 + row * 7, 0x5500FF00);
                }
            }

            mc.textRenderer.drawWithShadow(matrixStack, Text.literal("#S:B"), 12, 14, 0xFF00FF00);
            mc.textRenderer.drawWithShadow(matrixStack, Text.literal("santa_barbara"), 12, 30, 0xFF00AA00);
        });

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
            MovementManager.tick(client);
            CombatManager.tick(client);
        });

        VisualManager.register();
    }

    public static boolean isOre(BlockState state) {
        return state.isOf(Blocks.IRON_ORE) || state.isOf(Blocks.DEEPSLATE_IRON_ORE)
            || state.isOf(Blocks.GOLD_ORE) || state.isOf(Blocks.DEEPSLATE_GOLD_ORE)
            || state.isOf(Blocks.DIAMOND_ORE) || state.isOf(Blocks.DEEPSLATE_DIAMOND_ORE)
            || state.isOf(Blocks.COAL_ORE) || state.isOf(Blocks.DEEPSLATE_COAL_ORE)
            || state.isOf(Blocks.REDSTONE_ORE) || state.isOf(Blocks.DEEPSLATE_REDSTONE_ORE)
            || state.isOf(Blocks.LAPIS_ORE) || state.isOf(Blocks.DEEPSLATE_LAPIS_ORE)
            || state.isOf(Blocks.EMERALD_ORE) || state.isOf(Blocks.DEEPSLATE_EMERALD_ORE)
            || state.isOf(Blocks.COPPER_ORE) || state.isOf(Blocks.DEEPSLATE_COPPER_ORE);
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
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.screen.slot.SlotActionType;

public class CombatManager {
    public static void tick(MinecraftClient mc) {
        if (mc.player == null || mc.world == null) return;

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

    public static void clickTP(MinecraftClient mc) {
        if (mc.player == null || mc.world == null) return;
        HitResult hit = mc.crosshairTarget;
        if (hit instanceof BlockHitResult) {
            BlockPos pos = ((BlockHitResult) hit).getBlockPos().up();
            mc.player.setPosition(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
        }
    }
}
""", encoding="utf-8")

(src / "MovementManager.java").write_text("""package ru.stb.client;

import net.minecraft.client.MinecraftClient;

public class MovementManager {
    public static void tick(MinecraftClient mc) {
        if (mc.player == null) return;

        if (StbClientMod.autoSprint && mc.player.input.pressingForward && !mc.player.isSprinting()) {
            mc.player.setSprinting(true);
        }
        if (StbClientMod.autoJump && mc.player.input.pressingForward && mc.player.isOnGround()) {
            mc.player.jump();
        }
        if (StbClientMod.noFall) {
            mc.player.fallDistance = 0;
        }
        if (StbClientMod.fastPlace) {
            mc.itemUseCooldown = 0;
        }
    }
}
""", encoding="utf-8")

(src / "VisualManager.java").write_text("""package ru.stb.client;

import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.Entity;
import net.minecraft.util.math.Vec3d;

public class VisualManager {
    public static void register() {
        WorldRenderEvents.LAST.register(context -> {
            MinecraftClient mc = MinecraftClient.getInstance();
            if (mc.player == null || mc.world == null) return;
            MatrixStack matrices = context.matrixStack();
            VertexConsumerProvider consumers = context.consumers();
            if (consumers == null) return;

            Vec3d cam = context.camera().getPos();
            VertexConsumer vc = consumers.getBuffer(RenderLayer.getLines());

            if (StbClientMod.effect) {
                for (int i = 0; i < 64; i++) {
                    double a1 = i * Math.PI * 2 / 64;
                    double a2 = (i + 1) * Math.PI * 2 / 64;
                    double r = 3.0;
                    double x1 = mc.player.getX() + Math.cos(a1) * r - cam.x;
                    double z1 = mc.player.getZ() + Math.sin(a1) * r - cam.z;
                    double x2 = mc.player.getX() + Math.cos(a2) * r - cam.x;
                    double z2 = mc.player.getZ() + Math.sin(a2) * r - cam.z;
                    double y = mc.player.getY() + 0.1 - cam.y;
                    vc.vertex(matrices.peek().getPositionMatrix(), (float)x1, (float)y, (float)z1).color(46, 204, 113, 255).next();
                    vc.vertex(matrices.peek().getPositionMatrix(), (float)x2, (float)y, (float)z2).color(46, 204, 113, 255).next();
                }
            }

            if (StbClientMod.trail) {
                double y = mc.player.getY() + 0.05 - cam.y;
                double x = mc.player.getX() - cam.x;
                double z = mc.player.getZ() - cam.z;
                vc.vertex(matrices.peek().getPositionMatrix(), (float)(x - 0.2), (float)y, (float)z).color(118, 255, 3, 200).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)(x + 0.2), (float)y, (float)z).color(118, 255, 3, 200).next();
            }

            if (StbClientMod.triangle) {
                double y = mc.player.getY() + 2.2 - cam.y;
                double x = mc.player.getX() - cam.x;
                double z = mc.player.getZ() - cam.z;
                vc.vertex(matrices.peek().getPositionMatrix(), (float)(x - 0.6), (float)y, (float)z).color(0, 230, 118, 255).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)(x + 0.6), (float)y, (float)z).color(0, 230, 118, 255).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)x, (float)(y + 0.8), (float)z).color(0, 230, 118, 255).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)(x - 0.6), (float)y, (float)z).color(0, 230, 118, 255).next();
            }

            if (StbClientMod.customSword) {
                double y = mc.player.getY() + 1.9 - cam.y;
                double x = mc.player.getX() - cam.x;
                double z = mc.player.getZ() - cam.z;
                vc.vertex(matrices.peek().getPositionMatrix(), (float)x, (float)y, (float)(z - 0.1)).color(118, 255, 3, 255).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)x, (float)(y + 1.0), (float)(z - 0.1)).color(118, 255, 3, 255).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)(x - 0.3), (float)(y + 0.2), (float)(z - 0.1)).color(46, 204, 113, 255).next();
                vc.vertex(matrices.peek().getPositionMatrix(), (float)x, (float)(y + 0.2), (float)(z - 0.1)).color(46, 204, 113, 255).next();
            }

            if (StbClientMod.tracers) {
                for (Entity e : mc.world.getEntities()) {
                    if (e == mc.player) continue;
                    vc.vertex(matrices.peek().getPositionMatrix(), 0, 0, 0).color(46, 204, 113, 200).next();
                    vc.vertex(matrices.peek().getPositionMatrix(),
                            (float)(e.getX() - cam.x),
                            (float)(e.getY() + e.getHeight() / 2 - cam.y),
                            (float)(e.getZ() - cam.z)).color(46, 204, 113, 200).next();
                }
            }

            if (consumers instanceof VertexConsumerProvider.Immediate) {
                ((VertexConsumerProvider.Immediate) consumers).draw();
            }
        });
    }
}
""", encoding="utf-8")

(src / "StbMenuScreen.java").write_text("""package ru.stb.client;

import net.minecraft.client.gui.DrawableHelper;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.text.Text;

import java.util.Locale;

public class StbMenuScreen extends Screen {
    private static String category = "Combat";
    private static final String[] CATEGORIES = {"Combat", "Movement", "Visuals", "Misc"};

    public StbMenuScreen() {
        super(Text.literal("STB CLIENT"));
    }

    private String[] modules() {
        if (category.equals("Combat")) return new String[]{"Aimbot", "KillAura", "AutoTotem", "ClickTP"};
        if (category.equals("Movement")) return new String[]{"AutoSprint", "AutoJump", "NoFall", "FastPlace"};
        if (category.equals("Visuals")) return new String[]{"Fullbright", "X-Ray", "CustomHand", "Hand Scale", "CustomSword", "Effect", "Trail", "Triangle", "ESP", "Tracers", "Nametags"};
        return new String[]{"HUD", "ActiveBinds", "PotionHUD"};
    }

    private boolean isEnabled(String name) {
        switch (name) {
            case "Aimbot": return StbClientMod.aimbot;
            case "KillAura": return StbClientMod.killaura;
            case "AutoTotem": return StbClientMod.autototem;
            case "ClickTP": return StbClientMod.clicktp;
            case "AutoSprint": return StbClientMod.autoSprint;
            case "AutoJump": return StbClientMod.autoJump;
            case "NoFall": return StbClientMod.noFall;
            case "FastPlace": return StbClientMod.fastPlace;
            case "Fullbright": return StbClientMod.fullbright;
            case "X-Ray": return StbClientMod.xray;
            case "CustomHand": return StbClientMod.customHand;
            case "CustomSword": return StbClientMod.customSword;
            case "Effect": return StbClientMod.effect;
            case "Trail": return StbClientMod.trail;
            case "Triangle": return StbClientMod.triangle;
            case "ESP": return StbClientMod.esp;
            case "Tracers": return StbClientMod.tracers;
            case "Nametags": return StbClientMod.nametags;
            case "HUD": return StbClientMod.hud;
            case "ActiveBinds": return StbClientMod.activeBinds;
            case "PotionHUD": return StbClientMod.potionHud;
            default: return false;
        }
    }

    private void toggle(String name) {
        switch (name) {
            case "Aimbot": StbClientMod.aimbot = !StbClientMod.aimbot; break;
            case "KillAura": StbClientMod.killaura = !StbClientMod.killaura; break;
            case "AutoTotem": StbClientMod.autototem = !StbClientMod.autototem; break;
            case "ClickTP": StbClientMod.clicktp = !StbClientMod.clicktp; break;
            case "AutoSprint": StbClientMod.autoSprint = !StbClientMod.autoSprint; break;
            case "AutoJump": StbClientMod.autoJump = !StbClientMod.autoJump; break;
            case "NoFall": StbClientMod.noFall = !StbClientMod.noFall; break;
            case "FastPlace": StbClientMod.fastPlace = !StbClientMod.fastPlace; break;
            case "Fullbright": StbClientMod.fullbright = !StbClientMod.fullbright; break;
            case "X-Ray": StbClientMod.xray = !StbClientMod.xray; break;
            case "CustomHand": StbClientMod.customHand = !StbClientMod.customHand; break;
            case "CustomSword": StbClientMod.customSword = !StbClientMod.customSword; break;
            case "Effect": StbClientMod.effect = !StbClientMod.effect; break;
            case "Trail": StbClientMod.trail = !StbClientMod.trail; break;                   case "Triangle": StbClientMod.triangle = !StbClientMod.triangle; break;
            case "ESP": StbClientMod.esp = !StbClientMod.esp; break;
            case "Tracers": StbClientMod.tracers = !StbClientMod.tracers; break;
            case "Nametags": StbClientMod.nametags = !StbClientMod.nametags; break;
            case "HUD": StbClientMod.hud = !StbClientMod.hud; break;
            case "ActiveBinds": StbClientMod.activeBinds = !StbClientMod.activeBinds; break;
            case "PotionHUD": StbClientMod.potionHud = !StbClientMod.potionHud; break;
        }
    }

    @Override
    public void render(MatrixStack ms, int mx, int my, float d) {
        this.renderBackground(ms);

        DrawableHelper.fill(ms, 10, 10, 120, this.height - 10, 0xCC050806);
        DrawableHelper.fill(ms, 125, 10, this.width - 10, this.height - 10, 0xCC050806);

        DrawableHelper.fill(ms, 12, 12, 82, 48, 0xDD000000);
        long time = System.currentTimeMillis() / 180;
        for (int row = 0; row < 4; row++) {
            for (int col = 0; col < 10; col++) {
                char ch = ((time + row * 3 + col) % 2 == 0) ? '0' : '1';
                this.textRenderer.drawWithShadow(ms, Text.literal(String.valueOf(ch)),
                        14 + col * 6, 14 + row * 7, 0x5500FF00);
            }
        }
        this.textRenderer.drawWithShadow(ms, Text.literal("#S:B"), 16, 18, 0xFF00FF00);
        this.textRenderer.drawWithShadow(ms, Text.literal("santa_barbara"), 16, 34, 0xFF00AA00);

        for (int i = 0; i < CATEGORIES.length; i++) {
            int cy = 60 + i * 24;
            boolean active = CATEGORIES[i].equals(category);
            DrawableHelper.fill(ms, 18, cy, 112, cy + 20, active ? 0xFF1e8449 : 0xFF0c1810);
            this.textRenderer.drawWithShadow(ms, Text.literal(CATEGORIES[i]), 22, cy + 6, active ? 0xFF76ff03 : 0xFFb8d8c2);
        }

        String[] mods = modules();
        for (int i = 0; i < mods.length; i++) {
            int my2 = 60 + i * 18;
            DrawableHelper.fill(ms, 135, my2, 355, my2 + 16, 0xFF0c1810);
            String label;
            if (mods[i].equals("Hand Scale")) {
                label = String.format(Locale.ROOT, "Hand Scale: %.1f (+/-)", StbClientMod.handScale);
            } else {
                label = mods[i] + ": " + (isEnabled(mods[i]) ? "ON" : "OFF");
            }
            this.textRenderer.drawWithShadow(ms, Text.literal(label), 140, my2 + 4,
                    isEnabled(mods[i]) ? 0xFF76ff03 : 0xFFb8d8c2);
        }

        this.textRenderer.drawWithShadow(ms, Text.literal("Right Shift — закрыть"), 135, this.height - 30, 0xFF6b8f77);
        super.render(ms, mx, my, d);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        for (int i = 0; i < CATEGORIES.length; i++) {
            int cy = 60 + i * 24;
            if (mouseX >= 18 && mouseX <= 112 && mouseY >= cy && mouseY <= cy + 20) {
                category = CATEGORIES[i];
                return true;
            }
        }

        String[] mods = modules();
        for (int i = 0; i < mods.length; i++) {
            int my2 = 60 + i * 18;
            if (mouseX >= 135 && mouseX <= 355 && mouseY >= my2 && mouseY <= my2 + 16) {
                if (mods[i].equals("Hand Scale")) {
                    if (button == 0) StbClientMod.handScale += 0.1f;
                    else if (button == 1) StbClientMod.handScale = Math.max(0.1f, StbClientMod.handScale - 0.1f);
                } else {
                    toggle(mods[i]);
                }
                return true;
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
""", encoding="utf-8")

(mix / "BlockRenderManagerMixin.java").write_text("""package ru.stb.client.mixin;

import net.minecraft.block.BlockState;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.block.BlockRenderManager;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.BlockView;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.stb.client.StbClientMod;

@Mixin(BlockRenderManager.class)
public class BlockRenderManagerMixin {
    @Inject(method = "renderBlock", at = @At("HEAD"), cancellable = true)
    private void stbRenderBlock(BlockState state, BlockPos pos, BlockView world, MatrixStack matrices,
                                VertexConsumer vertexConsumer, boolean cull, Random random, CallbackInfo ci) {
        if (StbClientMod.xray && !StbClientMod.isOre(state)) {
            ci.cancel();
        }
    }
}
""", encoding="utf-8")

(mix / "HeldItemRendererMixin.java").write_text("""package ru.stb.client.mixin;

import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.item.HeldItemRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Hand;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.stb.client.StbClientMod;

@Mixin(HeldItemRenderer.class)
public class HeldItemRendererMixin {
    @Inject(method = "renderFirstPersonItem", at = @At("HEAD"))
    private void stbRenderHand(AbstractClientPlayerEntity player, float tickDelta, float pitch, Hand hand,
                               float swingProgress, ItemStack item, float equipProgress,
                               MatrixStack matrices, VertexConsumerProvider vertexConsumers, int light, CallbackInfo ci) {
        if (StbClientMod.customHand && hand == Hand.MAIN_HAND) {
            matrices.translate(StbClientMod.handX, StbClientMod.handY, StbClientMod.handZ);
            matrices.scale(StbClientMod.handScale, StbClientMod.handScale, StbClientMod.handScale);
        }
    }
}
""", encoding="utf-8")

gradle_cmd = shutil.which("gradle") or "gradle"
print(f"[STB] Using gradle: {gradle_cmd}")
res_run = subprocess.run(f'"{gradle_cmd}" build --no-daemon', shell=True, cwd=root, capture_output=True, text=True)
out = (res_run.stdout or "") + "\n" + (res_run.stderr or "")
lines = out.splitlines()

print("=== COMPILER ERRORS ===")
for i, l in enumerate(lines):
    if "error:" in l.lower() or "Compilation failed" in l:
        print("\n".join(lines[max(0, i - 2):i + 8]))
        print("---")

if res_run.returncode != 0:
    print("\n".join(lines[:120]))
    raise SystemExit(f"[STB] Gradle failed with code {res_run.returncode}")

for jar in (root / "build/libs").glob("*.jar"):
    if "sources" not in jar.name:
        pathlib.Path("stb-client-1.19.4.jar").write_bytes(jar.read_bytes())
        print("[STB] Saved stb-client-1.19.4.jar")
        break
