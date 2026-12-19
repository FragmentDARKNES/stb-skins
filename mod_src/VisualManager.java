package ru.stb.client;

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
