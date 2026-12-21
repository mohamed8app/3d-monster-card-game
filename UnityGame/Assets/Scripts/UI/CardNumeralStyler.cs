using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Custom BaseMeshEffect that transforms plain Unity UI Text numerals into crisp AAA game card numbers:
    /// - 8-direction thick circular dark outline (much cleaner & rounder than Unity's 4-corner Outline)
    /// - Deep grounding drop shadow
    /// - Subtle top-to-bottom metallic bevel gradient (preserves Green/Red/Gold buff & debuff tinting!)
    /// - Automatically adapts outline thickness for PC (16:9) vs Mobile (20:9) via UILayoutProfile.
    /// </summary>
    [DisallowMultipleComponent]
    public class CardNumeralStyleEffect : BaseMeshEffect
    {
        public float outlineThickness = 1.65f;
        public float dropShadowOffsetY = -1.9f;
        public Color outlineColor = new Color(0.02f, 0.02f, 0.04f, 0.98f);
        public bool enableMetallicGradient = true;

        private static readonly Vector2[] s_ringDirs =
        {
            new Vector2( 1.000f,  0.000f),
            new Vector2( 0.707f,  0.707f),
            new Vector2( 0.000f,  1.000f),
            new Vector2(-0.707f,  0.707f),
            new Vector2(-1.000f,  0.000f),
            new Vector2(-0.707f, -0.707f),
            new Vector2( 0.000f, -1.000f),
            new Vector2( 0.707f, -0.707f),
        };

        private readonly List<UIVertex> _verts = new List<UIVertex>(128);
        private readonly List<UIVertex> _outVerts = new List<UIVertex>(1280);

        public override void ModifyMesh(VertexHelper vh)
        {
            if (!IsActive() || vh == null || vh.currentVertCount == 0) return;

            _verts.Clear();
            vh.GetUIVertexStream(_verts);
            int baseCount = _verts.Count;
            if (baseCount == 0) return;

            _outVerts.Clear();
            int needed = baseCount * 10;
            if (_outVerts.Capacity < needed) _outVerts.Capacity = needed;

            bool isMob = UILayoutProfile.IsMobile;
            float thick = outlineThickness * (isMob ? 1.48f : 1.0f);
            float shadowY = (isMob ? dropShadowOffsetY * 1.30f : dropShadowOffsetY) - thick * 0.45f;
            Color32 outCol32 = outlineColor;

            // 1. Deep drop shadow pass
            Color32 shadowCol32 = new Color32(0, 0, 0, (byte)Mathf.RoundToInt(outlineColor.a * (isMob ? 245f : 225f)));
            AppendOffsetPass(_verts, _outVerts, 0f, shadowY, shadowCol32);

            // 2. Smooth 8-direction circular outline passes
            for (int d = 0; d < s_ringDirs.Length; d++)
            {
                AppendOffsetPass(_verts, _outVerts, s_ringDirs[d].x * thick, s_ringDirs[d].y * thick, outCol32);
            }

            // 3. Main face pass with subtle top-to-bottom metallic bevel gradient
            if (enableMetallicGradient)
            {
                // Measure vertical bounds of glyphs so gradient spans cleanly from top to bottom
                float minY = float.MaxValue;
                float maxY = float.MinValue;
                for (int i = 0; i < baseCount; i++)
                {
                    float y = _verts[i].position.y;
                    if (y < minY) minY = y;
                    if (y > maxY) maxY = y;
                }
                float spanY = Mathf.Max(1f, maxY - minY);

                float topBoost = isMob ? 0.34f : 0.24f;
                float botShade = isMob ? 0.90f : 0.82f;
                for (int i = 0; i < baseCount; i++)
                {
                    UIVertex v = _verts[i];
                    float t = Mathf.Clamp01((v.position.y - minY) / spanY); // 0 = bottom, 1 = top
                    Color c = v.color;
                    Color topC = Color.Lerp(c, Color.white, topBoost);
                    Color botC = new Color(c.r * botShade, c.g * botShade, c.b * Mathf.Min(1f, botShade + 0.03f), c.a);
                    Color finalC = Color.Lerp(botC, topC, t);
                    finalC.a = c.a;
                    v.color = finalC;
                    _outVerts.Add(v);
                }
            }
            else
            {
                _outVerts.AddRange(_verts);
            }

            vh.Clear();
            vh.AddUIVertexTriangleStream(_outVerts);
        }

        private static void AppendOffsetPass(List<UIVertex> src, List<UIVertex> dst, float ox, float oy, Color32 col)
        {
            int count = src.Count;
            for (int i = 0; i < count; i++)
            {
                UIVertex v = src[i];
                Vector3 p = v.position;
                p.x += ox;
                p.y += oy;
                v.position = p;
                byte a = (byte)((v.color.a * col.a) / 255);
                v.color = new Color32(col.r, col.g, col.b, a);
                dst.Add(v);
            }
        }
    }

    /// <summary>
    /// Centralized styler & smart digit-count fitter for static card numerals (Cost, ATK, DEF)
    /// across Board Tokens, Hand Cards, and Mobile (20:9) vs Desktop (16:9).
    /// Solves 1/2/3-digit fitting (e.g. 138 DEF stays 100% inside the riveted socket!) and optical centering.
    /// </summary>
    public static class CardNumeralStyler
    {
        public enum SlotKind
        {
            StatSocket = 0,   // Bottom-Left ATK / Bottom-Right DEF circles
            CostMedallion = 1 // Top-Center or Bottom-Center Mana Cost medallion
        }

        private static Font s_boldNumeralFont;

        public static Font GetNumeralFont()
        {
            if (s_boldNumeralFont == null)
            {
                // Bold classic serif numerals already bundled in Resources/Fonts (crisp on PC + Android!)
                s_boldNumeralFont = Resources.Load<Font>("Fonts/NotoNaskhArabic-Bold");
                if (s_boldNumeralFont == null)
                    s_boldNumeralFont = GameBootstrapper.GetFont();
            }
            return s_boldNumeralFont;
        }

        /// <summary>
        /// Configures a Text component with the AAA card numeral font, 8-dir circular outline,
        /// metallic gradient, safe centered rect, and smart platform sizing.
        /// </summary>
        public static void StyleCardNumeral(Text txt, SlotKind kind = SlotKind.StatSocket)
        {
            if (txt == null) return;

            txt.font = GetNumeralFont();
            txt.fontStyle = FontStyle.Normal; // NotoNaskhArabic-Bold is natively Bold (zero fake-bold blur!)
            txt.alignment = TextAnchor.MiddleCenter;
            txt.resizeTextForBestFit = false;
            txt.horizontalOverflow = HorizontalWrapMode.Overflow;
            txt.verticalOverflow = VerticalWrapMode.Overflow;
            txt.raycastTarget = false;

            // Widened centered box so 3-digit numbers never clip
            if (txt.rectTransform != null)
            {
                txt.rectTransform.sizeDelta = kind == SlotKind.CostMedallion
                    ? new Vector2(34f, 26f)
                    : new Vector2(36f, 26f);
            }

            // Remove plain weak Shadow / Outline so our smooth 8-dir effect handles everything cleanly
            var oldShadow = txt.GetComponent<Shadow>();
            if (oldShadow != null && !(oldShadow is Outline)) Object.Destroy(oldShadow);
            var oldOutline = txt.GetComponent<Outline>();
            if (oldOutline != null) Object.Destroy(oldOutline);

            var fx = txt.GetComponent<CardNumeralStyleEffect>();
            if (fx == null) fx = txt.gameObject.AddComponent<CardNumeralStyleEffect>();
            fx.outlineThickness = kind == SlotKind.CostMedallion ? 1.55f : 1.70f;
            fx.dropShadowOffsetY = -1.8f;
            fx.outlineColor = new Color(0.02f, 0.02f, 0.05f, 0.98f);
            fx.enableMetallicGradient = true;

            ApplyFormattedNumber(txt, txt.text, kind);
        }

        /// <summary>
        /// Updates the displayed numeral text and applies Smart Digit-Count Scaling (1 / 2 / 3+ digits)
        /// + PC vs Mobile (UILayoutProfile) size boost so even 3-digit Barrier DEF (e.g. 138) fits cleanly inside its circle!
        /// </summary>
        public static void ApplyFormattedNumber(Text txt, string value, SlotKind kind = SlotKind.StatSocket)
        {
            if (txt == null) return;
            string s = value ?? "";
            if (txt.text != s) txt.text = s;

            bool isMob = UILayoutProfile.IsMobile;
            int len = s.Length;

            int size;
            float scaleX = 1.0f;
            float scaleY = 1.0f;

            if (kind == SlotKind.CostMedallion)
            {
                if (len <= 1)      { size = isMob ? 23 : 16; scaleX = 1.00f; }
                else if (len == 2) { size = isMob ? 20 : 14; scaleX = 0.94f; }
                else               { size = isMob ? 16 : 12; scaleX = 0.85f; }
            }
            else // StatSocket (ATK / DEF)
            {
                if (len <= 1)      { size = isMob ? 25 : 18; scaleX = 1.00f; }
                else if (len == 2) { size = isMob ? 22 : 16; scaleX = 0.94f; }
                else               { size = isMob ? 18 : 13; scaleX = 0.85f; } // Crisp & clearly legible even on phone screens!
            }

            txt.fontSize = size;
            if (txt.rectTransform != null)
            {
                txt.rectTransform.localScale = new Vector3(scaleX, scaleY, 1f);
            }
        }
    }
}
