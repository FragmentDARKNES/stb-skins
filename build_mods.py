import os, pathlib, shutil, subprocess

TARGET = "1.19.4"
root = pathlib.Path("mod_1.19.4")
src = root / "src/main/java/ru/astral/client"
mix = src / "mixin"
res = root / "src/main/resources"
for d in (src, mix, res): d.mkdir(parents=True, exist_ok=True)

(root / "settings.gradle").write_text("""pluginManagement {
    repositories { maven { url = 'https://maven.fabricmc.net/' } ; gradlePluginPortal() }
}
rootProject.name = 'astral-client-1.19.4'
""", encoding="utf-8")
(root / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx2G\norg.gradle.daemon=false\n", encoding="utf-8")
(root / "build.gradle").write_text("""plugins {
    id 'fabric-loom' version '1.2-SNAPSHOT'
    id 'maven-publish'
}
version = '1.0.0'
group = 'ru.astral'
repositories { mavenCentral(); maven { url = 'https://maven.fabricmc.net/' } }
dependencies {
    minecraft "com.mojang:minecraft:1.19.4"
    mappings "net.fabricmc:yarn:1.19.4+build.2:v2"
    modImplementation "net.fabricmc:fabric-loader:0.14.24"
    modImplementation "net.fabricmc.fabric-api:fabric-api:0.87.2+1.19.4"
}
java { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
""", encoding="utf-8")

(res / "fabric.mod.json").write_text("""{
  "schemaVersion": 1,
  "id": "astralclient",
  "version": "1.0.0",
  "name": "Astral Client",
  "environment": "client",
  "entrypoints": { "client": ["ru.astral.client.AstralClientMod"] },
  "mixins": ["astralclient.mixins.json"],
  "depends": { "fabricloader": ">=0.14.24", "minecraft": "~1.19.4", "fabric-api": "*" }
}""", encoding="utf-8")

(res / "astralclient.mixins.json").write_text("""{
  "required": true,
  "package": "ru.astral.client.mixin",
  "compatibilityLevel": "JAVA_17",
  "client": ["BlockRenderManagerMixin", "HeldItemRendererMixin"],
  "injectors": { "defaultRequire": 1 }
}""", encoding="utf-8")

(src / "AstralClientMod.java").write_text(r'''package ru.astral.client;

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
import net.minecraft.entity.Entity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.registry.Registry;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public class AstralClientMod implements ClientModInitializer {
    public static KeyBinding openMenu, keyXRay, keyClickTP, keyHud;
    public static boolean aimbot, killaura, autototem = false;
    public static boolean fullbright = true, xray = false, clicktp = false, customHand = false;
    public static float handScale = 1.0f, handX = 0f, handY = 0f, handZ = 0f;
    public static boolean customSword = false, effect = false, trail = false, triangle = false;
    public static boolean autoSprint = false, autoJump = false, noFall = false, fastPlace = false;
    public static boolean esp = false, tracers = false, nametags = false;
    public static boolean hud = true, futureHud = false, activeBinds = false, potionHud = false;

    private static final int PINK_BG = 0x55FFC0CB;
    private static final int PINK_BORDER = 0xAAFFB6C1;
    private static final int PINK_TEXT = 0xFFFFF0F5;
    private static final int PINK_ACCENT = 0xFFFF69B4;

    @Override
    public void onInitializeClient() {
        openMenu = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.astral.menu", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, "category.astral"));
        keyXRay = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.astral.xray", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_X, "category.astral"));
        keyClickTP = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.astral.clicktp", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_R, "category.astral"));
        keyHud = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.astral.hud", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_H, "category.astral"));
        AstralConfig.load();

        HudRenderCallback.EVENT.register((ms, tick) -> {
            MinecraftClient mc = MinecraftClient.getInstance();
            if (mc == null || mc.player == null || mc.world == null) return;

            if (hud) {
                DrawableHelper.fill(ms, 8, 8, 78, 44, 0xCC000000);
                long time = System.currentTimeMillis() / 180;
                for (int row = 0; row < 4; row++)
                    for (int col = 0; col < 10; col++)
                        mc.textRenderer.drawWithShadow(ms, Text.literal(String.valueOf(((time + row * 3 + col) % 2 == 0) ? '0' : '1')),
                                10 + col * 6, 10 + row * 7, 0x557c4dff);
                mc.textRenderer.drawWithShadow(ms, Text.literal("#A:L"), 12, 14, 0xFFb388ff);
                mc.textRenderer.drawWithShadow(ms, Text.literal("astral-l"), 12, 30, 0xFF7c4dff);
            }

            if (futureHud) drawFutureHud(mc, ms);
        });

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (openMenu.wasPressed() && client.currentScreen == null) client.setScreen(new AstralMenuScreen());
            while (keyXRay.wasPressed()) xray = !xray;
            while (keyHud.wasPressed()) futureHud = !futureHud;
            while (keyClickTP.wasPressed() && client.currentScreen == null && clicktp) CombatManager.clickTP(client);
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

    private static void drawFutureHud(MinecraftClient mc, MatrixStack ms) {
        int w = mc.getWindow().getScaledWidth();
        int h = mc.getWindow().getScaledHeight();

        List<PlayerEntity> players = new ArrayList<>();
        for (PlayerEntity p : mc.world.getPlayers()) {
            if (p == mc.player) continue;
            double d = mc.player.distanceTo(p);
            if (d <= 75.0) players.add(p);
        }
        int topLeftH = 20 + players.size() * 10;
        panel(mc, ms, 6, 6, 136, topLeftH);
        mc.textRenderer.drawWithShadow(ms, Text.literal("§dИгроки рядом"), 10, 9, PINK_ACCENT);
        int py = 20;
        for (PlayerEntity p : players) {
            double d = mc.player.distanceTo(p);
            mc.textRenderer.drawWithShadow(ms, Text.literal("§f" + p.getGameProfile().getName() + " §d" + String.format(Locale.ROOT, "%.0f", d) + "м"), 10, py, PINK_TEXT);
            py += 10;
        }

        if (mc.isInSingleplayer()) {
            panel(mc, ms, 6, h - 40, 136, 34);
            mc.textRenderer.drawWithShadow(ms, Text.literal("§dКоординаты:"), 10, h - 37, PINK_ACCENT);
            mc.textRenderer.drawWithShadow(ms, Text.literal(String.format(Locale.ROOT, "§fX:%.0f Y:%.0f Z:%.0f", mc.player.getX(), mc.player.getY(), mc.player.getZ())), 10, h - 25, PINK_TEXT);
        }

        if (mc.crosshairTarget instanceof BlockHitResult bhr && mc.crosshairTarget.getType() == HitResult.Type.BLOCK) {
            BlockPos pos = bhr.getBlockPos();
            BlockState st = mc.world.getBlockState(pos);
            String id = Registry.BLOCK.getId(st.getBlock()).toString();
            panel(mc, ms, w - 146, 6, 140, 54);
            mc.textRenderer.drawWithShadow(ms, Text.literal("§dБлок:"), w - 142, 9, PINK_ACCENT);
            mc.textRenderer.drawWithShadow(ms, Text.literal("§f" + st.getBlock().getName().getString()), w - 142, 21, PINK_TEXT);
            mc.textRenderer.drawWithShadow(ms, Text.literal("§7ID: " + id), w - 142, 33, 0xFFD8BFD8);
            mc.textRenderer.drawWithShadow(ms, Text.literal("§7Добавлен: " + BlockVersion.of(id)), w - 142, 45, 0xFFD8BFD8);
        }

        drawChunkMinimap(mc, ms, w - 146, h - 146);
    }

    private static void panel(MinecraftClient mc, MatrixStack ms, int x, int y, int pw, int ph) {
        DrawableHelper.fill(ms, x, y, x + pw, y + ph, PINK_BG);
        DrawableHelper.fill(ms, x, y, x + pw, y + 1, PINK_BORDER);
        DrawableHelper.fill(ms, x, y + ph - 1, x + pw, y + ph, PINK_BORDER);
        DrawableHelper.fill(ms, x, y, x + 1, y + ph, PINK_BORDER);
        DrawableHelper.fill(ms, x + pw - 1, y, x + pw, y + ph, PINK_BORDER);
    }

    private static void drawChunkMinimap(MinecraftClient mc, MatrixStack ms, int x, int y) {
        int size = 140, grid = 16, cell = size / grid;
        panel(mc, ms, x, y, size + 8, size + 20);
        ChunkPos cp = mc.player.getChunkPos();
        mc.textRenderer.drawWithShadow(ms, Text.literal("§dЧанк " + cp.x + ", " + cp.z), x + 4, y + 4, PINK_ACCENT);
        int ox = x + 4, oy = y + 16;
        BlockPos.Mutable mp = new BlockPos.Mutable();
        for (int cx = 0; cx < grid; cx++) {
            for (int cz = 0; cz < grid; cz++) {
                int bx = cp.getStartX() + cx, bz = cp.getStartZ() + cz;
                int topY = mc.world.getTopY() - 1;
                BlockState st = Blocks.AIR.getDefaultState();
                for (int by = Math.min(topY, (int) mc.player.getY() + 16); by >= -64; by--) {
                    mp.set(bx, by, bz);
                    BlockState s = mc.world.getBlockState(mp);
                    if (!s.isAir()) { st = s; break; }
                }
                int col = st.getMapColor(mc.world, mp).color;
                int shade = 0xFF000000 | (col & 0xFFFFFF);
                DrawableHelper.fill(ms, ox + cx * cell, oy + cz * cell, ox + (cx + 1) * cell, oy + (cz + 1) * cell, shade);
            }
        }
        DrawableHelper.fill(ms, ox + 8 * cell, oy + 8 * cell, ox + 8 * cell + 2, oy + 8 * cell + 2, 0xFFFF69B4);
    }

    public static boolean isOre(BlockState s) {
        return s.isOf(Blocks.IRON_ORE) || s.isOf(Blocks.DEEPSLATE_IRON_ORE) || s.isOf(Blocks.GOLD_ORE)
                || s.isOf(Blocks.DEEPSLATE_GOLD_ORE) || s.isOf(Blocks.DIAMOND_ORE) || s.isOf(Blocks.DEEPSLATE_DIAMOND_ORE)
                || s.isOf(Blocks.COAL_ORE) || s.isOf(Blocks.DEEPSLATE_COAL_ORE) || s.isOf(Blocks.REDSTONE_ORE)
                || s.isOf(Blocks.DEEPSLATE_REDSTONE_ORE) || s.isOf(Blocks.LAPIS_ORE) || s.isOf(Blocks.DEEPSLATE_LAPIS_ORE)
                || s.isOf(Blocks.EMERALD_ORE) || s.isOf(Blocks.DEEPSLATE_EMERALD_ORE) || s.isOf(Blocks.COPPER_ORE)
                || s.isOf(Blocks.DEEPSLATE_COPPER_ORE);
    }
}
''', encoding="utf-8")

(src / "BlockVersion.java").write_text(r'''package ru.astral.client;

import java.util.HashMap;
import java.util.Map;

public class BlockVersion {
    private static final Map<String, String> MAP = new HashMap<>();
    static {
        String[][] d = {
            {"minecraft:stone","Classic 0.0.23a"},{"minecraft:dirt","Classic 0.0.23a"},{"minecraft:grass_block","Classic 0.0.23a"},
            {"minecraft:cobblestone","Classic 0.0.23a"},{"minecraft:oak_planks","Classic 0.0.23a"},{"minecraft:sand","Classic 0.0.23a"},
            {"minecraft:gravel","Classic 0.0.23a"},{"minecraft:gold_ore","Classic 0.0.23a"},{"minecraft:iron_ore","Classic 0.0.23a"},
            {"minecraft:coal_ore","Classic 0.0.23a"},{"minecraft:oak_log","0.0.14a"},{"minecraft:glass","Classic 0.0.19a"},
            {"minecraft:lapis_ore","Alpha 1.0.11"},{"minecraft:diamond_ore","Alpha 1.0.11"},{"minecraft:obsidian","Classic 0.0.28a"},
            {"minecraft:torch","Classic 0.0.23a"},{"minecraft:chest","Alpha 1.0.11"},{"minecraft:crafting_table","Alpha 1.0.11"},
            {"minecraft:furnace","Alpha 1.0.11"},{"minecraft:redstone_ore","Alpha 1.0.11"},{"minecraft:bookshelf","Alpha 1.0.11"},
            {"minecraft:tnt","Alpha 1.0.11"},{"minecraft:mossy_cobblestone","Alpha 1.0.11"},{"minecraft:emerald_ore","1.3.1"},
            {"minecraft:redstone_block","1.5"},{"minecraft:quartz_block","1.5"},{"minecraft:slime_block","1.8"},
            {"minecraft:iron_block","Classic 0.26"},{"minecraft:gold_block","Classic 0.26"},{"minecraft:diamond_block","Classic 0.26"},
            {"minecraft:beacon","1.4.2"},{"minecraft:anvil","1.4.2"},{"minecraft:netherrack","Alpha 1.2.0"},
            {"minecraft:soul_sand","Alpha 1.2.0"},{"minecraft:glowstone","Alpha 1.2.0"},{"minecraft:end_stone","1.0"},
            {"minecraft:deepslate","1.17"},{"minecraft:copper_block","1.17"},{"minecraft:amethyst_block","1.17"},
            {"minecraft:bamboo","1.14"},{"minecraft:scaffolding","1.14"},{"minecraft:lantern","1.14"},
            {"minecraft:campfire","1.14"},{"minecraft:honey_block","1.15"},{"minecraft:ancient_debris","1.16"},
            {"minecraft:respawn_anchor","1.16"},{"minecraft:sculk_sensor","1.17"},{"minecraft:mud","1.19"},
            {"minecraft:mangrove_planks","1.19"},{"minecraft:cherry_planks","1.20"},{"minecraft:bamboo_planks","1.20"},
            {"minecraft:decorated_pot","1.20"},{"minecraft:bamboo_block","1.20"},{"minecraft:crafter","1.21"},
            {"minecraft:trial_spawner","1.21"},{"minecraft:pale_oak_planks","1.21.4"}
        };
        for (String[] e : d) MAP.put(e[0], e[1]);
    }
    public static String of(String id) { return MAP.getOrDefault(id, "1.0.0"); }
}
''', encoding="utf-8")

(src / "AstralConfig.java").write_text(r'''package ru.astral.client;

import net.fabricmc.loader.api.FabricLoader;
import java.nio.file.*;

public class AstralConfig {
    public static boolean unlocked = true;
    public static void load() {
        try {
            Path p = FabricLoader.getInstance().getConfigDir().resolve("astral_client.json");
            if (Files.exists(p)) unlocked = Files.readString(p).contains("\"unlocked\": true");
        } catch (Exception ignored) {}
    }
}
''', encoding="utf-8")

(src / "CombatManager.java").write_text(r'''package ru.astral.client;

import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Items;
import net.minecraft.screen.slot.SlotActionType;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;

public class CombatManager {
    public static void tick(MinecraftClient mc) {
        if (mc.player == null || mc.world == null) return;
        LivingEntity target = null; double best = 5.0;
        for (Entity e : mc.world.getEntities()) {
            if (e instanceof LivingEntity le && le != mc.player && le.isAlive()
                    && !(le instanceof PlayerEntity pe && pe.isCreative())) {
                double d = mc.player.distanceTo(le);
                if (d < best) { best = d; target = le; }
            }
        }
        if (target != null) {
            if (AstralClientMod.aimbot) {
                double dx = target.getX() - mc.player.getX();
                double dy = (target.getY() + target.getStandingEyeHeight()) - (mc.player.getY() + mc.player.getStandingEyeHeight());
                double dz = target.getZ() - mc.player.getZ();
                double dist = Math.sqrt(dx * dx + dz * dz);
                float yaw = (float) (Math.toDegrees(Math.atan2(dz, dx))) - 90f;
                float pitch = (float) (-Math.toDegrees(Math.atan2(dy, dist)));
                mc.player.setYaw(mc.player.getYaw() + (yaw - mc.player.getYaw()) * 0.25f);
                mc.player.setPitch(mc.player.getPitch() + (pitch - mc.player.getPitch()) * 0.25f);
            }
            if (AstralClientMod.killaura && best <= 3.5 && mc.player.getAttackCooldownProgress(0.5f) >= 0.9f) {
                mc.interactionManager.attackEntity(mc.player, target);
                mc.player.swingHand(Hand.MAIN_HAND);
            }
        }
        if (AstralClientMod.autototem && !mc.player.getOffHandStack().isOf(Items.TOTEM_OF_UNDYING)) {
            for (int i = 0; i < 36; i++) {
                if (mc.player.getInventory().getStack(i).isOf(Items.TOTEM_OF_UNDYING)) {
                    mc.interactionManager.clickSlot(mc.player.playerScreenHandler.syncId, i, 40, SlotActionType.SWAP, mc.player);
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
            mc.player.setPosition(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
        }
    }
}
''', encoding="utf-8")

(src / "MovementManager.java").write_text(r'''package ru.astral.client;
import net.minecraft.client.MinecraftClient;
public class MovementManager {
    public static void tick(MinecraftClient mc) {
        if (mc.player == null) return;
        if (AstralClientMod.autoSprint && mc.player.input.pressingForward && !mc.player.isSprinting()) mc.player.setSprinting(true);
        if (AstralClientMod.autoJump && mc.player.input.pressingForward && mc.player.isOnGround()) mc.player.jump();
        if (AstralClientMod.noFall) mc.player.fallDistance = 0;
    }
}
''', encoding="utf-8")

(src / "VisualManager.java").write_text(r'''package ru.astral.client;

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
        WorldRenderEvents.LAST.register(ctx -> {
            MinecraftClient mc = MinecraftClient.getInstance();
            if (mc.player == null || mc.world == null) return;
            MatrixStack ms = ctx.matrixStack();
            VertexConsumerProvider consumers = ctx.consumers();
            if (consumers == null) return;
            Vec3d cam = ctx.camera().getPos();
            VertexConsumer vc = consumers.getBuffer(RenderLayer.getLines());
            if (AstralClientMod.effect) {
                for (int i = 0; i < 64; i++) {
                    double a1 = i * Math.PI * 2 / 64, a2 = (i + 1) * Math.PI * 2 / 64, r = 3.0;
                    double x1 = mc.player.getX() + Math.cos(a1) * r - cam.x, z1 = mc.player.getZ() + Math.sin(a1) * r - cam.z;
                    double x2 = mc.player.getX() + Math.cos(a2) * r - cam.x, z2 = mc.player.getZ() + Math.sin(a2) * r - cam.z;
                    double y = mc.player.getY() + 0.1 - cam.y;
                    vc.vertex(ms.peek().getPositionMatrix(), (float)x1, (float)y, (float)z1).color(179, 136, 255, 255).next();
                    vc.vertex(ms.peek().getPositionMatrix(), (float)x2, (float)y, (float)z2).color(179, 136, 255, 255).next();
                }
            }
            if (AstralClientMod.trail) {
                double y = mc.player.getY() + 0.05 - cam.y, x = mc.player.getX() - cam.x, z = mc.player.getZ() - cam.z;
                vc.vertex(ms.peek().getPositionMatrix(), (float)(x - 0.2), (float)y, (float)z).color(179, 136, 255, 200).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)(x + 0.2), (float)y, (float)z).color(179, 136, 255, 200).next();
            }
            if (AstralClientMod.triangle) {
                double y = mc.player.getY() + 2.2 - cam.y, x = mc.player.getX() - cam.x, z = mc.player.getZ() - cam.z;
                vc.vertex(ms.peek().getPositionMatrix(), (float)(x - 0.6), (float)y, (float)z).color(255, 105, 180, 255).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)(x + 0.6), (float)y, (float)z).color(255, 105, 180, 255).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)x, (float)(y + 0.8), (float)z).color(255, 105, 180, 255).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)(x - 0.6), (float)y, (float)z).color(255, 105, 180, 255).next();
            }
            if (AstralClientMod.customSword) {
                double y = mc.player.getY() + 1.9 - cam.y, x = mc.player.getX() - cam.x, z = mc.player.getZ() - cam.z;
                vc.vertex(ms.peek().getPositionMatrix(), (float)x, (float)y, (float)(z - 0.1)).color(179, 136, 255, 255).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)x, (float)(y + 1.0), (float)(z - 0.1)).color(179, 136, 255, 255).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)(x - 0.3), (float)(y + 0.2), (float)(z - 0.1)).color(124, 77, 255, 255).next();
                vc.vertex(ms.peek().getPositionMatrix(), (float)x, (float)(y + 0.2), (float)(z - 0.1)).color(124, 77, 255, 255).next();
            }
            if (AstralClientMod.tracers) {
                for (Entity e : mc.world.getEntities()) {
                    if (e == mc.player) continue;
                    vc.vertex(ms.peek().getPositionMatrix(), 0, 0, 0).color(179, 136, 255, 200).next();
                    vc.vertex(ms.peek().getPositionMatrix(), (float)(e.getX() - cam.x), (float)(e.getY() + e.getHeight() / 2 - cam.y), (float)(e.getZ() - cam.z)).color(179, 136, 255, 200).next();
                }
            }
            if (consumers instanceof VertexConsumerProvider.Immediate im) im.draw();
        });
    }
}
''', encoding="utf-8")

(src / "AstralMenuScreen.java").write_text(r'''package ru.astral.client;

import net.minecraft.client.gui.DrawableHelper;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.text.Text;
import java.util.Locale;

public class AstralMenuScreen extends Screen {
    private static String category = "Combat";
    private static final String[] CATS = {"Combat", "Movement", "Visuals", "Misc"};
    private static final int W = 520, H = 340, ROW = 18, LIST_Y = 58;
    private String search = "";
    private boolean searchFocused = false;
    public AstralMenuScreen() { super(Text.literal("Astral Client")); }

    private String[] modules() {
        if (category.equals("Combat")) return new String[]{"Aimbot", "KillAura", "AutoTotem", "ClickTP"};
        if (category.equals("Movement")) return new String[]{"AutoSprint", "AutoJump", "NoFall", "FastPlace"};
        if (category.equals("Visuals")) return new String[]{"Fullbright", "X-Ray", "CustomHand", "CustomSword", "Effect", "Trail", "Triangle", "Tracers", "HUD", "Future HUD"};
        return new String[]{"ActiveBinds", "PotionHUD"};
    }
    private boolean isOn(String n) {
        switch (n) {
            case "Aimbot": return AstralClientMod.aimbot; case "KillAura": return AstralClientMod.killaura;
            case "AutoTotem": return AstralClientMod.autototem; case "ClickTP": return AstralClientMod.clicktp;
            case "AutoSprint": return AstralClientMod.autoSprint; case "AutoJump": return AstralClientMod.autoJump;
            case "NoFall": return AstralClientMod.noFall; case "FastPlace": return AstralClientMod.fastPlace;
            case "Fullbright": return AstralClientMod.fullbright; case "X-Ray": return AstralClientMod.xray;
            case "CustomHand": return AstralClientMod.customHand; case "CustomSword": return AstralClientMod.customSword;
            case "Effect": return AstralClientMod.effect; case "Trail": return AstralClientMod.trail;
            case "Triangle": return AstralClientMod.triangle; case "Tracers": return AstralClientMod.tracers;
            case "HUD": return AstralClientMod.hud; case "Future HUD": return AstralClientMod.futureHud;
            case "ActiveBinds": return AstralClientMod.activeBinds; case "PotionHUD": return AstralClientMod.potionHud;
            default: return false;
        }
    }
    private void toggle(String n) {
        switch (n) {
            case "Aimbot": AstralClientMod.aimbot = !AstralClientMod.aimbot; break;
            case "KillAura": AstralClientMod.killaura = !AstralClientMod.killaura; break;
            case "AutoTotem": AstralClientMod.autototem = !AstralClientMod.autototem; break;
            case "ClickTP": AstralClientMod.clicktp = !AstralClientMod.clicktp; break;
            case "AutoSprint": AstralClientMod.autoSprint = !AstralClientMod.autoSprint; break;
            case "AutoJump": AstralClientMod.autoJump = !AstralClientMod.autoJump; break;
            case "NoFall": AstralClientMod.noFall = !AstralClientMod.noFall; break;
            case "FastPlace": AstralClientMod.fastPlace = !AstralClientMod.fastPlace; break;
            case "Fullbright": AstralClientMod.fullbright = !AstralClientMod.fullbright; break;
            case "X-Ray": AstralClientMod.xray = !AstralClientMod.xray; break;
            case "CustomHand": AstralClientMod.customHand = !AstralClientMod.customHand; break;
            case "CustomSword": AstralClientMod.customSword = !AstralClientMod.customSword; break;
            case "Effect": AstralClientMod.effect = !AstralClientMod.effect; break;
            case "Trail": AstralClientMod.trail = !AstralClientMod.trail; break;
            case "Triangle": AstralClientMod.triangle = !AstralClientMod.triangle; break;
            case "Tracers": AstralClientMod.tracers = !AstralClientMod.tracers; break;
            case "HUD": AstralClientMod.hud = !AstralClientMod.hud; break;
            case "Future HUD": AstralClientMod.futureHud = !AstralClientMod.futureHud; break;
            case "ActiveBinds": AstralClientMod.activeBinds = !AstralClientMod.activeBinds; break;
            case "PotionHUD": AstralClientMod.potionHud = !AstralClientMod.potionHud; break;
        }
    }
    private void drawToggle(MatrixStack ms, int x, int y, boolean on) {
        DrawableHelper.fill(ms, x, y, x + 26, y + 12, on ? 0xFF7c4dff : 0xFF241835);
        DrawableHelper.fill(ms, x + (on ? 14 : 2), y + 2, x + (on ? 24 : 12), y + 10, on ? 0xFFe1bee7 : 0xFF6b5b8a);
    }
    @Override public void render(MatrixStack ms, int mx, int my, float d) {
        this.renderBackground(ms);
        int x0 = (width - W) / 2, y0 = (height - H) / 2;
        DrawableHelper.fill(ms, x0 - 2, y0 - 2, x0 + W + 2, y0 + H + 2, 0x55b388ff);
        DrawableHelper.fill(ms, x0, y0, x0 + W, y0 + H, 0xE60d0818);
        DrawableHelper.fill(ms, x0, y0, x0 + W, y0 + 28, 0xFF1a0f2e);
        DrawableHelper.fill(ms, x0, y0 + 28, x0 + 110, y0 + H, 0xFF12091f);
        textRenderer.drawWithShadow(ms, Text.literal("ASTRAL-L  |  RIGHT SHIFT"), x0 + 12, y0 + 9, 0xFFe1bee7);
        for (int i = 0; i < CATS.length; i++) {
            int cy = y0 + 42 + i * 28;
            boolean a = CATS[i].equals(category);
            if (a) DrawableHelper.fill(ms, x0 + 6, cy, x0 + 104, cy + 22, 0xFF3d1a6b);
            DrawableHelper.fill(ms, x0 + 8, cy + 5, x0 + 10, cy + 17, a ? 0xFFe1bee7 : 0xFF7c4dff);
            textRenderer.drawWithShadow(ms, Text.literal(CATS[i]), x0 + 16, cy + 6, a ? 0xFFFFFFFF : 0xFFd1c4e9);
        }
        DrawableHelper.fill(ms, x0 + 120, y0 + 36, x0 + W - 12, y0 + 54, 0xFF1a0f2e);
        textRenderer.drawWithShadow(ms, Text.literal("Поиск: " + (search.isEmpty() ? "..." : search)), x0 + 126, y0 + 42, 0xFFb39ddb);
        String[] mods = modules();
        for (int i = 0; i < mods.length; i++) {
            if (!search.isEmpty() && !mods[i].toLowerCase().contains(search.toLowerCase())) continue;
            int ry = y0 + LIST_Y + i * ROW;
            boolean on = isOn(mods[i]);
            DrawableHelper.fill(ms, x0 + 120, ry, x0 + W - 12, ry + 16, 0xFF140b22);
            textRenderer.drawWithShadow(ms, Text.literal(mods[i]), x0 + 128, ry + 4, on ? 0xFFe1bee7 : 0xFFd1c4e9);
            drawToggle(ms, x0 + W - 44, ry + 2, on);
        }
        super.render(ms, mx, my, d);
    }
    @Override public boolean mouseClicked(double mx, double my, int btn) {
        int x0 = (width - W) / 2, y0 = (height - H) / 2;
        searchFocused = mx >= x0 + 120 && mx <= x0 + W - 12 && my >= y0 + 36 && my <= y0 + 54;
        if (searchFocused) return true;
        for (int i = 0; i < CATS.length; i++) {
            int cy = y0 + 42 + i * 28;
            if (mx >= x0 + 6 && mx <= x0 + 104 && my >= cy && my <= cy + 22) { category = CATS[i]; return true; }
        }
        String[] mods = modules();
        for (int i = 0; i < mods.length; i++) {
            int ry = y0 + LIST_Y + i * ROW;
            if (mx >= x0 + 120 && mx <= x0 + W - 12 && my >= ry && my <= ry + 16) { toggle(mods[i]); return true; }
        }
        return super.mouseClicked(mx, my, btn);
    }
    @Override public boolean keyPressed(int k, int s, int m) {
        if (k == 344 || k == 256) { close(); return true; }
        if (searchFocused && k == 259 && !search.isEmpty()) { search = search.substring(0, search.length() - 1); return true; }
        return super.keyPressed(k, s, m);
    }
    @Override public boolean charTyped(char c, int m) {
        if (searchFocused && search.length() < 20) { search += c; return true; }
        return super.charTyped(c, m);
    }
    @Override public boolean shouldPause() { return false; }
}
''', encoding="utf-8")

(mix / "BlockRenderManagerMixin.java").write_text(r'''package ru.astral.client.mixin;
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
import ru.astral.client.AstralClientMod;
@Mixin(BlockRenderManager.class)
public class BlockRenderManagerMixin {
    @Inject(method = "renderBlock", at = @At("HEAD"), cancellable = true)
    private void astralRender(BlockState st, BlockPos pos, BlockView w, MatrixStack ms, VertexConsumer vc, boolean c, Random r, CallbackInfo ci) {
        if (AstralClientMod.xray && !AstralClientMod.isOre(st)) ci.cancel();
    }
}
''', encoding="utf-8")

(mix / "HeldItemRendererMixin.java").write_text(r'''package ru.astral.client.mixin;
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
import ru.astral.client.AstralClientMod;
@Mixin(HeldItemRenderer.class)
public class HeldItemRendererMixin {
    @Inject(method = "renderFirstPersonItem", at = @At("HEAD"))
    private void astralHand(AbstractClientPlayerEntity p, float td, float pt, Hand h, float sw, ItemStack it, float eq, MatrixStack ms, VertexConsumerProvider vc, int li, CallbackInfo ci) {
        if (AstralClientMod.customHand && h == Hand.MAIN_HAND) {
            ms.translate(AstralClientMod.handX, AstralClientMod.handY, AstralClientMod.handZ);
            ms.scale(AstralClientMod.handScale, AstralClientMod.handScale, AstralClientMod.handScale);
        }
    }
}
''', encoding="utf-8")

gradle = shutil.which("gradle") or "gradle"
print("[Astral] gradle build...")
r = subprocess.run(f'"{gradle}" build --no-daemon', shell=True, cwd=root, capture_output=True, text=True)
print((r.stdout or "")[-5000:]); print((r.stderr or "")[-3000:])
if r.returncode != 0: raise SystemExit("Gradle failed")
for jar in (root / "build/libs").glob("*.jar"):
    if "sources" not in jar.name:
        pathlib.Path("astral-client-1.19.4.jar").write_bytes(jar.read_bytes())
        print("[Astral] Saved astral-client-1.19.4.jar"); break
