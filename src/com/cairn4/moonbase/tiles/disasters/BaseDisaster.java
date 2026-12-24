/*
 * Decompiled with CFR 0.152.
 */
package com.cairn4.moonbase.tiles.disasters;

import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.graphics.Color;
import com.cairn4.moonbase.MultiplayerNetworkHelper;
import com.cairn4.moonbase.NetworkHelper;
import com.cairn4.moonbase.Server;
import com.cairn4.moonbase.World;
import com.cairn4.moonbase.tiles.BaseModule;

public class BaseDisaster {
    BaseModule base;
    float repairTime;
    public Types type;
    Color originalColor;
    Color originalLightColor;

    public BaseDisaster(BaseModule base) {
        this.base = base;
        try {
            if (!MultiplayerNetworkHelper.suppressDisasterNetSync
                    && Server.getActiveServer() != null
                    && base != null
                    && base.world != null
                    && base.world.gameScreen != null
                    && base.world.gameState == World.GameStates.playing) {
                NetworkHelper.sendPayload(base.world.gameScreen, "BASE_DISASTER:" + base.worldX + ":" + base.worldY + ":1");
            }
        } catch (Exception ignored) {}
    }

    public void update(float delta) {
    }

    public void fix() {
        Gdx.app.log("MewnBase", this.getClass().getSimpleName() + ".fix() on " + this.base.getClass().getSimpleName());
        this.base.removeDisaster();
        try {
            if (!MultiplayerNetworkHelper.suppressDisasterNetSync
                    && this.base != null
                    && this.base.world != null
                    && this.base.world.gameScreen != null) {
                NetworkHelper.sendPayload(this.base.world.gameScreen, "BASE_DISASTER:" + this.base.worldX + ":" + this.base.worldY + ":0");
            }
        } catch (Exception ignored) {}
    }

    public void dispose() {
    }

    public static enum Types {
        airLoss,
        fire,
        electrical,
        solar;

    }
}

