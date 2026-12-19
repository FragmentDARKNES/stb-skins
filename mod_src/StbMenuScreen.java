package ru.stb.client;

import net.minecraft.client.gui.DrawableHelper;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.text.Text;

import java.util.Locale;

public class StbMenuScreen extends Screen {
    private static String category = "Combat";
    private static final String[] CATEGORIES = {"Combat", "Movement", "Visuals", "Misc"};
    private static final int W = 520, H = 340, ROW_H = 18, LIST_Y = 58;

    private String search = "";
    private boolean searchFocused = false;
    private String draggingSlider = null;

    public StbMenuScreen() { super(Text.literal("STB CLIENT")); }

    private String[] modules() {
        if (category.equals("Combat")) return new String[]{"Aimbot", "KillAura", "AutoTotem", "ClickTP"};
        if (category.equals("Movement")) return new String[]{"AutoSprint", "AutoJump", "NoFall", "FastPlace"};
        if (category.equals("Visuals")) return new String[]{"Fullbright", "X-Ray", "CustomHand", "CustomSword", "Effect", "Trail", "Triangle", "ESP", "Tracers", "Nametags"};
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
            case "Trail": StbClientMod.trail = !StbClientMod.trail; break;
            case "Triangle": StbClientMod.triangle = !StbClientMod.triangle; break;
            case "ESP": StbClientMod.esp = !StbClientMod.esp; break;
            case "Tracers": StbClientMod.tracers = !StbClientMod.tracers; break;
            case "Nametags": StbClientMod.nametags = !StbClientMod.nametags; break;
            case "HUD": StbClientMod.hud = !StbClientMod.hud; break;
            case "ActiveBinds": StbClientMod.activeBinds = !StbClientMod.activeBinds; break;
            case "PotionHUD": StbClientMod.potionHud = !StbClientMod.potionHud; break;
        }
    }

    private void drawToggle(MatrixStack ms, int x, int y, boolean on) {
        DrawableHelper.fill(ms, x, y, x + 26, y + 12, on ? 0xFF1e8449 : 0xFF15241a);
        DrawableHelper.fill(ms, x + (on ? 14 : 2), y + 2, x + (on ? 24 : 12), y + 10, on ? 0xFF76ff03 : 0xFF6b8f77);
    }

    private void drawSlider(MatrixStack ms, int x, int y, int w, String label, float value, float min, float max) {
        DrawableHelper.fill(ms, x, y, x + w, y + 10, 0xFF0c1810);
        float pct = (value - min) / (max - min);
        DrawableHelper.fill(ms, x, y, x + (int)(w * pct), y + 10, 0xFF2ecc71);
        this.textRenderer.drawWithShadow(ms, Text.literal(label + ": " + String.format(Locale.ROOT, "%.1f", value)), x + 4, y - 10, 0xFFb8d8c2);
    }

    @Override
    public void render(MatrixStack ms, int mx, int my, float d) {
        this.renderBackground(ms);
        int x0 = (this.width - W) / 2;
        int y0 = (this.height - H) / 2;

        DrawableHelper.fill(ms, x0 - 2, y0 - 2, x0 + W + 2, y0 + H + 2, 0x552ecc71);
        DrawableHelper.fill(ms, x0, y0, x0 + W, y0 + H, 0xE6050806);
        DrawableHelper.fill(ms, x0, y0, x0 + W, y0 + 28, 0xFF0c1810);
        DrawableHelper.fill(ms, x0, y0 + 28, x0 + 110, y0 + H, 0xFF09120c);

        this.textRenderer.drawWithShadow(ms, Text.literal("SANTA BARBARA #STB  |  RIGHT SHIFT"), x0 + 12, y0 + 9, 0xFF76ff03);

        long time = System.currentTimeMillis() / 180;
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 10; col++) {
                char ch = ((time + row * 3 + col) % 2 == 0) ? '0' : '1';
                this.textRenderer.drawWithShadow(ms, Text.literal(String.valueOf(ch)),
                        x0 + W - 110 + col * 6, y0 + 6 + row * 7, 0x5500FF00);
            }
        }
        this.textRenderer.drawWithShadow(ms, Text.literal("#S:B"), x0 + W - 108, y0 + 10, 0xFF00FF00);
        this.textRenderer.drawWithShadow(ms, Text.literal("santa_barbara"), x0 + W - 108, y0 + 20, 0xFF00AA00);

        for (int i = 0; i < CATEGORIES.length; i++) {
            int cy = y0 + 42 + i * 28;
            boolean active = CATEGORIES[i].equals(category);
            if (active) DrawableHelper.fill(ms, x0 + 6, cy, x0 + 104, cy + 22, 0xFF143d23);
            DrawableHelper.fill(ms, x0 + 8, cy + 5, x0 + 10, cy + 17, active ? 0xFF76ff03 : 0xFF1e8449);
            this.textRenderer.drawWithShadow(ms, Text.literal(CATEGORIES[i]), x0 + 16, cy + 6, active ? 0xFFffffff : 0xFFb8d8c2);
        }

        DrawableHelper.fill(ms, x0 + 120, y0 + 36, x0 + W - 12, y0 + 54, 0xFF0c1810);
        this.textRenderer.drawWithShadow(ms, Text.literal("Поиск: " + (search.isEmpty() ? "..." : search)), x0 + 126, y0 + 42, 0xFF6b8f77);

        String[] mods = modules();
        for (int i = 0; i < mods.length; i++) {
            if (!search.isEmpty() && !mods[i].toLowerCase().contains(search.toLowerCase())) continue;
            int ry = y0 + LIST_Y + i * ROW_H;
            boolean on = isEnabled(mods[i]);
            DrawableHelper.fill(ms, x0 + 120, ry, x0 + W - 12, ry + 16, 0xFF0c1810);
            this.textRenderer.drawWithShadow(ms, Text.literal(mods[i]), x0 + 128, ry + 4, on ? 0xFF76ff03 : 0xFFb8d8c2);
            drawToggle(ms, x0 + W - 44, ry + 2, on);
        }

        if (category.equals("Visuals") && StbClientMod.customHand) {
            int sx = x0 + 120;
            int sy = y0 + H - 90;
            drawSlider(ms, sx, sy, 160, "Hand Scale", StbClientMod.handScale, 0.1f, 2.0f);
            drawSlider(ms, sx + 170, sy, 160, "Hand X", StbClientMod.handX, -1.0f, 1.0f);
            drawSlider(ms, sx, sy + 24, 160, "Hand Y", StbClientMod.handY, -1.0f, 1.0f);
            drawSlider(ms, sx + 170, sy + 24, 160, "Hand Z", StbClientMod.handZ, -1.0f, 1.0f);
        }

        super.render(ms, mx, my, d);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        int x0 = (this.width - W) / 2;
        int y0 = (this.height - H) / 2;
        searchFocused = false;

        if (mouseX >= x0 + 120 && mouseX <= x0 + W - 12 && mouseY >= y0 + 36 && mouseY <= y0 + 54) {
            searchFocused = true;
            return true;
        }

        for (int i = 0; i < CATEGORIES.length; i++) {
            int cy = y0 + 42 + i * 28;
            if (mouseX >= x0 + 6 && mouseX <= x0 + 104 && mouseY >= cy && mouseY <= cy + 22) {
                category = CATEGORIES[i];
                return true;
            }
        }

        if (category.equals("Visuals") && StbClientMod.customHand) {
            int sx = x0 + 120;
            int sy = y0 + H - 90;
            if (mouseY >= sy - 12 && mouseY <= sy + 12) {
                if (mouseX >= sx && mouseX <= sx + 160) { draggingSlider = "scale"; return true; }
                if (mouseX >= sx + 170 && mouseX <= sx + 330) { draggingSlider = "x"; return true; }
            } else if (mouseY >= sy + 12 && mouseY <= sy + 36) {
                if (mouseX >= sx && mouseX <= sx + 160) { draggingSlider = "y"; return true; }
                if (mouseX >= sx + 170 && mouseX <= sx + 330) { draggingSlider = "z"; return true; }
            }
        }

        String[] mods = modules();
        for (int i = 0; i < mods.length; i++) {
            if (!search.isEmpty() && !mods[i].toLowerCase().contains(search.toLowerCase())) continue;
            int ry = y0 + LIST_Y + i * ROW_H;
            if (mouseX >= x0 + 120 && mouseX <= x0 + W - 12 && mouseY >= ry && mouseY <= ry + 16) {
                toggle(mods[i]);
                return true;
            }
        }

        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX, double dragY) {
        if (draggingSlider != null) {
            int x0 = (this.width - W) / 2;
            int sx = x0 + 120;
            float pct;
            if (draggingSlider.equals("scale")) {
                pct = (float) Math.max(0, Math.min(1, (mouseX - sx) / 160.0));
                StbClientMod.handScale = 0.1f + pct * 1.9f;
            } else if (draggingSlider.equals("x")) {
                pct = (float) Math.max(0, Math.min(1, (mouseX - (sx + 170)) / 160.0));
                StbClientMod.handX = -1.0f + pct * 2.0f;
            } else if (draggingSlider.equals("y")) {
                pct = (float) Math.max(0, Math.min(1, (mouseX - sx) / 160.0));
                StbClientMod.handY = -1.0f + pct * 2.0f;
            } else if (draggingSlider.equals("z")) {
                pct = (float) Math.max(0, Math.min(1, (mouseX - (sx + 170)) / 160.0));
                StbClientMod.handZ = -1.0f + pct * 2.0f;
            }
            return true;
        }
        return super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        draggingSlider = null;
        return super.mouseReleased(mouseX, mouseY, button);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == 344 || keyCode == 256) {
            this.close();
            return true;
        }
        if (searchFocused && keyCode == 259 && !search.isEmpty()) {
            search = search.substring(0, search.length() - 1);
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean charTyped(char chr, int modifiers) {
        if (searchFocused && search.length() < 20) {
            search += chr;
            return true;
        }
        return super.charTyped(chr, modifiers);
    }

    @Override
    public boolean shouldPause() { return false; }
}
