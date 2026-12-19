package ru.stb.client;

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
        // FastPlace на 1.19.4 без прямого доступа к itemUseCooldown:
        // оставлен как переключатель в меню, без изменения клиентского поля.
    }
}
