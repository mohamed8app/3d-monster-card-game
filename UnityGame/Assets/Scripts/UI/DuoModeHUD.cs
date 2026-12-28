using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Core;
using MonsterCardGame.Data;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Press-and-Hold trigger placed above the Draw Card button in 2v2 Duo Mode:
    /// Holding displays Partner's hand in the bottom hand bar (zero draw-flight VFX);
    /// releasing immediately restores your own hand.
    /// </summary>
    public class PartnerHandHoldTrigger : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
    {
        public void OnPointerDown(PointerEventData eventData)
        {
            BattleUIManager.Instance?.SetPeekingPartnerHand(true);
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            BattleUIManager.Instance?.SetPeekingPartnerHand(false);
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            BattleUIManager.Instance?.SetPeekingPartnerHand(false);
        }

        private void OnDisable()
        {
            BattleUIManager.Instance?.SetPeekingPartnerHand(false);
        }
    }

    /// <summary>
    /// Compact Open-Arena HUD overlay for 2v2 Tag-Team Duo Mode.
    /// Styled with existing Black Marble & Moon-Silver sprites (zero distortion),
    /// auto-activates ONLY when GameManager.Instance.isDuoMode is true.
    /// Hands remain strictly private & independent per player (public Mana/Aether/Card-Count only).
    /// Provides: Partner Status Strip, Veil Portal (Pass Card / +1 Mana),
    /// Lend Slot Toggle, Environment Lock Badge, and 5 Tactical Marble Pings.
    /// </summary>
    public class DuoModeHUD : MonoBehaviour
    {
        public static DuoModeHUD Instance { get; private set; }

        private GameObject rootPanel;
        private Text partnerStatusText;
        private Text envLockBadgeText;
        private Text lendSlotBtnText;
        private Text portalBtnText;

        private GameObject portalPanel;
        private GameObject pingPanel;
        private GameObject partnerHandHoldBtnObj;
        private Text partnerHandHoldBtnText;

        private float nextRefreshTime = 0f;

        public static void EnsureAndRefresh()
        {
            var ui = BattleUIManager.Instance;
            if (ui == null) return;

            if (Instance == null)
            {
                Canvas canvas = ui.GetComponentInParent<Canvas>();
                if (canvas == null) canvas = FindObjectOfType<Canvas>();
                if (canvas == null) return;

                var go = new GameObject("DuoModeHUD_Root", typeof(RectTransform));
                go.transform.SetParent(canvas.transform, false);
                var rt = go.GetComponent<RectTransform>();
                rt.anchorMin = Vector2.zero;
                rt.anchorMax = Vector2.one;
                rt.offsetMin = Vector2.zero;
                rt.offsetMax = Vector2.zero;

                Instance = go.AddComponent<DuoModeHUD>();
                Instance.BuildUI(go.transform);
            }

            if (Instance.rootPanel != null) Instance.rootPanel.SetActive(true);
            Instance.RefreshNow();
        }

        public static void HideIfExists()
        {
            if (Instance != null && Instance.rootPanel != null)
            {
                Instance.rootPanel.SetActive(false);
                if (Instance.portalPanel != null) Instance.portalPanel.SetActive(false);
                if (Instance.pingPanel != null) Instance.pingPanel.SetActive(false);
                if (Instance.partnerHandHoldBtnObj != null) Instance.partnerHandHoldBtnObj.SetActive(false);
                BattleUIManager.Instance?.SetPeekingPartnerHand(false);
            }
        }

        private void Awake()
        {
            if (Instance == null) Instance = this;
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            bool shouldShow = gm != null && gm.isDuoMode && gm.isMatchStarted &&
                              BattleUIManager.Instance != null && BattleUIManager.Instance.IsBattleScreenVisible;

            if (rootPanel != null && rootPanel.activeSelf != shouldShow)
            {
                rootPanel.SetActive(shouldShow);
                if (!shouldShow)
                {
                    if (portalPanel != null) portalPanel.SetActive(false);
                    if (pingPanel != null) pingPanel.SetActive(false);
                    if (partnerHandHoldBtnObj != null) partnerHandHoldBtnObj.SetActive(false);
                    BattleUIManager.Instance?.SetPeekingPartnerHand(false);
                }
                else
                {
                    EnsurePartnerHandHoldButton();
                }
            }

            if (shouldShow && partnerHandHoldBtnObj == null)
            {
                EnsurePartnerHandHoldButton();
            }
            else if (partnerHandHoldBtnObj != null && partnerHandHoldBtnObj.activeSelf != shouldShow)
            {
                partnerHandHoldBtnObj.SetActive(shouldShow);
            }

            if (shouldShow && Time.unscaledTime >= nextRefreshTime)
            {
                nextRefreshTime = Time.unscaledTime + 0.25f;
                RefreshNow();
            }
        }

        private void BuildUI(Transform parent)
        {
            rootPanel = new GameObject("DuoHUDContainer", typeof(RectTransform));
            rootPanel.transform.SetParent(parent, false);
            var rootRt = rootPanel.GetComponent<RectTransform>();
            rootRt.anchorMin = Vector2.zero;
            rootRt.anchorMax = Vector2.one;
            rootRt.offsetMin = Vector2.zero;
            rootRt.offsetMax = Vector2.zero;

            // Top bar removed per user request — keep screen clean until next Duo HUD adjustments.
            // Only the Press-and-Hold Partner Hand button above the Draw Card button remains active.
            EnsurePartnerHandHoldButton();
        }

        private void EnsurePartnerHandHoldButton()
        {
            if (partnerHandHoldBtnObj != null) return;
            var ui = BattleUIManager.Instance;
            if (ui == null || ui.aetherDrawButton == null) return;

            var btnGo = new GameObject("PartnerHandHoldButton", typeof(RectTransform), typeof(Image), typeof(PartnerHandHoldTrigger));
            btnGo.transform.SetParent(ui.aetherDrawButton.transform, false);
            var rt = btnGo.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(-0.08f, 1.04f);
            rt.anchorMax = new Vector2(1.08f, 1.26f);
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var img = btnGo.GetComponent<Image>();
            if (!MarbleUITheme.ApplySprite(img, MarbleUITheme.MenuBtnNormal, false))
            {
                img.color = new Color(0.10f, 0.16f, 0.24f, 0.96f);
            }
            img.raycastTarget = true;

            var lbl = CreateLabel(btnGo.transform, "Label", "🤝 ALLY HAND", 12,
                new Color(0.86f, 0.95f, 1.0f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var lrt = lbl.GetComponent<RectTransform>();
            lrt.anchorMin = Vector2.zero;
            lrt.anchorMax = Vector2.one;
            lrt.offsetMin = new Vector2(4f, 2f);
            lrt.offsetMax = new Vector2(-4f, -2f);
            lbl.resizeTextForBestFit = true;
            lbl.resizeTextMinSize = 9;
            lbl.resizeTextMaxSize = 13;

            partnerHandHoldBtnObj = btnGo;
            partnerHandHoldBtnText = lbl;
        }

        public void RefreshNow()
        {
            var duo = DuoModeManager.Instance;
            if (duo == null || duo.PartnerSeat == null) return;

            var p = duo.PartnerSeat;
            string leaderTag = p.activeLeader != null ? $" | 👑 {p.activeLeader.name}" : "";
            if (partnerStatusText != null)
            {
                partnerStatusText.text = $"🤝 {p.seatName}  |  💧 {p.currentMana}  |  ✦ {p.power}  |  🃏 {p.hand.Count}/7{leaderTag}";
            }

            if (envLockBadgeText != null)
            {
                envLockBadgeText.text = duo.IsEnvironmentLocked
                    ? $"🔒 ENV LOCK: {duo.environmentLockTurnsRemaining}T"
                    : "🌪️ ENV: OPEN";
            }

            if (lendSlotBtnText != null)
            {
                lendSlotBtnText.text = duo.lentSlotForPartner >= 0
                    ? $"🔒 SLOT {duo.lentSlotForPartner + 1} LENT"
                    : "🔓 LEND SLOT";
            }

            if (portalBtnText != null)
            {
                portalBtnText.text = duo.veilPortalUsedThisTurn
                    ? "🌀 PORTAL USED"
                    : "🌀 PORTAL (2💧)";
            }

            if (partnerHandHoldBtnText != null)
            {
                partnerHandHoldBtnText.text = $"🤝 ALLY ({p.hand.Count})";
            }
        }

        private void OnPortalToggleClicked()
        {
            if (pingPanel != null) pingPanel.SetActive(false);
            if (portalPanel != null) portalPanel.SetActive(!portalPanel.activeSelf);
        }

        private void OnPingToggleClicked()
        {
            if (portalPanel != null) portalPanel.SetActive(false);
            if (pingPanel != null) pingPanel.SetActive(!pingPanel.activeSelf);
        }

        private void OnLendSlotClicked()
        {
            DuoModeManager.Instance?.ToggleLendSlot(out _);
            RefreshNow();
        }

        private void OnPassSelectedCardClicked()
        {
            var gm = GameManager.Instance;
            var ui = BattleUIManager.Instance;
            var duo = DuoModeManager.Instance;
            if (gm == null || duo == null) return;

            CardData cardToPass = ui != null ? ui.SelectedHandCard : null;
            if (cardToPass == null && gm.humanPlayer != null && gm.humanPlayer.hand.Count > 0)
                cardToPass = gm.humanPlayer.hand[0];

            if (!duo.TryVeilPortalPassCard(cardToPass, out string err))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                ui?.LogCombatMessage($"⚠️ [Veil Portal] {err}");
            }
            else
            {
                if (portalPanel != null) portalPanel.SetActive(false);
                RefreshNow();
            }
        }

        private void OnGrantPartnerManaClicked()
        {
            var ui = BattleUIManager.Instance;
            var duo = DuoModeManager.Instance;
            if (duo == null) return;

            if (!duo.TryVeilPortalGrantMana(out string err))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                ui?.LogCombatMessage($"⚠️ [Veil Portal] {err}");
            }
            else
            {
                if (portalPanel != null) portalPanel.SetActive(false);
                RefreshNow();
            }
        }

        private void SendPingAndClose(DuoPingType ping)
        {
            DuoModeManager.Instance?.SendPartnerPing(ping);
            if (pingPanel != null) pingPanel.SetActive(false);
        }

        private static GameObject CreateMarbleBox(
            Transform parent, string name,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
            Vector2 anchoredPos, Vector2 sizeDelta)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = sizeDelta;

            var img = go.GetComponent<Image>();
            if (!MarbleUITheme.ApplySprite(img, MarbleUITheme.ModalWindow, false))
            {
                img.color = new Color(0.06f, 0.08f, 0.11f, 0.94f);
            }
            else
            {
                img.color = new Color(0.95f, 0.97f, 1.0f, 0.96f);
            }
            return go;
        }

        private static Button CreateCompactButton(
            Transform parent, string name, string label,
            Vector2 pos, Vector2 size, Action onClick)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;

            var img = go.GetComponent<Image>();
            if (!MarbleUITheme.ApplySprite(img, MarbleUITheme.MenuBtnNormal, false))
            {
                img.color = new Color(0.14f, 0.18f, 0.24f, 0.96f);
            }

            var btn = go.GetComponent<Button>();
            btn.onClick.AddListener(() => onClick?.Invoke());

            var txt = CreateLabel(go.transform, "Text", label, 12,
                new Color(0.95f, 0.97f, 1.0f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var trt = txt.GetComponent<RectTransform>();
            trt.anchorMin = Vector2.zero;
            trt.anchorMax = Vector2.one;
            trt.offsetMin = new Vector2(4f, 2f);
            trt.offsetMax = new Vector2(-4f, -2f);
            return btn;
        }

        private static Text CreateLabel(
            Transform parent, string name, string text, int fontSize,
            Color color, TextAnchor align, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Text));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;

            var t = go.GetComponent<Text>();
            t.text = text;
            t.fontSize = fontSize;
            t.color = color;
            t.alignment = align;
            t.font = GameBootstrapper.GetFantasyFont() ?? Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            t.raycastTarget = false;
            return t;
        }
    }
}
