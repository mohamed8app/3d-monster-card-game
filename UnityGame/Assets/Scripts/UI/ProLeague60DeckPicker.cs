using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Core;

namespace MonsterCardGame.UI
{
    [Serializable]
    public class ProLeagueDeckEntry
    {
        public string id;
        public string league;
        public string category;
        public string displayName;
        public float winRate;
        public int[] cards;

        public string ShortLabel => $"{displayName} ({winRate:0.0}%)";
    }

    [Serializable]
    public class ProLeague60Catalog
    {
        public ProLeagueDeckEntry[] decks;
    }

    /// <summary>
    /// Full-screen 60-Deck Pro League Picker (Core 30 + Open Meta 20 + Meta-Breaker 10)
    /// opened from the Main Menu Active Deck bar.
    /// - 1v1 Mode: Click any of the 60 decks to immediately launch 1v1 vs a random deck from the 60.
    /// - 2v2 Mode: Pick 1 deck for YOU (GREEN) and 1 deck for ALLY (RED); both Enemies are random from the 60; click START 2v2.
    /// </summary>
    public class ProLeague60DeckPicker : MonoBehaviour
    {
        private static ProLeague60DeckPicker _instance;
        private List<ProLeagueDeckEntry> _decks = new List<ProLeagueDeckEntry>();

        private GameObject _modalRoot;
        private bool _is2v2Mode = false;
        private int _selectedPlayerIdx = -1; // GREEN
        private int _selectedAllyIdx = -1;   // RED

        private Button _btnMode1v1;
        private Button _btnMode2v2;
        private Button _btnStart2v2;
        private Text _btnStart2v2Text;
        private Text _statusBannerText;

        private readonly List<Button> _deckButtons = new List<Button>();
        private readonly List<Image> _deckBtnBgs = new List<Image>();
        private readonly List<Outline> _deckBtnOutlines = new List<Outline>();
        private readonly List<Text> _deckBtnLabels = new List<Text>();

        private Action<string> _onMatchLaunched;

        private static readonly Color ColBgBackdrop = new Color(0.02f, 0.03f, 0.05f, 0.94f);
        private static readonly Color ColPanel      = new Color(0.06f, 0.08f, 0.12f, 0.98f);
        private static readonly Color ColCore30     = new Color(0.11f, 0.15f, 0.22f, 0.96f);
        private static readonly Color ColOpen20     = new Color(0.18f, 0.15f, 0.09f, 0.96f);
        private static readonly Color ColBreaker10  = new Color(0.19f, 0.10f, 0.16f, 0.96f);
        private static readonly Color ColGreenYou   = new Color(0.07f, 0.48f, 0.28f, 1.00f);
        private static readonly Color ColGreenEdge  = new Color(0.20f, 0.95f, 0.55f, 1.00f);
        private static readonly Color ColRedAlly    = new Color(0.55f, 0.11f, 0.14f, 1.00f);
        private static readonly Color ColRedEdge    = new Color(1.00f, 0.30f, 0.32f, 1.00f);
        private static readonly Color ColSilverEdge = new Color(0.45f, 0.54f, 0.68f, 0.55f);
        private static readonly Color ColModeActive = new Color(0.14f, 0.42f, 0.72f, 1.00f);
        private static readonly Color ColModeIdle   = new Color(0.12f, 0.14f, 0.20f, 0.95f);

        public static void Open(Transform canvasRoot, Action<string> onMatchLaunched)
        {
            if (_instance == null)
            {
                var go = new GameObject("ProLeague60DeckPicker");
                go.transform.SetParent(canvasRoot, false);
                _instance = go.AddComponent<ProLeague60DeckPicker>();
                _instance.LoadCatalog();
                _instance.BuildUI(canvasRoot);
            }
            _instance._onMatchLaunched = onMatchLaunched;
            _instance._modalRoot.SetActive(true);
            _instance._modalRoot.transform.SetAsLastSibling();
            _instance.RefreshVisuals();
        }

        private void LoadCatalog()
        {
            _decks.Clear();
            var ta = Resources.Load<TextAsset>("Data/pro_league_60_decks");
            if (ta == null || string.IsNullOrEmpty(ta.text))
            {
                Debug.LogError("[ProLeague60] Missing Resources/Data/pro_league_60_decks.json!");
                return;
            }
            var cat = JsonUtility.FromJson<ProLeague60Catalog>(ta.text);
            if (cat != null && cat.decks != null)
            {
                _decks.AddRange(cat.decks);
            }
            Debug.Log($"[ProLeague60] Loaded {_decks.Count} Pro League decks.");
        }

        private void BuildUI(Transform canvasRoot)
        {
            _modalRoot = new GameObject("ProLeague60Modal", typeof(RectTransform), typeof(Image));
            _modalRoot.transform.SetParent(canvasRoot, false);
            var rootRt = _modalRoot.GetComponent<RectTransform>();
            rootRt.anchorMin = Vector2.zero;
            rootRt.anchorMax = Vector2.one;
            rootRt.offsetMin = Vector2.zero;
            rootRt.offsetMax = Vector2.zero;
            _modalRoot.GetComponent<Image>().color = ColBgBackdrop;

            // Main Container Panel
            var panel = new GameObject("Panel", typeof(RectTransform), typeof(Image));
            panel.transform.SetParent(_modalRoot.transform, false);
            var pRt = panel.GetComponent<RectTransform>();
            pRt.anchorMin = new Vector2(0.03f, 0.03f);
            pRt.anchorMax = new Vector2(0.97f, 0.97f);
            pRt.offsetMin = Vector2.zero;
            pRt.offsetMax = Vector2.zero;
            panel.GetComponent<Image>().color = ColPanel;
            var pOut = panel.AddComponent<Outline>();
            pOut.effectColor = new Color(0.65f, 0.74f, 0.88f, 0.45f);
            pOut.effectDistance = new Vector2(2f, -2f);

            // Header Bar (Top 13%)
            var header = new GameObject("Header", typeof(RectTransform), typeof(Image));
            header.transform.SetParent(panel.transform, false);
            var hRt = header.GetComponent<RectTransform>();
            hRt.anchorMin = new Vector2(0f, 0.87f);
            hRt.anchorMax = new Vector2(1f, 1f);
            hRt.offsetMin = Vector2.zero;
            hRt.offsetMax = Vector2.zero;
            header.GetComponent<Image>().color = new Color(0.08f, 0.10f, 0.15f, 0.98f);

            // Title
            var titleTxt = CreateText(header.transform, "Title",
                $"PRO LEAGUE 60 DECKS  ({_decks.Count} Settled: Core 30 | Open 20 | Breaker 10)",
                20, new Color(0.94f, 0.96f, 1f), TextAnchor.MiddleLeft);
            SetAnchors(titleTxt.rectTransform, 0.015f, 0.48f, 0.44f, 0.96f);

            // Mode Toggle Buttons: 1v1 & 2v2
            _btnMode1v1 = CreateFlatButton(header.transform, "BtnMode1v1", "1v1 SOLO", 16, ColModeActive, () =>
            {
                _is2v2Mode = false;
                _selectedAllyIdx = -1;
                RefreshVisuals();
            });
            SetAnchors(_btnMode1v1.GetComponent<RectTransform>(), 0.46f, 0.50f, 0.58f, 0.92f);

            _btnMode2v2 = CreateFlatButton(header.transform, "BtnMode2v2", "2v2 DUO", 16, ColModeIdle, () =>
            {
                _is2v2Mode = true;
                RefreshVisuals();
            });
            SetAnchors(_btnMode2v2.GetComponent<RectTransform>(), 0.59f, 0.50f, 0.71f, 0.92f);

            // Start 2v2 Button
            _btnStart2v2 = CreateFlatButton(header.transform, "BtnStart2v2", "START 2v2", 16, ColGreenYou, OnClickStart2v2);
            SetAnchors(_btnStart2v2.GetComponent<RectTransform>(), 0.725f, 0.50f, 0.885f, 0.92f);
            _btnStart2v2Text = _btnStart2v2.GetComponentInChildren<Text>();

            // Close Button
            var btnClose = CreateFlatButton(header.transform, "BtnClose", "CLOSE", 15, new Color(0.45f, 0.14f, 0.16f, 0.95f), () =>
            {
                _modalRoot.SetActive(false);
            });
            SetAnchors(btnClose.GetComponent<RectTransform>(), 0.90f, 0.50f, 0.985f, 0.92f);

            // Status / Instruction Strip (bottom half of header)
            _statusBannerText = CreateText(header.transform, "StatusBanner", "", 14, new Color(0.84f, 0.90f, 0.98f), TextAnchor.MiddleLeft);
            SetAnchors(_statusBannerText.rectTransform, 0.015f, 0.04f, 0.985f, 0.44f);

            // ScrollView for the 60 Deck Buttons (Bottom 87%)
            var scrollObj = new GameObject("ScrollView", typeof(RectTransform), typeof(ScrollRect), typeof(Image));
            scrollObj.transform.SetParent(panel.transform, false);
            var sRt = scrollObj.GetComponent<RectTransform>();
            sRt.anchorMin = new Vector2(0.01f, 0.015f);
            sRt.anchorMax = new Vector2(0.99f, 0.86f);
            sRt.offsetMin = Vector2.zero;
            sRt.offsetMax = Vector2.zero;
            scrollObj.GetComponent<Image>().color = new Color(0.04f, 0.05f, 0.08f, 0.95f);

            var viewport = new GameObject("Viewport", typeof(RectTransform), typeof(Image), typeof(Mask));
            viewport.transform.SetParent(scrollObj.transform, false);
            SetAnchors(viewport.GetComponent<RectTransform>(), 0f, 0f, 1f, 1f);
            viewport.GetComponent<Image>().color = new Color(1f, 1f, 1f, 0.02f);
            viewport.GetComponent<Mask>().showMaskGraphic = false;

            var content = new GameObject("Content", typeof(RectTransform), typeof(GridLayoutGroup), typeof(ContentSizeFitter));
            content.transform.SetParent(viewport.transform, false);
            var cRt = content.GetComponent<RectTransform>();
            cRt.anchorMin = new Vector2(0f, 1f);
            cRt.anchorMax = new Vector2(1f, 1f);
            cRt.pivot = new Vector2(0.5f, 1f);
            cRt.offsetMin = Vector2.zero;
            cRt.offsetMax = Vector2.zero;

            var grid = content.GetComponent<GridLayoutGroup>();
            grid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            grid.constraintCount = 5;
            grid.cellSize = new Vector2(335f, 66f);
            grid.spacing = new Vector2(10f, 9f);
            grid.padding = new RectOffset(14, 14, 12, 16);
            grid.childAlignment = TextAnchor.UpperCenter;

            var fitter = content.GetComponent<ContentSizeFitter>();
            fitter.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            var sr = scrollObj.GetComponent<ScrollRect>();
            sr.viewport = viewport.GetComponent<RectTransform>();
            sr.content = cRt;
            sr.horizontal = false;
            sr.vertical = true;
            sr.scrollSensitivity = 45f;

            // Populate all 60 Deck Buttons
            _deckButtons.Clear();
            _deckBtnBgs.Clear();
            _deckBtnOutlines.Clear();
            _deckBtnLabels.Clear();

            for (int i = 0; i < _decks.Count; i++)
            {
                int idx = i;
                var d = _decks[i];
                Color baseCol = GetLeagueBaseColor(d.league);

                var btnObj = new GameObject($"DeckBtn_{i:00}_{d.id}", typeof(RectTransform), typeof(Image), typeof(Button));
                btnObj.transform.SetParent(content.transform, false);
                var img = btnObj.GetComponent<Image>();
                img.color = baseCol;
                var outl = btnObj.AddComponent<Outline>();
                outl.effectColor = ColSilverEdge;
                outl.effectDistance = new Vector2(1.5f, -1.5f);

                var btn = btnObj.GetComponent<Button>();
                btn.targetGraphic = img;
                btn.onClick.AddListener(() => OnDeckClicked(idx));

                var lbl = CreateText(btnObj.transform, "Label", "", 14, Color.white, TextAnchor.MiddleCenter);
                SetAnchors(lbl.rectTransform, 0.03f, 0.06f, 0.97f, 0.94f);
                lbl.supportRichText = true;
                lbl.resizeTextForBestFit = true;
                lbl.resizeTextMinSize = 10;
                lbl.resizeTextMaxSize = 15;

                _deckButtons.Add(btn);
                _deckBtnBgs.Add(img);
                _deckBtnOutlines.Add(outl);
                _deckBtnLabels.Add(lbl);
            }
        }

        private static Color GetLeagueBaseColor(string league)
        {
            if (league == "open20") return ColOpen20;
            if (league == "breaker10") return ColBreaker10;
            return ColCore30;
        }

        private void OnDeckClicked(int idx)
        {
            if (idx < 0 || idx >= _decks.Count) return;

            if (!_is2v2Mode)
            {
                // 1v1 Mode: Immediately pick random opponent from the 60 and start match!
                _selectedPlayerIdx = idx;
                int oppIdx = PickRandomIndexExcluding(idx, -1);
                Launch1v1Match(_decks[idx], _decks[oppIdx]);
                return;
            }

            // 2v2 Mode: GREEN = YOU, RED = ALLY
            if (_selectedPlayerIdx == idx)
            {
                _selectedPlayerIdx = -1;
            }
            else if (_selectedAllyIdx == idx)
            {
                _selectedAllyIdx = -1;
            }
            else if (_selectedPlayerIdx < 0)
            {
                _selectedPlayerIdx = idx;
            }
            else if (_selectedAllyIdx < 0)
            {
                _selectedAllyIdx = idx;
            }
            else
            {
                // Both already chosen -> update Ally (RED)
                _selectedAllyIdx = idx;
            }
            RefreshVisuals();
        }

        private void OnClickStart2v2()
        {
            if (!_is2v2Mode) return;
            if (_selectedPlayerIdx < 0 || _selectedAllyIdx < 0) return;

            int e1 = PickRandomIndexExcluding(-1, -1);
            int e2 = PickRandomIndexExcluding(e1, -1);
            Launch2v2Match(_decks[_selectedPlayerIdx], _decks[_selectedAllyIdx], _decks[e1], _decks[e2]);
        }

        private int PickRandomIndexExcluding(int ex1, int ex2)
        {
            if (_decks.Count <= 1) return 0;
            for (int tries = 0; tries < 32; tries++)
            {
                int r = UnityEngine.Random.Range(0, _decks.Count);
                if (r != ex1 && r != ex2) return r;
            }
            for (int i = 0; i < _decks.Count; i++)
                if (i != ex1 && i != ex2) return i;
            return 0;
        }

        private void Launch1v1Match(ProLeagueDeckEntry playerDeck, ProLeagueDeckEntry enemyDeck)
        {
            if (GameManager.Instance != null)
            {
                GameManager.Instance.ConfigureProLeague60Match(false, playerDeck, null, enemyDeck, null);
            }
            _modalRoot.SetActive(false);
            _onMatchLaunched?.Invoke($"1v1: {playerDeck.displayName}");
        }

        private void Launch2v2Match(ProLeagueDeckEntry playerDeck, ProLeagueDeckEntry allyDeck, ProLeagueDeckEntry enemy1, ProLeagueDeckEntry enemy2)
        {
            if (GameManager.Instance != null)
            {
                GameManager.Instance.ConfigureProLeague60Match(true, playerDeck, allyDeck, enemy1, enemy2);
            }
            _modalRoot.SetActive(false);
            _onMatchLaunched?.Invoke($"2v2: {playerDeck.displayName} + {allyDeck.displayName}");
        }

        private void RefreshVisuals()
        {
            _btnMode1v1.GetComponent<Image>().color = !_is2v2Mode ? ColModeActive : ColModeIdle;
            _btnMode2v2.GetComponent<Image>().color = _is2v2Mode ? ColModeActive : ColModeIdle;
            _btnStart2v2.gameObject.SetActive(_is2v2Mode);

            if (!_is2v2Mode)
            {
                _statusBannerText.text =
                    "1v1 MODE: Click any of the 60 decks to start immediately vs a RANDOM opponent from the 60 (opponent name shown in battle).   [Blue = Core 30 | Gold = Open 20 | Purple = Breaker 10]";
            }
            else
            {
                string youTxt = _selectedPlayerIdx >= 0 ? $"<color=#4ADE80>{_decks[_selectedPlayerIdx].ShortLabel}</color>" : "<color=#94A3B8>Pick 1st deck (GREEN)</color>";
                string allyTxt = _selectedAllyIdx >= 0 ? $"<color=#F87171>{_decks[_selectedAllyIdx].ShortLabel}</color>" : "<color=#94A3B8>Pick 2nd deck (RED)</color>";
                _statusBannerText.supportRichText = true;
                _statusBannerText.text = $"2v2 MODE — YOU (GREEN): {youTxt}   |   ALLY (RED): {allyTxt}   |   ENEMIES: 2 Random from 60";

                bool ready = (_selectedPlayerIdx >= 0 && _selectedAllyIdx >= 0);
                _btnStart2v2.interactable = ready;
                _btnStart2v2.GetComponent<Image>().color = ready ? ColGreenYou : new Color(0.18f, 0.20f, 0.25f, 0.85f);
                if (_btnStart2v2Text != null)
                    _btnStart2v2Text.text = ready ? "START 2v2 MATCH" : "PICK GREEN + RED";
            }

            for (int i = 0; i < _decks.Count; i++)
            {
                var d = _decks[i];
                bool isYou = (i == _selectedPlayerIdx);
                bool isAlly = (_is2v2Mode && i == _selectedAllyIdx);

                if (isYou)
                {
                    _deckBtnBgs[i].color = ColGreenYou;
                    _deckBtnOutlines[i].effectColor = ColGreenEdge;
                    _deckBtnOutlines[i].effectDistance = new Vector2(2.5f, -2.5f);
                }
                else if (isAlly)
                {
                    _deckBtnBgs[i].color = ColRedAlly;
                    _deckBtnOutlines[i].effectColor = ColRedEdge;
                    _deckBtnOutlines[i].effectDistance = new Vector2(2.5f, -2.5f);
                }
                else
                {
                    _deckBtnBgs[i].color = GetLeagueBaseColor(d.league);
                    _deckBtnOutlines[i].effectColor = ColSilverEdge;
                    _deckBtnOutlines[i].effectDistance = new Vector2(1.2f, -1.2f);
                }

                string wrCol = d.winRate >= 55f ? "#4ADE80" : (d.winRate < 43f ? "#FCA5A5" : "#E2E8F0");
                string badge = isYou ? " <color=#86EFAC>[YOU]</color>" : (isAlly ? " <color=#FCA5A5>[ALLY]</color>" : "");
                _deckBtnLabels[i].text = $"<b>{d.displayName}</b>{badge}\n<color={wrCol}>WR: {d.winRate:0.0}%</color>";
            }
        }

        private static void SetAnchors(RectTransform rt, float xMin, float yMin, float xMax, float yMax)
        {
            rt.anchorMin = new Vector2(xMin, yMin);
            rt.anchorMax = new Vector2(xMax, yMax);
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        private static Text CreateText(Transform parent, string name, string text, int fontSize, Color color, TextAnchor align)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Text));
            go.transform.SetParent(parent, false);
            var t = go.GetComponent<Text>();
            t.text = text;
            t.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            t.fontSize = fontSize;
            t.color = color;
            t.alignment = align;
            t.raycastTarget = false;
            return t;
        }

        private static Button CreateFlatButton(Transform parent, string name, string label, int fontSize, Color bg, Action onClick)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            go.transform.SetParent(parent, false);
            var img = go.GetComponent<Image>();
            img.color = bg;
            var btn = go.GetComponent<Button>();
            btn.targetGraphic = img;
            btn.onClick.AddListener(() => onClick?.Invoke());
            var txt = CreateText(go.transform, "Text", label, fontSize, Color.white, TextAnchor.MiddleCenter);
            SetAnchors(txt.rectTransform, 0.04f, 0.05f, 0.96f, 0.95f);
            txt.fontStyle = FontStyle.Bold;
            return btn;
        }
    }
}
