using System.Collections;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Core;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// In-game showcase for the twelve spell VFX archetypes.
    /// Opens the battle board in sandbox mode, populates it with real cards and plays
    /// each effect at its real target position.
    /// </summary>
    public class SpellVFXGallery : MonoBehaviour
    {
        private static SpellVFXGallery _instance;

        private static readonly string[] Names =
        {
            "DAMAGE", "LEADER STRIKE", "AOE SWEEP", "BUFF", "HEAL", "DRAW",
            "MANA", "SUMMON", "SWAP", "COUNTER", "EXECUTE", "UTILITY",
        };

        private static readonly string[] Hints =
        {
            "Homing bolts from the caster, impact burst and a damage number on the struck unit.",
            "Charge-up, a beam into the enemy commander and a heavy red screen pulse.",
            "A shockwave sweeps the enemy row, popping every unit in sequence.",
            "Golden rings, rising motes and a stat gain popup over the ally.",
            "Green rings at the feet and restorative motes rising over the leader.",
            "Cards arc from the deck into the hand with luminous trails.",
            "An aether orb rises from the deck and pulses into the mana crystal.",
            "Rune circle, light pillar and a materialisation burst on the empty slot.",
            "Both cards physically trade places on mirrored arcs.",
            "The board dims, a counter seal rises and shatters.",
            "A guillotine blade drops, then a red slash and EXECUTED popup.",
            "Twin counter-rotating seals and a cleanse sweep across the board.",
        };

        private static readonly Color[] Colors =
        {
            new Color(0.44f, 0.72f, 1.00f),
            new Color(1.00f, 0.35f, 0.43f),
            new Color(0.56f, 0.90f, 1.00f),
            new Color(1.00f, 0.81f, 0.42f),
            new Color(0.49f, 1.00f, 0.66f),
            new Color(0.71f, 0.55f, 1.00f),
            new Color(0.35f, 0.72f, 1.00f),
            new Color(0.37f, 0.95f, 0.82f),
            new Color(0.78f, 0.55f, 1.00f),
            new Color(1.00f, 0.82f, 0.40f),
            new Color(1.00f, 0.35f, 0.48f),
            new Color(0.81f, 0.85f, 1.00f),
        };

        private RectTransform root;
        private RectTransform vfxLayer;
        private SpellVFXSystem vfx;
        private Text infoText;
        private Text slowLabel;
        private bool built;
        private bool playingAll;
        private SpellVFXKind currentKind = SpellVFXKind.Damage;

        private static int pendingShot = -1;
        private static string pendingShotPath = "";
        private static bool pendingDemo;
        private static string recordDir = "";
        private bool recording;

        // Time (seconds after Play) at which each archetype looks best in a still.
        private static readonly float[] ShotHolds =
        {
            0.55f, 0.66f, 0.64f, 0.45f, 0.45f, 0.42f,
            0.42f, 0.72f, 0.42f, 0.62f, 0.55f, 0.55f,
        };

        // --------------------------------------------------------------- bootstrap

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void ScanCommandLine()
        {
            var args = System.Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i];
                if (a.StartsWith("-vfxshot="))
                {
                    int v;
                    if (int.TryParse(a.Substring(9), out v)) pendingShot = v;
                    var auto = new GameObject("SpellVFVAutoShot");
                    DontDestroyOnLoad(auto);
                    auto.AddComponent<SpellVFVAutoShot>();
                }
                else if (a.StartsWith("-vfxout="))
                {
                    pendingShotPath = a.Substring(8).Trim('"');
                }
                else if (a == "-vfxdemo")
                {
                    pendingDemo = true;
                    var auto = new GameObject("SpellVFVAutoShot");
                    DontDestroyOnLoad(auto);
                    auto.AddComponent<SpellVFVAutoShot>();
                }
                else if (a.StartsWith("-vfxrecord="))
                {
                    pendingDemo = true;
                    recordDir = a.Substring(11).Trim('"');
                    var auto = new GameObject("SpellVFVAutoShot");
                    DontDestroyOnLoad(auto);
                    auto.AddComponent<SpellVFVAutoShot>();
                }
            }
        }

        public static void Open()
        {
            Application.runInBackground = true;
            var gallery = CardGalleryUIManager.Instance;
            if (gallery != null) gallery.OpenCardSimulator();
            if (CardSimulatorManager.Instance != null) CardSimulatorManager.Instance.ExitSimulatorUI();

            var ui = BattleUIManager.Instance;
            if (ui == null || ui.cardFlightLayer == null) return;

            var canvas = ui.cardFlightLayer.GetComponentInParent<Canvas>();
            if (canvas == null) return;

            if (_instance == null)
            {
                var go = new GameObject("SpellVFXGallery", typeof(RectTransform));
                go.transform.SetParent(canvas.transform, false);
                var rt = (RectTransform)go.transform;
                rt.anchorMin = Vector2.zero;
                rt.anchorMax = Vector2.one;
                rt.sizeDelta = Vector2.zero;
                rt.anchoredPosition = Vector2.zero;
                _instance = go.AddComponent<SpellVFXGallery>();
            }

            _instance.gameObject.SetActive(true);
            _instance.transform.SetAsLastSibling();
            _instance.Build();
            _instance.StartCoroutine(_instance.OpenRoutine());
        }

        private IEnumerator OpenRoutine()
        {
            Debug.Log("[SpellVFX] OpenRoutine shot=" + pendingShot);
            yield return null;
            yield return null;
            SetupBoard();

            if (pendingShot >= 0)
            {
                int kind = Mathf.Clamp(pendingShot, 0, 11);
                yield return new WaitForSecondsRealtime(2.6f);
                Play((SpellVFXKind)kind);
                yield return new WaitForSecondsRealtime(ShotHolds[kind]);
                if (vfx != null) vfx.Speed = 0f;

                yield return new WaitForEndOfFrame();
                yield return new WaitForEndOfFrame();

                string path = string.IsNullOrEmpty(pendingShotPath)
                    ? System.IO.Path.Combine(Application.persistentDataPath, "vfxshot_" + kind + ".png")
                    : pendingShotPath;
                ScreenCapture.CaptureScreenshot(path);
                Debug.Log("[SpellVFX] Frozen on " + kind + " screenshot=" + path);
                yield return new WaitForSecondsRealtime(1.2f);
                Application.Quit();
            }
            else if (pendingDemo)
            {
                StartCoroutine(DemoRoutine());
            }
            else
            {
                yield return new WaitForSecondsRealtime(0.7f);
                Play(SpellVFXKind.Damage);
            }
        }

        private IEnumerator DemoRoutine()
        {
            if (!string.IsNullOrEmpty(recordDir)) StartCoroutine(RecordFrames());

            yield return new WaitForSeconds(0.8f);
            for (int i = 0; i < 12; i++)
            {
                Play((SpellVFXKind)i);
                yield return new WaitForSeconds(1.75f);
            }
            yield return new WaitForSeconds(0.6f);

            if (!string.IsNullOrEmpty(recordDir))
            {
                recording = false;
                yield return new WaitForSecondsRealtime(0.4f);
                Application.Quit();
            }
            else
            {
                StartCoroutine(DemoRoutine());
            }
        }

        private IEnumerator RecordFrames()
        {
            recording = true;
            System.IO.Directory.CreateDirectory(recordDir);
            Time.captureFramerate = 30;
            int frame = 0;
            var tex = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false);
            var eof = new WaitForEndOfFrame();

            while (recording)
            {
                yield return eof;
                tex.ReadPixels(new Rect(0f, 0f, Screen.width, Screen.height), 0, 0);
                tex.Apply(false);
                string file = System.IO.Path.Combine(recordDir, "frame_" + frame.ToString("D5") + ".jpg");
                System.IO.File.WriteAllBytes(file, tex.EncodeToJPG(90));
                frame++;
            }

            Destroy(tex);
            Time.captureFramerate = 0;
            Debug.Log("[SpellVFX] Recorded " + frame + " frames to " + recordDir);
        }

        // -------------------------------------------------------------------- board

        private void SetupBoard()
        {
            var gm = GameManager.Instance;
            var ui = BattleUIManager.Instance;
            if (gm == null || ui == null) return;

            try
            {
                gm.SimulatorClearBoard();

                var monsters = gm.allMonsters;
                if (monsters != null && monsters.Count > 0)
                {
                    int[] pSlots = { 0, 2, 4, 5 };
                    int[] eSlots = { 0, 1, 3, 5 };
                    for (int i = 0; i < pSlots.Length; i++)
                    {
                        var proto = monsters[(i * 53 + 11) % monsters.Count];
                        if (proto == null) continue;
                        var card = gm.CloneCardById(proto.id);
                        if (card != null) gm.SimulatorSpawnMonster(true, card, pSlots[i], true);
                    }
                    for (int i = 0; i < eSlots.Length; i++)
                    {
                        var proto = monsters[(i * 71 + 37) % monsters.Count];
                        if (proto == null) continue;
                        var card = gm.CloneCardById(proto.id);
                        if (card != null) gm.SimulatorSpawnMonster(false, card, eSlots[i], true);
                    }
                }

                if (gm.allLeaders != null && gm.allLeaders.Count > 1)
                {
                    gm.SimulatorEquipLeader(true, gm.allLeaders[0]);
                    gm.SimulatorEquipLeader(false, gm.allLeaders[1 % gm.allLeaders.Count]);
                }
            }
            catch (System.Exception e)
            {
                Debug.LogWarning("[SpellVFX] Board setup skipped: " + e.Message);
            }

            ui.StartBattleArenaVisuals(true);
        }

        // ----------------------------------------------------------------------- ui

        private void Build()
        {
            if (built) return;
            built = true;

            root = (RectTransform)transform;
            root.anchorMin = Vector2.zero;
            root.anchorMax = Vector2.one;
            root.sizeDelta = Vector2.zero;
            root.anchoredPosition = Vector2.zero;

            var backdrop = root.gameObject.GetComponent<Image>();
            if (backdrop == null) backdrop = root.gameObject.AddComponent<Image>();
            backdrop.color = Color.clear;
            backdrop.raycastTarget = false;

            // VFX layer sits above the board, below the gallery chrome.
            var layerObj = new GameObject("SpellVFXLayer", typeof(RectTransform));
            layerObj.transform.SetParent(root, false);
            vfxLayer = (RectTransform)layerObj.transform;
            vfxLayer.anchorMin = Vector2.zero;
            vfxLayer.anchorMax = Vector2.one;
            vfxLayer.sizeDelta = Vector2.zero;
            vfxLayer.anchoredPosition = Vector2.zero;
            vfx = SpellVFXSystem.Attach(vfxLayer);
            if (vfx != null) vfx.Speed = 1f;

            BuildTray();
        }

        private Text MakeText(Transform parent, string name, string content, int size, Color color,
            TextAnchor align, Vector2 pos, Vector2 size2)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Text), typeof(Outline));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = pos;
            rt.sizeDelta = size2;

            var txt = go.GetComponent<Text>();
            txt.font = GameBootstrapper.GetFont();
            txt.text = content;
            txt.fontSize = size;
            txt.fontStyle = FontStyle.Bold;
            txt.color = color;
            txt.alignment = align;
            txt.horizontalOverflow = HorizontalWrapMode.Wrap;
            txt.verticalOverflow = VerticalWrapMode.Overflow;
            txt.raycastTarget = false;

            var ol = go.GetComponent<Outline>();
            ol.effectColor = new Color(0f, 0f, 0f, 0.8f);
            ol.effectDistance = new Vector2(1.6f, -1.6f);
            return txt;
        }

        private void BuildTray()
        {
            var tray = GameBootstrapper.CreatePanel(root, "VFXTray",
                new Color(0.02f, 0.03f, 0.06f, 0.95f),
                new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(0f, 110f), new Vector2(0f, 220f));

            GameBootstrapper.CreatePanel(tray.transform, "VFXTrayLine",
                new Color(0.55f, 0.72f, 1f, 0.55f),
                new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0f, 0f), new Vector2(0f, 2f));

            var title = MakeText(tray.transform, "VFXTrayTitle", "SPELL VFX GALLERY", 20,
                new Color(0.96f, 0.88f, 0.62f), TextAnchor.MiddleLeft, new Vector2(-390f, 80f), new Vector2(620f, 30f));
            title.horizontalOverflow = HorizontalWrapMode.Overflow;

            infoText = MakeText(tray.transform, "VFXInfoText", "Select an archetype to preview it on the live board.", 12,
                new Color(0.70f, 0.83f, 0.98f), TextAnchor.MiddleLeft, new Vector2(-250f, 52f), new Vector2(900f, 24f));
            infoText.horizontalOverflow = HorizontalWrapMode.Overflow;

            for (int i = 0; i < 12; i++)
            {
                int idx = i;
                int col = i % 6;
                int row = i / 6;
                float x = -695f + col * 278f;
                float y = row == 0 ? 4f : -48f;

                var c = Colors[i];
                var bg = new Color(c.r * 0.30f, c.g * 0.30f, c.b * 0.34f, 0.98f);
                string label = (i + 1) + "  " + Names[i];

                GameBootstrapper.CreateBeveledButton(tray.transform, "VFXBtn" + i, label,
                    bg, Color.Lerp(c, Color.white, 0.55f), new Vector2(x, y), new Vector2(268f, 44f), 13,
                    () => Play((SpellVFXKind)idx));
            }

            GameBootstrapper.CreateBeveledButton(tray.transform, "VFXPlayAll", "▶  PLAY ALL",
                new Color(0.16f, 0.42f, 0.26f, 0.98f), new Color(0.92f, 1f, 0.94f),
                new Vector2(350f, 80f), new Vector2(160f, 34f), 13, PlayAll);

            slowLabel = GameBootstrapper.CreateBeveledButton(tray.transform, "VFXSlow", "◐  SLOW-MO",
                new Color(0.18f, 0.24f, 0.42f, 0.98f), new Color(0.88f, 0.94f, 1f),
                new Vector2(520f, 80f), new Vector2(160f, 34f), 13, ToggleSlow).GetComponentInChildren<Text>();

            GameBootstrapper.CreateBeveledButton(tray.transform, "VFXReset", "⟲  RESET",
                new Color(0.30f, 0.22f, 0.40f, 0.98f), new Color(0.94f, 0.90f, 1f),
                new Vector2(680f, 80f), new Vector2(140f, 34f), 13, ResetBoard);

            GameBootstrapper.CreateBeveledButton(tray.transform, "VFXClose", "✕  EXIT",
                new Color(0.44f, 0.16f, 0.18f, 0.98f), new Color(1f, 0.90f, 0.90f),
                new Vector2(820f, 80f), new Vector2(120f, 34f), 13, Close);

            var hint = MakeText(tray.transform, "VFXTrayHint", "1–9 / 0 / - / =  select     SPACE  play all     ESC  exit", 11,
                new Color(0.55f, 0.66f, 0.82f), TextAnchor.MiddleRight, new Vector2(490f, 52f), new Vector2(420f, 22f));
            hint.horizontalOverflow = HorizontalWrapMode.Overflow;
        }

        // -------------------------------------------------------------------- logic

        private RectTransform Slot(int index, bool player)
        {
            var ui = BattleUIManager.Instance;
            if (ui == null) return null;
            var view = ui.GetSlotView(index, player);
            return view != null ? (RectTransform)view.transform : null;
        }

        private SpellVFXContext BuildContext(SpellVFXKind kind)
        {
            var ui = BattleUIManager.Instance;
            var ctx = new SpellVFXContext();
            ctx.color = Colors[(int)kind];

            if (ui != null)
            {
                ctx.caster = ui.playerAvatarImage != null ? ui.playerAvatarImage.rectTransform : null;
                ctx.deck = ui.playerDeckAnchor;
                ctx.hand = ui.playerHandContainer as RectTransform;
                ctx.mana = ui.playerAetherText != null ? ui.playerAetherText.rectTransform : null;
                ctx.center = ui.centerBoardRect;
            }

            switch (kind)
            {
                case SpellVFXKind.Damage:
                    ctx.target = Slot(2, false);
                    ctx.amount = "-9";
                    break;
                case SpellVFXKind.LeaderDamage:
                    ctx.target = ui != null ? ui.GetLeaderTransform(false) as RectTransform : null;
                    ctx.amount = "-14";
                    break;
                case SpellVFXKind.Aoe:
                    ctx.targets = new[] { Slot(0, false), Slot(2, false), Slot(3, false), Slot(5, false) };
                    ctx.target = Slot(2, false);
                    ctx.amount = "-9";
                    break;
                case SpellVFXKind.Buff:
                    ctx.target = Slot(0, true);
                    ctx.amount = "+3 ATK";
                    break;
                case SpellVFXKind.Heal:
                    ctx.target = ui != null ? ui.GetLeaderTransform(true) as RectTransform : null;
                    ctx.amount = "+12 HP";
                    break;
                case SpellVFXKind.Draw:
                    ctx.target = ctx.hand;
                    ctx.amount = "DRAW 3";
                    break;
                case SpellVFXKind.Mana:
                    ctx.target = ctx.mana;
                    ctx.amount = "+2 MANA";
                    break;
                case SpellVFXKind.Summon:
                    ctx.target = Slot(1, true);
                    ctx.amount = "SUMMONED";
                    break;
                case SpellVFXKind.Swap:
                    ctx.target = Slot(1, false);
                    ctx.target2 = Slot(3, true);
                    ctx.amount = "SWAP";
                    break;
                case SpellVFXKind.Counter:
                    ctx.target = ctx.center;
                    ctx.amount = "COUNTERED";
                    break;
                case SpellVFXKind.Execute:
                    ctx.target = Slot(3, false);
                    ctx.amount = "EXECUTED";
                    break;
                case SpellVFXKind.Utility:
                    ctx.target = ctx.center;
                    ctx.amount = "PURGE";
                    break;
            }

            if (ctx.center == null && ctx.target == null) ctx.target = vfxLayer;
            return ctx;
        }

        private void Play(SpellVFXKind kind)
        {
            if (vfx == null) return;
            currentKind = kind;
            playingAll = false;
            vfx.Speed = vfx.Speed < 0.01f ? 1f : vfx.Speed;
            vfx.Clear();
            vfx.Play(kind, BuildContext(kind));

            if (infoText != null)
            {
                infoText.text = Names[(int)kind] + "   —   " + Hints[(int)kind];
                infoText.color = Color.Lerp(Colors[(int)kind], Color.white, 0.55f);
            }
        }

        private void PlayAll()
        {
            if (vfx == null) return;
            if (vfx.Speed < 0.01f) vfx.Speed = 1f;
            StopAllCoroutines();
            StartCoroutine(PlayAllRoutine());
        }

        private IEnumerator PlayAllRoutine()
        {
            playingAll = true;
            for (int i = 0; i < 12; i++)
            {
                Play((SpellVFXKind)i);
                yield return new WaitForSecondsRealtime(1.45f / Mathf.Max(0.2f, vfx.Speed));
            }
            playingAll = false;
        }

        private void ToggleSlow()
        {
            if (vfx == null) return;
            vfx.SlowMotion = !vfx.SlowMotion;
            if (slowLabel != null)
                slowLabel.text = vfx.SlowMotion ? "◐  SLOW-MO: ON" : "◐  SLOW-MO";
        }

        private void ResetBoard()
        {
            if (vfx != null) vfx.Clear();
            SetupBoard();
        }

        private void Close()
        {
            if (vfx != null) vfx.Clear();
            gameObject.SetActive(false);
            if (CardGalleryUIManager.Instance != null) CardGalleryUIManager.Instance.ShowMainMenu();
        }

        private void Update()
        {
            if (!gameObject.activeInHierarchy) return;

            if (Input.GetKeyDown(KeyCode.Escape)) { Close(); return; }
            if (Input.GetKeyDown(KeyCode.Space)) { PlayAll(); return; }

            for (int i = 0; i < 12; i++)
            {
                KeyCode key = KeyCode.None;
                if (i < 9) key = (KeyCode)((int)KeyCode.Alpha1 + i);
                else if (i == 9) key = KeyCode.Alpha0;
                else if (i == 10) key = KeyCode.Minus;
                else if (i == 11) key = KeyCode.Equals;
                if (key != KeyCode.None && Input.GetKeyDown(key)) Play((SpellVFXKind)i);
            }
        }
    }

    /// <summary>Opens the VFX gallery automatically when the game is launched with -vfxshot=N.</summary>
    public class SpellVFVAutoShot : MonoBehaviour
    {
        private IEnumerator Start()
        {
            Application.runInBackground = true;
            float waited = 0f;
            while (waited < 30f)
            {
                if (CardGalleryUIManager.Instance != null && GameManager.Instance != null)
                {
                    break;
                }
                waited += Time.unscaledDeltaTime;
                yield return null;
            }
            yield return new WaitForSecondsRealtime(0.6f);
            SpellVFXGallery.Open();
        }
    }
}
