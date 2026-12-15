using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Data;
using MonsterCardGame.UI.VFX;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Drives living, compact, 4-edge rectangular flames emerging evenly from all 4 edges
    /// of the Shared Environment Card Slot whenever an Environment is active — automatically
    /// tinted to each Element's signature color (Fire = Red, Ice = Snow White, Water = Cyan, etc.).
    /// </summary>
    public class EnvironmentSlotVFXController : MonoBehaviour
    {
        public CardStatusParticleVFX frameFireVfx;

        private bool hasActiveEnv = false;
        private string lastElementKey = "";
        private int lastLevel = 0;
        private float activeBlend = 0f;
        private float flareTimer = 0f;
        private Color targetColor = new Color(0.85f, 0.92f, 1.0f, 1f);
        private Color currentColor = new Color(0.85f, 0.92f, 1.0f, 1f);

        private void Awake()
        {
            if (frameFireVfx != null)
            {
                frameFireVfx.envFlameIntensity = 0f;
                frameFireVfx.gameObject.SetActive(false);
            }
        }

        public void SyncEnvironment(EnvironmentCardData env)
        {
            if (env == null)
            {
                hasActiveEnv = false;
                lastElementKey = "";
                lastLevel = 0;
                return;
            }

            string elem = (env.element ?? "").Trim().ToLowerInvariant();
            bool changed = !hasActiveEnv || elem != lastElementKey || env.level != lastLevel;
            hasActiveEnv = true;
            lastElementKey = elem;
            lastLevel = Mathf.Clamp(env.level, 1, 3);
            targetColor = GetElementGlowColor(elem);

            if (changed)
            {
                flareTimer = 0.65f;
                if (activeBlend < 0.05f)
                    currentColor = targetColor;
            }
        }

        public static Color GetElementGlowColor(string elementLower)
        {
            if (string.IsNullOrEmpty(elementLower)) return new Color(0.82f, 0.90f, 1.00f, 1f);

            if (elementLower.Contains("fire") || elementLower.Contains("flame") || elementLower.Contains("pyro"))
                return new Color(1.00f, 0.24f, 0.06f, 1f); // Blazing Red-Orange Fire
            if (elementLower.Contains("ice") || elementLower.Contains("frost") || elementLower.Contains("snow"))
                return new Color(0.95f, 0.98f, 1.00f, 1f); // Pure Luminous Snow White
            if (elementLower.Contains("water") || elementLower.Contains("aqua") || elementLower.Contains("ocean"))
                return new Color(0.14f, 0.78f, 1.00f, 1f); // Vivid Ocean-Cyan
            if (elementLower.Contains("nature") || elementLower.Contains("forest") || elementLower.Contains("leaf"))
                return new Color(0.18f, 0.95f, 0.42f, 1f); // Vibrant Emerald Green
            if (elementLower.Contains("electric") || elementLower.Contains("thunder") || elementLower.Contains("lightning"))
                return new Color(1.00f, 0.88f, 0.20f, 1f); // High-Voltage Electric Gold-Yellow
            if (elementLower.Contains("earth") || elementLower.Contains("stone") || elementLower.Contains("rock"))
                return new Color(0.92f, 0.56f, 0.16f, 1f); // Molten Amber-Bronze Earth
            if (elementLower.Contains("air") || elementLower.Contains("wind") || elementLower.Contains("storm"))
                return new Color(0.62f, 0.94f, 1.00f, 1f); // Silky Sky-Turquoise Wind
            if (elementLower.Contains("light") || elementLower.Contains("holy") || elementLower.Contains("solar"))
                return new Color(1.00f, 0.94f, 0.60f, 1f); // Radiant Solar Gold-White
            if (elementLower.Contains("dark") || elementLower.Contains("shadow") || elementLower.Contains("void"))
                return new Color(0.70f, 0.24f, 1.00f, 1f); // Mystic Royal Violet-Purple

            return new Color(0.82f, 0.90f, 1.00f, 1f);
        }

        private void Update()
        {
            if (frameFireVfx == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt <= 0f) return;

            activeBlend = Mathf.MoveTowards(activeBlend, hasActiveEnv ? 1f : 0f, dt * (hasActiveEnv ? 2.6f : 3.2f));
            if (flareTimer > 0f) flareTimer = Mathf.Max(0f, flareTimer - dt);

            bool show = activeBlend > 0.008f;
            if (frameFireVfx.gameObject.activeSelf != show)
                frameFireVfx.gameObject.SetActive(show);
            if (!show) return;

            currentColor = Color.Lerp(currentColor, targetColor, dt * 6.5f);
            float flare = flareTimer > 0f ? Mathf.Sin((flareTimer / 0.65f) * Mathf.PI) : 0f;
            float levelBoost = lastLevel >= 3 ? 0.12f : (lastLevel == 2 ? 0.06f : 0f);

            frameFireVfx.envFlameColor = Color.Lerp(currentColor, Color.white, flare * 0.25f);
            frameFireVfx.envFlameIntensity = Mathf.Clamp01(activeBlend * (0.90f + levelBoost) + flare * 0.25f);
        }
    }
}
