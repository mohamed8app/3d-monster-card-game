using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Data;
using MonsterCardGame.Core;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Provides flicker-free Hover, Selection, and Drag & Drop by keeping the root raycast/layout RectTransform
    /// completely stationary inside the HorizontalLayoutGroup while animating only the non-raycast child VisualRoot.
    /// </summary>
    public class DraggableCard : MonoBehaviour, IBeginDragHandler, IDragHandler, IEndDragHandler, IPointerClickHandler, IPointerDownHandler, IPointerEnterHandler, IPointerExitHandler
    {
        public CardData cardData;
        [NonSerialized] public int renderedEffectiveCost = -1;
        private Transform originalParent;
        private int originalSiblingIndex;
        private Canvas rootCanvas;
        private RectTransform rectTransform;
        private RectTransform visualRoot;
        private CanvasGroup canvasGroup;
        private Outline cardOutline;
        private Color defaultOutlineColor = Color.gray;

        private bool isHovered = false;
        private bool isSelected = false;
        private bool isDragging = false;
        private int dragHandGeneration = -1;

        private float targetVisualY = 0f;
        private float targetVisualScale = 1.0f;

        private struct DimGraphicEntry
        {
            public Graphic graphic;
            public Color baseColor;
        }
        private readonly List<DimGraphicEntry> dimGraphics = new List<DimGraphicEntry>();
        private float currentDimFactor = 1.0f;

        // Burn-Risk Warning VFX (shown ONLY on the far-right oldest card hand[0] when hand is full 7/7!)
        // Uses the real hand-painted burning ember frame (vfx_card_burn_char_frame.png) cropped tightly to the exact card border (zero oversized red box!)
        private bool isBurnRiskWarning = false;
        private RawImage burnRiskGlowImg;
        private static Texture2D s_burnRiskFrameTex;

        public void SetBurnRiskWarning(bool active)
        {
            isBurnRiskWarning = active;
            if (active)
            {
                EnsureBurnRiskGlowCreated();
                if (burnRiskGlowImg != null && !burnRiskGlowImg.gameObject.activeSelf)
                    burnRiskGlowImg.gameObject.SetActive(true);
            }
            else if (burnRiskGlowImg != null && burnRiskGlowImg.gameObject.activeSelf)
            {
                burnRiskGlowImg.gameObject.SetActive(false);
            }
        }

        private void EnsureBurnRiskGlowCreated()
        {
            if (burnRiskGlowImg != null) return;
            Transform host = visualRoot != null ? visualRoot : transform;
            if (s_burnRiskFrameTex == null)
                s_burnRiskFrameTex = Resources.Load<Texture2D>("StatusVFX/vfx_card_burn_char_frame");
            if (s_burnRiskFrameTex == null) return;

            var go = new GameObject("HandBurnRiskEmberFrame", typeof(RectTransform), typeof(RawImage));
            go.transform.SetParent(host, false);
            go.transform.SetAsLastSibling();
            var rt = go.GetComponent<RectTransform>();
            // Strictly flush with the exact card dimensions — NEVER larger than the card!
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            burnRiskGlowImg = go.GetComponent<RawImage>();
            burnRiskGlowImg.texture = s_burnRiskFrameTex;
            // Crop outer transparent margin of vfx_card_burn_char_frame so the painted smoldering rim hugs the exact card edges
            burnRiskGlowImg.uvRect = new Rect(0.08f, 0.06f, 0.84f, 0.88f);
            burnRiskGlowImg.color = new Color(1.0f, 0.94f, 0.88f, 0.86f);
            burnRiskGlowImg.raycastTarget = false;
        }

        public void Setup(CardData data, Canvas canvas)
        {
            cardData = data;
            rootCanvas = canvas;
            rectTransform = GetComponent<RectTransform>();

            Transform visTr = transform.Find("VisualRoot");
            if (visTr != null)
            {
                visualRoot = visTr.GetComponent<RectTransform>();
                Transform haloTr = visTr.Find("LeaderMedallionHalo");
                cardOutline = haloTr != null ? haloTr.GetComponent<Outline>() : visTr.GetComponent<Outline>();
            }
            else
            {
                visualRoot = rectTransform;
                cardOutline = GetComponent<Outline>();
            }

            if (cardOutline != null)
            {
                defaultOutlineColor = cardOutline.effectColor;
            }

            canvasGroup = gameObject.GetComponent<CanvasGroup>();
            if (canvasGroup == null)
            {
                canvasGroup = gameObject.AddComponent<CanvasGroup>();
            }

            // Ensure all child graphics inside VisualRoot do not intercept pointer raycasts
            DisableChildRaycasts();
            CacheDimGraphics();
            UpdateVisualState();
            UpdateManaDim(true);
        }

        private void CacheDimGraphics()
        {
            dimGraphics.Clear();
            if (visualRoot == null) return;
            var allGraphics = visualRoot.GetComponentsInChildren<Graphic>(true);
            foreach (var g in allGraphics)
            {
                if (g == null) continue;
                if (g.GetComponent<Mask>() != null) continue;
                if (g.color.a <= 0.02f) continue;
                dimGraphics.Add(new DimGraphicEntry { graphic = g, baseColor = g.color });
            }
        }

        private void UpdateManaDim(bool instant)
        {
            if (cardData == null || dimGraphics.Count == 0) return;

            bool unplayable = false;
            var gm = GameManager.Instance;
            if (gm != null && gm.humanPlayer != null && !gm.isSimulatorMode && !gm.isCoachReplayMode)
            {
                int effCost = gm.humanPlayer.GetEffectiveCardCost(cardData);
                unplayable = effCost > gm.humanPlayer.currentMana;

                // Dim monsters the same way when all 6 allied board slots are occupied
                if (!unplayable && cardData.cardType == CardType.Monster && gm.humanPlayer.slots != null)
                {
                    bool hasEmptySlot = false;
                    var slots = gm.humanPlayer.slots;
                    for (int i = 0; i < slots.Length; i++)
                    {
                        if (slots[i] != null && !slots[i].IsOccupied)
                        {
                            hasEmptySlot = true;
                            break;
                        }
                    }
                    if (!hasEmptySlot) unplayable = true;
                }
            }

            // Keep unplayable cards consistently dimmed (even when hovered/selected) until Mana & slot allow play
            float targetDim = unplayable ? 0.64f : 1.0f;
            float nextDim = instant
                ? targetDim
                : Mathf.Lerp(currentDimFactor, targetDim, Time.unscaledDeltaTime * 12f);

            if (!instant && Mathf.Abs(nextDim - currentDimFactor) < 0.002f) return;
            currentDimFactor = nextDim;

            for (int i = 0; i < dimGraphics.Count; i++)
            {
                var entry = dimGraphics[i];
                if (entry.graphic == null) continue;
                Color b = entry.baseColor;
                entry.graphic.color = new Color(b.r * currentDimFactor, b.g * currentDimFactor, b.b * currentDimFactor, b.a);
            }
        }

        private void DisableChildRaycasts()
        {
            var rootImg = GetComponent<Image>();
            var allGraphics = GetComponentsInChildren<Graphic>(true);
            foreach (var g in allGraphics)
            {
                if (g != null && g != rootImg)
                {
                    g.raycastTarget = false;
                }
            }
            if (rootImg != null)
            {
                rootImg.raycastTarget = true;
            }
        }

        private void Update()
        {
            UpdateManaDim(false);
            if (isBurnRiskWarning && burnRiskGlowImg != null && burnRiskGlowImg.gameObject.activeSelf)
            {
                float t = Time.unscaledTime;
                float flicker = 0.5f + 0.5f * Mathf.Sin(t * 4.2f) * 0.72f + 0.28f * Mathf.Sin(t * 11.5f);
                float a = Mathf.Lerp(0.62f, 0.96f, Mathf.Clamp01(flicker));
                float warm = Mathf.Lerp(0.86f, 1.0f, Mathf.Clamp01(flicker));
                burnRiskGlowImg.color = new Color(1.0f, warm, warm * 0.90f, a);
            }
            if (isDragging || visualRoot == null || visualRoot == rectTransform) return;

            if (isSelected)
            {
                targetVisualY = UILayoutProfile.Current.handSelectedLiftY;
                targetVisualScale = 1.06f;
            }
            else if (isHovered)
            {
                targetVisualY = 10f;
                targetVisualScale = 1.035f;
            }
            else
            {
                targetVisualY = 0f;
                targetVisualScale = 1.0f;
            }

            Vector3 curScale = visualRoot.localScale;
            if (Mathf.Abs(curScale.x - targetVisualScale) > 0.001f)
            {
                float newScale = Mathf.Lerp(curScale.x, targetVisualScale, Time.unscaledDeltaTime * 18f);
                visualRoot.localScale = new Vector3(newScale, newScale, 1f);
            }

            Vector2 curPos = visualRoot.anchoredPosition;
            if (Mathf.Abs(curPos.y - targetVisualY) > 0.05f)
            {
                float newY = Mathf.Lerp(curPos.y, targetVisualY, Time.unscaledDeltaTime * 18f);
                visualRoot.anchoredPosition = new Vector2(0f, newY);
            }
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            if (eventData != null && eventData.button == PointerEventData.InputButton.Right) return;
            if (BattleUIManager.Instance != null && cardData != null)
            {
                BattleUIManager.Instance.ShowCardDetails(cardData);
            }
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            if (isDragging || isHovered) return;
            isHovered = true;
            UpdateVisualState();
            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardHover();
            if (BattleUIManager.Instance != null && cardData != null)
            {
                BattleUIManager.Instance.ShowCardDetails(cardData);
            }
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            if (isDragging || !isHovered) return;
            isHovered = false;
            UpdateVisualState();
        }

        public void OnPointerClick(PointerEventData eventData)
        {
            if (isDragging) return;

            // Right Click: Direct card sacrifice for +1 Power & +1 Mana
            if (eventData.button == PointerEventData.InputButton.Right)
            {
                if (BattleUIManager.Instance != null && cardData != null)
                {
                    BattleUIManager.Instance.SacrificeCardDirectly(cardData, transform.position);
                }
                return;
            }

            bool isMobile = UILayoutProfile.IsMobile;

            // Mobile: Double-Tap is strictly dedicated to inspecting card details (NO accidental casting/summoning!).
            // Playing ANY card on Mobile is mandatory Drag-and-Drop onto the arena/slot.
            if (isMobile)
            {
                if (eventData.clickCount >= 2 && BattleUIManager.Instance != null && cardData != null)
                {
                    BattleUIManager.Instance.ShowCardDetails(cardData);
                    BattleUIManager.Instance.OpenMobileInspectPopup();
                    return;
                }
                if (BattleUIManager.Instance != null && cardData != null)
                {
                    BattleUIManager.Instance.OnCardSelectedInHand(cardData);
                }
                return;
            }

            // Desktop (PC): Double Left Click plays Spell / Environment / Leader / Covenant,
            // AND auto-summons Monster/Barrier if ONLY 1 empty slot remains on the player's board!
            if (eventData.clickCount >= 2 && cardData != null)
            {
                if (cardData.cardType == CardType.Monster)
                {
                    int loneSlot = FindSingleEmptyPlayerSlot();
                    if (loneSlot >= 0 && TrySummonToSlot(loneSlot))
                    {
                        Destroy(gameObject);
                        return;
                    }
                }
                else
                {
                    bool played = false;
                    if (cardData.cardType == CardType.Spell) played = TryCastSpell();
                    else if (cardData.cardType == CardType.Environment) played = TryActivateEnvironment();
                    else if (cardData.cardType == CardType.Leader) played = TrySummonLeader();
                    else if (cardData.cardType == CardType.Covenant) played = TryActivateCovenant();
                    if (played)
                    {
                        Destroy(gameObject);
                        return;
                    }
                    if (cardData.cardType == CardType.Spell && BattleUIManager.Instance != null && BattleUIManager.Instance.IsSelectingSpellTarget)
                    {
                        return;
                    }
                }
            }

            // Left Click (PC): Select card in hand and display details in Left Inspector
            if (BattleUIManager.Instance != null && cardData != null)
            {
                BattleUIManager.Instance.OnCardSelectedInHand(cardData);
            }
        }

        public void SetSelected(bool selected)
        {
            if (isSelected == selected) return;
            isSelected = selected;
            UpdateVisualState();
        }

        private void UpdateVisualState()
        {
            if (cardOutline != null)
            {
                if (isSelected)
                {
                    cardOutline.effectColor = new Color(0.45f, 0.76f, 0.92f, 0.95f);
                }
                else if (isHovered)
                {
                    cardOutline.effectColor = new Color(0.76f, 0.82f, 0.90f, 0.90f);
                }
                else
                {
                    cardOutline.effectColor = defaultOutlineColor;
                }
            }
        }

        public void OnBeginDrag(PointerEventData eventData)
        {
            var gm = GameManager.Instance;
            if (cardData == null || gm == null || !gm.CanHumanTakeAction)
                return;

            isDragging = true;
            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSelect();
            originalParent = transform.parent;
            originalSiblingIndex = transform.GetSiblingIndex();
            dragHandGeneration = BattleUIManager.Instance != null ? BattleUIManager.Instance.HandRenderGeneration : -1;

            gm.CancelAutoEndTurn();
            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.CloseMobileInspectPopup();
                BattleUIManager.Instance.SetDraggingCard(this);
            }

            if (visualRoot != null && visualRoot != rectTransform)
            {
                visualRoot.anchoredPosition = Vector2.zero;
                visualRoot.localScale = Vector3.one;
            }

            if (canvasGroup != null)
            {
                canvasGroup.blocksRaycasts = false;
                canvasGroup.alpha = 0.65f;
            }

            // Preserve the exact live card scale while dragging (no shrink jump from hand to board!)
            transform.localScale = (originalParent != null) ? originalParent.localScale : Vector3.one;

            if (rootCanvas == null)
            {
                rootCanvas = GetComponentInParent<Canvas>();
            }

            Transform dragParent = BattleUIManager.Instance != null
                ? BattleUIManager.Instance.GetBattleTransientLayer()
                : (rootCanvas != null ? rootCanvas.transform : null);
            if (dragParent != null)
            {
                transform.SetParent(dragParent, true);
                transform.SetAsLastSibling();
            }

            if (BattleUIManager.Instance != null)
            {
                if (!isSelected)
                {
                    BattleUIManager.Instance.OnCardSelectedInHand(cardData);
                }
                else if (cardData != null && cardData.cardType == CardType.Monster)
                {
                    BattleUIManager.Instance.HighlightAvailableSlots(true);
                }
            }
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (!isDragging) return;
            float fingerOffset = UILayoutProfile.Current.dragFingerOffsetY;
            if (fingerOffset > 0f && rootCanvas != null)
            {
                fingerOffset *= rootCanvas.scaleFactor;
            }
            transform.position = eventData.position + new Vector2(0f, fingerOffset);
            if (BattleUIManager.Instance != null && BattleUIManager.Instance.playerGraveyardAnchor != null)
            {
                bool overGraveyard = RectTransformUtility.RectangleContainsScreenPoint(
                    BattleUIManager.Instance.playerGraveyardAnchor,
                    eventData.position,
                    eventData.pressEventCamera);
                BattleUIManager.Instance.HighlightSacrificeDropZone(true, overGraveyard);
            }
        }

        public void OnEndDrag(PointerEventData eventData)
        {
            if (!isDragging) return;
            isDragging = false;

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.SetDraggingCard(null);
                BattleUIManager.Instance.HighlightAvailableSlots(false);
            }

            if (canvasGroup != null)
            {
                canvasGroup.blocksRaycasts = true;
                canvasGroup.alpha = 1.0f;
            }
            transform.localScale = Vector3.one;

            bool handled = false;
            bool triedDirectSlot = false;

            // Direct check against PlayerSacrificeGraveyard bounds (fast & forgiving on mobile touchscreens!)
            if (BattleUIManager.Instance != null && BattleUIManager.Instance.playerGraveyardAnchor != null &&
                RectTransformUtility.RectangleContainsScreenPoint(
                    BattleUIManager.Instance.playerGraveyardAnchor,
                    eventData.position,
                    eventData.pressEventCamera))
            {
                if (BattleUIManager.Instance.SacrificeCardDirectly(cardData, transform.position))
                {
                    Destroy(gameObject);
                    return;
                }
            }

            // 1. Raycast elements under cursor
            var results = new List<RaycastResult>();
            if (EventSystem.current != null)
            {
                EventSystem.current.RaycastAll(eventData, results);
            }

            foreach (var hit in results)
            {
                if (hit.gameObject.name.Contains("Sacrifice"))
                {
                    if (BattleUIManager.Instance != null)
                    {
                        if (BattleUIManager.Instance.SacrificeCardDirectly(cardData, transform.position))
                        {
                            Destroy(gameObject);
                            return;
                        }
                        break;
                    }
                }

                if (cardData.cardType == CardType.Monster)
                {
                    var slotView = hit.gameObject.GetComponentInParent<SlotView>();
                    if (slotView != null && slotView.isPlayerSide)
                    {
                        triedDirectSlot = true;
                        handled = TrySummonToSlot(slotView.slotIndex);
                        if (handled) break;
                    }
                }
                else if (cardData.cardType == CardType.Spell)
                {
                    var slotView = hit.gameObject.GetComponentInParent<SlotView>();
                    if (slotView != null)
                    {
                        triedDirectSlot = true;
                        handled = TryCastSpell(slotView.slotIndex, slotView.isPlayerSide);
                        if (handled || (BattleUIManager.Instance != null && BattleUIManager.Instance.IsSelectingSpellTarget)) break;
                    }
                }
                else if (cardData.cardType == CardType.Environment)
                {
                    if (hit.gameObject.name.Contains("SharedEnvSlot") || hit.gameObject.name.Contains("SharedEnvCardSlot"))
                    {
                        handled = TryActivateEnvironment();
                        if (handled) break;
                    }
                }
                else if (cardData.cardType == CardType.Leader)
                {
                    if (hit.gameObject.name.Contains("PlayerLeaderSlot") ||
                        hit.gameObject.name.Contains("PlayerLeaderCardSlot") ||
                        hit.gameObject.name.Contains("PlayerSpirit"))
                    {
                        handled = TrySummonLeader();
                        if (handled) break;
                    }
                }
            }

            // 2. If dragged above the hand dock (normalized threshold works on BOTH 720x324 preview & 4K screens!)
            float arenaDropMinY = Screen.height * 0.23f;
            if (!handled && !(triedDirectSlot && cardData.cardType == CardType.Spell) && eventData.position.y > arenaDropMinY)
            {
                if (cardData.cardType == CardType.Spell)
                {
                    handled = TryCastSpell();
                }
                else if (cardData.cardType == CardType.Environment)
                {
                    handled = TryActivateEnvironment();
                }
                else if (cardData.cardType == CardType.Leader)
                {
                    handled = TrySummonLeader();
                }
                else if (cardData.cardType == CardType.Covenant)
                {
                    handled = TryActivateCovenant();
                }
                else if (cardData.cardType == CardType.Monster)
                {
                    // Only 1 empty slot left on the board -> auto-summon into that lone slot when dropped anywhere on the battlefield!
                    int loneSlot = FindSingleEmptyPlayerSlot();
                    if (loneSlot >= 0)
                    {
                        handled = TrySummonToSlot(loneSlot);
                    }
                }
            }

            // 3. Proximity snap distance for monster drops near player slots (ONLY when dragged above hand dock so horizontal hand-reordering never misfires!)
            if (!handled && !triedDirectSlot && eventData.position.y > arenaDropMinY && cardData.cardType == CardType.Monster && BattleUIManager.Instance != null)
            {
                for (int i = 0; i < BattleUIManager.Instance.playerSlotViews.Length; i++)
                {
                    var sv = BattleUIManager.Instance.playerSlotViews[i];
                    if (sv != null)
                    {
                        float dist = Vector2.Distance(eventData.position, sv.transform.position);
                        if (dist < 160f)
                        {
                            handled = TrySummonToSlot(i);
                            break;
                        }
                    }
                }
            }

            // 4. Safely return card to hand only if hand was not rebuilt during drag (prevents phantom duplicate cards!)
            if (!handled)
            {
                var gm = GameManager.Instance;
                var ui = BattleUIManager.Instance;
                bool canReturn = originalParent != null
                    && ui != null
                    && dragHandGeneration == ui.HandRenderGeneration
                    && gm != null
                    && gm.humanPlayer != null
                    && gm.humanPlayer.hand != null
                    && gm.humanPlayer.hand.Contains(cardData)
                    && originalParent.childCount < gm.humanPlayer.hand.Count;

                if (canReturn)
                {
                    // Hand Drag-to-Reorder: if released horizontally inside the hand tray, place at exact target slot & sync PlayerState.hand!
                    int targetSiblingIdx = Mathf.Clamp(originalSiblingIndex, 0, originalParent.childCount);
                    bool reordered = false;
                    float handReorderMaxY = Screen.height * 0.28f;
                    if (eventData.position.y <= handReorderMaxY && originalParent.childCount > 0)
                    {
                        int insertIdx = 0;
                        for (int ci = 0; ci < originalParent.childCount; ci++)
                        {
                            var sib = originalParent.GetChild(ci);
                            if (sib != null && eventData.position.x > sib.position.x)
                            {
                                insertIdx = ci + 1;
                            }
                        }
                        targetSiblingIdx = Mathf.Clamp(insertIdx, 0, originalParent.childCount);
                        reordered = (targetSiblingIdx != originalSiblingIndex);
                    }

                    transform.SetParent(originalParent, false);
                    transform.SetSiblingIndex(targetSiblingIdx);
                    if (reordered)
                    {
                        ui.ReorderPlayerHandCard(cardData, targetSiblingIdx);
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSelect();
                    }
                    else
                    {
                        ui.RefreshHandBurnRiskVisuals();
                    }
                    LayoutRebuilder.ForceRebuildLayoutImmediate(originalParent as RectTransform);
                    UpdateVisualState();
                    gm.EvaluateAutoEndTurn();
                }
                else
                {
                    Destroy(gameObject);
                    gm?.EvaluateAutoEndTurn();
                }
            }
            else
            {
                Destroy(gameObject);
            }
        }

        private int FindSingleEmptyPlayerSlot()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null || gm.humanPlayer.slots == null) return -1;
            int found = -1;
            int emptyCount = 0;
            int slotCap = Mathf.Min(6, gm.humanPlayer.slots.Length);
            for (int i = 0; i < slotCap; i++)
            {
                if (gm.humanPlayer.slots[i] != null && !gm.humanPlayer.slots[i].IsOccupied)
                {
                    emptyCount++;
                    found = i;
                    if (emptyCount > 1) return -1;
                }
            }
            return emptyCount == 1 ? found : -1;
        }

        private bool TrySummonToSlot(int slotIndex)
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.CanHumanTakeAction) return false;

            Vector3 dropPos = transform.position;
            if (gm.humanPlayer.SummonMonster(cardData, slotIndex, gm.currentTurn))
            {
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.OnPlayerMonsterSummoned(cardData, slotIndex, dropPos, true);
                }
                return true;
            }
            else
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (BattleUIManager.Instance != null)
                {
                    string reason = !string.IsNullOrEmpty(gm.humanPlayer.lastSummonFailReason)
                        ? gm.humanPlayer.lastSummonFailReason
                        : $"Cannot summon monster to Slot {slotIndex + 1} (Check Mana & slot availability).";
                    BattleUIManager.Instance.LogCombatMessage($"❌ {reason}");
                    BattleUIManager.Instance.ShowBanner($"⚠️ {reason}", new Color(0.95f, 0.35f, 0.35f));
                }
                return false;
            }
        }

        private bool TryCastSpell(int explicitSlot = -1, bool explicitIsAlly = false)
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.CanHumanTakeAction) return false;

            if (BattleUIManager.Instance != null)
            {
                return BattleUIManager.Instance.TryStartSpellCast(cardData, transform.position, explicitSlot, explicitIsAlly);
            }
            return gm.CastSpell(gm.humanPlayer, gm.aiPlayer, cardData, explicitSlot, -1, explicitIsAlly);
        }

        private bool TryActivateEnvironment()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.CanHumanTakeAction) return false;

            Vector3 startPos = transform.position;
            bool success = gm.PlayEnvironmentCard(gm.humanPlayer, cardData);
            if (success && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.LaunchPlayerUtilityCardFlight(cardData, startPos);
                BattleUIManager.Instance.DeselectHandCards();
            }
            return success;
        }

        private bool TrySummonLeader()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.CanHumanTakeAction) return false;

            Vector3 startPos = transform.position;
            bool success = gm.PlayLeaderCard(gm.humanPlayer, cardData);
            if (success && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.LaunchPlayerUtilityCardFlight(cardData, startPos);
                BattleUIManager.Instance.DeselectHandCards();
            }
            return success;
        }

        private bool TryActivateCovenant()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.CanHumanTakeAction) return false;

            Vector3 startPos = transform.position;
            bool success = gm.PlayCovenantCard(gm.humanPlayer, cardData);
            if (success && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.LaunchPlayerUtilityCardFlight(cardData, startPos);
                BattleUIManager.Instance.DeselectHandCards();
            }
            return success;
        }
    }
}
