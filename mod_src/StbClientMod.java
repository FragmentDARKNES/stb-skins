package ru.stb.client;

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
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

public class StbClientMod implements ClientModInitializer {
    public static KeyBinding openMenu;
    public static KeyBinding keyClickTP;
    public static KeyBinding keyXRay;

    public static boolean aimbot = false;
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
