using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Core;
using MonsterCardGame.Data;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Compact Open-Arena HUD overlay for 2v2 Tag-Team Duo Mode.
    /// Styled with existing Black Marble & Moon-Silver sprites (zero distortion),
    /// auto-activates ONLY when GameManager.Instance.isDuoMode is true.
    /// Provides: Partner Status Bar, Partner Hand Peek, Veil Portal (Pass Card / +1 Mana),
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

        private GameObject peekPanel;
        private Transform peekCardsContainer;
        private GameObject portalPanel;
        private GameObject pingPanel;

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
                if (Instance.peekPanel != null) Instance.peekPanel.SetActive(false);
                if (Instance.portalPanel != null) Instance.portalPanel.SetActive(false);
                if (Instance.pingPanel != null) Instance.pingPanel.SetActive(false);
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
                    if (peekPanel != null) peekPanel.SetActive(false);
                    if (portalPanel != null) portalPanel.SetActive(false);
                    if (pingPanel != null) pingPanel.SetActive(false);
                }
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

            // 1. Compact Top-Right Partner Strip (never blocks the 6 slots or hand)
            var bar = CreateMarbleBox(rootPanel.transform, "PartnerStatusBar",
                new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f),
                new Vector2(-18f, -14f), new Vector2(540f, 94f));

            partnerStatusText = CreateLabel(bar.transform, "PartnerStatusText",
                "🤝 ALLY AI (A2)  |  💧 0  |  ✦ 0  |  🃏 0/7  |  SLOTS 4–6",
                14, new Color(0.86f, 0.94f, 1.0f), TextAnchor.MiddleLeft,
                new Vector2(14f, 22f), new Vector2(510f, 28f));

            envLockBadgeText = CreateLabel(bar.transform, "EnvLockBadge",
                "", 12, new Color(0.98f, 0.84f, 0.44f), TextAnchor.MiddleRight,
                new Vector2(-14f, 22f), new Vector2(190f, 24f));

            // Action Buttons Row inside the Partner Bar
            CreateCompactButton(bar.transform, "BtnPeek", "👁️ PEEK", new Vector2(-192f, -20f), new Vector2(118f, 34f),
                OnPeekClicked);

            var portalBtn = CreateCompactButton(bar.transform, "BtnPortal", "🌀 PORTAL (2💧)", new Vector2(-60f, -20f), new Vector2(138f, 34f),
                OnPortalToggleClicked);
            portalBtnText = portalBtn.GetComponentInChildren<Text>();

            var lendBtn = CreateCompactButton(bar.transform, "BtnLend", "🔓 LEND SLOT", new Vector2(76f, -20f), new Vector2(124f, 34f),
                OnLendSlotClicked);
            lendSlotBtnText = lendBtn.GetComponentInChildren<Text>();

            CreateCompactButton(bar.transform, "BtnPing", "💬 PING", new Vector2(198f, -20f), new Vector2(106f, 34f),
                OnPingToggleClicked);

            // 2. Partner Hand Peek Popup (toggled via PEEK)
            peekPanel = CreateMarbleBox(rootPanel.transform, "PartnerPeekPopup",
                new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f),
                new Vector2(-18f, -114f), new Vector2(540f, 168f));

            CreateLabel(peekPanel.transform, "PeekTitle", "🤝 AI PARTNER HAND (CLICK CARD TO INSPECT)", 13,
                new Color(0.94f, 0.88f, 0.72f), TextAnchor.MiddleCenter,
                new Vector2(0f, 64f), new Vector2(500f, 24f));

            var cardsHost = new GameObject("PeekCardsRow", typeof(RectTransform), typeof(HorizontalLayoutGroup));
            cardsHost.transform.SetParent(peekPanel.transform, false);
            var hrt = cardsHost.GetComponent<RectTransform>();
            hrt.anchorMin = new Vector2(0.5f, 0.5f);
            hrt.anchorMax = new Vector2(0.5f, 0.5f);
            hrt.anchoredPosition = new Vector2(0f, -12f);
            hrt.sizeDelta = new Vector2(512f, 118f);
            var hlg = cardsHost.GetComponent<HorizontalLayoutGroup>();
            hlg.spacing = 6f;
            hlg.childAlignment = TextAnchor.MiddleCenter;
            hlg.childControlWidth = true;
            hlg.childControlHeight = true;
            hlg.childForceExpandWidth = true;
            hlg.childForceExpandHeight = true;
            peekCardsContainer = cardsHost.transform;
            peekPanel.SetActive(false);

            // 3. Veil Portal Popup (toggled via PORTAL)
            portalPanel = CreateMarbleBox(rootPanel.transform, "VeilPortalPopup",
                new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f),
                new Vector2(-18f, -114f), new Vector2(460f, 118f));

            CreateLabel(portalPanel.transform, "PortalTitle", "🌀 VEIL PORTAL (1x PER TURN — COSTS 2💧)", 13,
                new Color(0.46f, 0.84f, 1.0f), TextAnchor.MiddleCenter,
                new Vector2(0f, 36f), new Vector2(430f, 24f));

            CreateCompactButton(portalPanel.transform, "BtnPassCard", "📨 PASS SELECTED CARD (2💧)",
                new Vector2(-108f, -12f), new Vector2(204f, 40f), OnPassSelectedCardClicked);

            CreateCompactButton(portalPanel.transform, "BtnGrantMana", "⚡ +1 PARTNER MANA (2💧)",
                new Vector2(108f, -12f), new Vector2(204f, 40f), OnGrantPartnerManaClicked);
            portalPanel.SetActive(false);

            // 4. Tactical Marble Ping Strip (5 Non-Toxic Pings)
            pingPanel = CreateMarbleBox(rootPanel.transform, "PingWheelPopup",
                new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f),
                new Vector2(-18f, -114f), new Vector2(540f, 78f));

            CreateCompactButton(pingPanel.transform, "PingFocus", "🎯 FOCUS", new Vector2(-212f, 0f), new Vector2(98f, 40f),
                () => SendPingAndClose(DuoPingType.FocusTarget));
            CreateCompactButton(pingPanel.transform, "PingGuard", "🛡️ GUARD", new Vector2(-106f, 0f), new Vector2(98f, 40f),
                () => SendPingAndClose(DuoPingType.GuardHere));
            CreateCompactButton(pingPanel.transform, "PingAssist", "🔮 ASSIST", new Vector2(0f, 0f), new Vector2(98f, 40f),
                () => SendPingAndClose(DuoPingType.NeedAssist));
            CreateCompactButton(pingPanel.transform, "PingTrap", "⏳ TRAP", new Vector2(106f, 0f), new Vector2(98f, 40f),
                () => SendPingAndClose(DuoPingType.HoldTrap));
            CreateCompactButton(pingPanel.transform, "PingGG", "👏 GG", new Vector2(212f, 0f), new Vector2(98f, 40f),
                () => SendPingAndClose(DuoPingType.Respect));
            pingPanel.SetActive(false);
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

            if (peekPanel != null && peekPanel.activeSelf)
            {
                RebuildPartnerPeekCards();
            }
        }

        private void RebuildPartnerPeekCards()
        {
            if (peekCardsContainer == null) return;
            for (int i = peekCardsContainer.childCount - 1; i >= 0; i--)
                Destroy(peekCardsContainer.GetChild(i).gameObject);

            var duo = DuoModeManager.Instance;
            if (duo == null || duo.PartnerSeat == null || duo.PartnerSeat.hand.Count == 0)
            {
                CreateLabel(peekCardsContainer, "EmptyHand", "(Partner hand is empty)", 13,
                    new Color(0.75f, 0.78f, 0.82f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(240f, 32f));
                return;
            }

            foreach (var card in duo.PartnerSeat.hand)
            {
                if (card == null) continue;
                var cRef = card;
                var item = new GameObject($"PeekCard_{card.id}", typeof(RectTransform), typeof(Image), typeof(Button));
                item.transform.SetParent(peekCardsContainer, false);
                var img = item.GetComponent<Image>();
                img.color = new Color(0.09f, 0.11f, 0.15f, 0.96f);

                var btn = item.GetComponent<Button>();
                btn.onClick.AddListener(() => BattleUIManager.Instance?.ShowCardDetails(cRef));

                string shortName = card.name != null && card.name.Length > 13 ? card.name.Substring(0, 12) + "…" : (card.name ?? "Card");
                string typeTag = card.cardType == CardType.Monster ? $"⚔️{card.atk}/🛡️{card.def}" : card.cardType.ToString();
                var lbl = CreateLabel(item.transform, "Lbl", $"[{card.cost}💧]\n{shortName}\n{typeTag}", 11,
                    new Color(0.92f, 0.95f, 1.0f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
                var lrt = lbl.GetComponent<RectTransform>();
                lrt.anchorMin = Vector2.zero;
                lrt.anchorMax = Vector2.one;
                lrt.offsetMin = new Vector2(3f, 3f);
                lrt.offsetMax = new Vector2(-3f, -3f);
            }
        }

        private void OnPeekClicked()
        {
            if (portalPanel != null) portalPanel.SetActive(false);
            if (pingPanel != null) pingPanel.SetActive(false);
            if (peekPanel != null)
            {
                peekPanel.SetActive(!peekPanel.activeSelf);
                if (peekPanel.activeSelf) RebuildPartnerPeekCards();
            }
        }

        private void OnPortalToggleClicked()
        {
            if (peekPanel != null) peekPanel.SetActive(false);
            if (pingPanel != null) pingPanel.SetActive(false);
            if (portalPanel != null) portalPanel.SetActive(!portalPanel.activeSelf);
        }

        private void OnPingToggleClicked()
        {
            if (peekPanel != null) peekPanel.SetActive(false);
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
