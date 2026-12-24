/*
 * Planet generation settings (stored per-planet in saves/<save>/planet_<id>.json)
 */
package com.cairn4.moonbase.worlddata;

import com.badlogic.gdx.math.MathUtils;
import com.cairn4.moonbase.Mission;

public class PlanetGenConfig {
    public int seed = 0;
    public String planetType = null;
    public String dayCycleMode = null;
    public String weatherMode = null;
    public int missionDayLength = 0;

    // Terrain noise + bias
    public float altitudeNoise = 0.0f;
    public float altitudeSmoothing = 0.0f;
    public float wetnessNoise = 0.0f;
    public float wetnessSmoothing = 0.0f;
    public float temperatureNoise = 0.0f;
    public float temperatureSmoothing = 0.0f;
    public float altitudeBias = 0.0f;
    public float wetnessBias = 0.0f;
    public float temperatureBias = 0.0f;

    public boolean enableVolcanos = true;
    public boolean enableSamples = true;
    public boolean enableNpcs = true;

    // Dynamic climate
    public float tempDayNightAmplitude = 0.0f;
    public float weatherTempInfluence = 0.0f;
    public float weatherChanceMultiplier = 1.0f;
    public float lightningDelayMultiplier = 1.0f;
    public float meteorRatePerMinute = 0.0f;

    public static PlanetGenConfig randomConfig(Mission m) {
        PlanetGenConfig c = new PlanetGenConfig();
        c.seed = MathUtils.random(10000);
        c.planetType = (m != null && m.planetType != null) ? m.planetType : "default";
        c.dayCycleMode = (m != null && m.dayCycleMode != null) ? m.dayCycleMode.toString() : Mission.dayCycleModes.defaultDay.toString();
        c.weatherMode = (m != null && m.weatherMode != null) ? m.weatherMode.toString() : Mission.weatherModes.normal.toString();
        c.missionDayLength = MathUtils.random(25, 40);

        c.altitudeNoise = MathUtils.random(0.012f, 0.018f);
        c.altitudeSmoothing = MathUtils.random(1.0f, 1.45f);
        c.wetnessNoise = MathUtils.random(0.015f, 0.026f);
        c.wetnessSmoothing = MathUtils.random(0.9f, 1.4f);
        c.temperatureNoise = MathUtils.random(0.008f, 0.015f);
        c.temperatureSmoothing = MathUtils.random(0.8f, 1.3f);
        c.altitudeBias = MathUtils.random(-0.18f, 0.18f);
        c.wetnessBias = MathUtils.random(-0.25f, 0.25f);
        c.temperatureBias = MathUtils.random(-0.22f, 0.22f);

        c.enableVolcanos = MathUtils.randomBoolean(0.7f);
        c.enableSamples = MathUtils.randomBoolean(0.8f);
        c.enableNpcs = MathUtils.randomBoolean(0.7f);
        c.tempDayNightAmplitude = MathUtils.random(0.1f, 0.45f);
        c.weatherTempInfluence = MathUtils.random(0.2f, 0.6f);
        c.weatherChanceMultiplier = MathUtils.random(0.7f, 1.4f);
        c.lightningDelayMultiplier = MathUtils.random(0.7f, 1.5f);
        if (MathUtils.randomBoolean(0.6f)) {
            c.meteorRatePerMinute = MathUtils.random(0.02f, 0.12f);
        } else {
            c.meteorRatePerMinute = 0.0f;
        }
        return c;
    }

    private static String pickDayCycleMode() {
        return Mission.dayCycleModes.defaultDay.toString();
    }

    private static String pickWeatherMode() {
        int r = MathUtils.random(99);
        if (r < 10) return Mission.weatherModes.none.toString();
        if (r < 35) return Mission.weatherModes.low.toString();
        if (r < 85) return Mission.weatherModes.normal.toString();
        return Mission.weatherModes.high.toString();
    }
}
