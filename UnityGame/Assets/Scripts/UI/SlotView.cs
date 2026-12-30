using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Core;
using MonsterCardGame.Data;
using MonsterCardGame.Utils;
using MonsterCardGame.UI.VFX;

namespace MonsterCardGame.UI
{
    public class SlotView : MonoBehaviour, IPointerClickHandler, IPointerEnterHandler, IPointerExitHandler
    {
        public int slotIndex;
        public bool isPlayerSide = true;
        public BoardSlot logicSlot;

        [Header("UI References")]
        public Text slotNameText;
        public Image slotBorder;
        public Transform cardHolder;
        public CardView placedCardView;

        // Portrait Field Card Token Standee
        public CardData currentCardData;
        public MonsterInstance currentMonsterInstance;
        public Image summoningCircleImage;
        public Image innerRuneRingImage;
        public Image slotAuraFlare;
        public Image slotFlareCore;
        private float innerCircleRotation = 0f;
        private GameObject fieldCardToken;
        private Image tokenArtImage;
        private Image tokenFrameImage;
        [NonSerialized] private Image tokenClanEmblemImage;
        private Outline tokenOutline;
        private Text tokenNameText;
        private Text tokenCostText;
        private Text tokenAtkText;
        private Text tokenDefText;
        public string DisplayedAtkText => tokenAtkText != null ? tokenAtkText.text : null;
        public string DisplayedDefText => tokenDefText != null ? tokenDefText.text : null;
        public Color DisplayedDefColor => tokenDefText != null ? tokenDefText.color : Color.white;
        public RectTransform TokenRectTransform => fieldCardToken != null ? fieldCardToken.GetComponent<RectTransform>() : GetComponent<RectTransform>();
        private RectTransform hpBarFillRect;
        private Image hpBarFillImage;
        private CardPulseEffect pulseEffect;
        private MonsterStandbyAnimator standbyAnimator;
        private GameObject auraRoot;
        private Image auraGlowImage;
        private Image auraRuneRingImage;
        private GameObject abilitySigilObj;
        private Button abilitySigilButton;
        private Image sigilRingImage;
        private Image sigilFlashImage;
        private Image sigilSwordsImage;
        private Image sigilPipBgImage;
        private Text sigilText;
        [NonSerialized] private Text sigilStanceLetterText;
        [NonSerialized] private GameObject abilitySigil2Obj;
        [NonSerialized] private Button abilitySigil2Button;
        [NonSerialized] private Image sigil2RingImage;
        [NonSerialized] private Image sigil2FlashImage;
        [NonSerialized] private Image sigil2SwordsImage;
        [NonSerialized] private Image sigil2PipBgImage;
        [NonSerialized] private Text sigil2Text;
        [NonSerialized] private Text sigil2StanceLetterText;
        public static readonly Color StanceAVioletColor = new Color(0.68f, 0.42f, 1.0f, 1f);
        public static readonly Color StanceBAmberColor = new Color(1.0f, 0.72f, 0.18f, 1f);
        [NonSerialized] private bool isAbility2Ready = false;
        [NonSerialized] private bool isSigil2Hovered = false;
        [NonSerialized] private GameObject targetReticleBadge;
        [NonSerialized] private Image targetReticleBg;
        [NonSerialized] private Text targetReticleText;
        [NonSerialized] private bool isTargetedForAbility = false;
        [NonSerialized] private bool isEnemyAbilityTarget = true;
        [NonSerialized] private bool isTargetedForEmptySlot = false;
        [NonSerialized] private GameObject skillCastBadgeObj;
        [NonSerialized] private Image skillCastBadgeBg;
        [NonSerialized] private Outline skillCastBadgeOutline;
        [NonSerialized] private Text skillCastBadgeText;
        [NonSerialized] private Coroutine skillCastHighlightCoroutine;
        [NonSerialized] private bool isFlashingSkillCast = false;
        [NonSerialized] private Color flashingSkillCastColor = new Color(0.15f, 0.84f, 1.0f, 1f);
        public static readonly Color Skill1BlueColor = new Color(0.15f, 0.84f, 1.0f, 1f);
        public static readonly Color Skill2RedColor = new Color(1.0f, 0.24f, 0.34f, 1f);
        private Color activeAuraColor = new Color(0.35f, 0.85f, 1f);
        private bool isAbilityReady = false;
        private bool isSigilHovered = false;
        private bool isSelectedOnBoard = false;
        private bool isHovered = false;
        private bool isHighlightedForSummon = false;
        private bool isFlightHidden = false;
        private CanvasGroup tokenCanvasGroup;
        // Soft Ground Contact Shadow + Whisper Hover Float for Combat Monsters ONLY (Barriers stay solid & grounded!)
        public static bool EnableMonsterHoverFloat = true;
        [NonSerialized] private GameObject cardGroundShadowObj;
        [NonSerialized] private RectTransform cardGroundShadowRect;
        [NonSerialized] private RawImage cardGroundShadowImg;
        [NonSerialized] private float hoverFloatCurrentY = 0f;

        private Coroutine hitFlashCoroutine;
        private Coroutine skillFeedbackCo;

        /// <summary>
        /// Subtle authoritative micro-tremor on the caster card when firing a damage/debuff skill (zero cartoon hop!).
        /// </summary>
        public void PlaySkillCastRecoil()
        {
            if (fieldCardToken == null || !fieldCardToken.activeSelf || !gameObject.activeInHierarchy) return;
            if (skillFeedbackCo != null) StopCoroutine(skillFeedbackCo);
            skillFeedbackCo = StartCoroutine(SkillCastRecoilRoutine());
        }

        private System.Collections.IEnumerator SkillCastRecoilRoutine()
        {
            float dur = 0.17f;
            float t = 0f;
            while (t < dur && fieldCardToken != null && fieldCardToken.activeSelf)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                float env = 1f - p;
                float ox = Mathf.Sin(t * 72f) * 4.5f * env;
                float oy = Mathf.Cos(t * 54f) * 2.2f * env;
                fieldCardToken.transform.localPosition = new Vector3(ox, oy, 0f);
                yield return null;
            }
            if (fieldCardToken != null) fieldCardToken.transform.localPosition = Vector3.zero;
            skillFeedbackCo = null;
        }

        /// <summary>
        /// Noble harmonic swell + gentle lift (no shake!) for Buff / Heal skills on caster & buffed allies.
        /// </summary>
        public void PlayBuffSwellFeedback(Color tintColor)
        {
            if (fieldCardToken == null || !fieldCardToken.activeSelf || !gameObject.activeInHierarchy) return;
            if (skillFeedbackCo != null) StopCoroutine(skillFeedbackCo);
            skillFeedbackCo = StartCoroutine(BuffSwellFeedbackRoutine(tintColor));
        }

        private System.Collections.IEnumerator BuffSwellFeedbackRoutine(Color tintColor)
        {
            float dur = 0.28f;
            float t = 0f;
            while (t < dur && fieldCardToken != null && fieldCardToken.activeSelf)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                float wave = Mathf.Sin(p * Mathf.PI); // 0 -> 1 -> 0 smooth harmonic arc
                float sc = 1.0f + 0.075f * wave;
                fieldCardToken.transform.localScale = new Vector3(sc, sc, 1f);
                fieldCardToken.transform.localPosition = new Vector3(0f, 4.5f * wave, 0f);
                if (tokenFrameImage != null)
                    tokenFrameImage.color = Color.Lerp(Color.white, Color.Lerp(Color.white, tintColor, 0.55f), wave);
                yield return null;
            }
            if (fieldCardToken != null)
            {
                fieldCardToken.transform.localScale = Vector3.one;
                fieldCardToken.transform.localPosition = Vector3.zero;
            }
            if (tokenFrameImage != null) tokenFrameImage.color = Color.white;
            skillFeedbackCo = null;
        }
        [NonSerialized] private MonsterInstance lastMorphInstance;
        [NonSerialized] private int lastMorphStage = 0;
        [NonSerialized] private bool isMorphAnimating = false;
        [NonSerialized] private Sprite morphPendingTargetSprite;
        [NonSerialized] private Coroutine evoMorphCoroutine;
        [NonSerialized] private Image evoFlashOverlay;
        private float circleRotation = 0f;
        private float auraRotation = 0f;

        // Floating Numbered Glowing Status Orbs above the Monster card (burn, poison, bleed, freeze, silence, root, weaken)
        private struct StatusOrbSlot
        {
            public GameObject root;
            public RectTransform rect;
            public Image haloImg;
            public Image coreImg;
            public Text valueText;
            public Vector2 basePos;
            public float phaseOffset;
            public Color haloColor;
        }
        [NonSerialized] private GameObject statusOrbsRoot;
        [NonSerialized] private readonly StatusOrbSlot[] statusOrbPool = new StatusOrbSlot[6];
        [NonSerialized] private int activeStatusOrbCount = 0;
        private static Sprite s_orbHaloSprite;
        private static Sprite s_orbCoreSprite;
        private static Sprite s_footprintSprite;
        private static Sprite s_cleanSigilRingSprite;

        // Real-Time Living Particle Status VFX (compact emitters side-by-side above the card)
        private struct ParticleStatusVfxSlot
        {
            public GameObject root;
            public RectTransform rect;
            public RectTransform particleRect;
            public CanvasGroup canvasGroup;
            public CardStatusParticleVFX particleVfx;
            public Image rimGlowImage;
            public Text labelText;
            public Color rimGlowBaseColor;
            public bool logicalActive;
            public Coroutine transitionCo;
        }
        [NonSerialized] private ParticleStatusVfxSlot burnParticleSlot;
        [NonSerialized] private ParticleStatusVfxSlot poisonParticleSlot;
        [NonSerialized] private ParticleStatusVfxSlot bleedParticleSlot;
        [NonSerialized] private ParticleStatusVfxSlot contagionParticleSlot;

        // Real Painted Top-Row Status Emblems (Shifting Curse #5 & Silence #10)
        private struct PaintedTopEmblemSlot
        {
            public GameObject root;
            public RectTransform rect;
            public RectTransform iconRect;
            public CanvasGroup canvasGroup;
            public RawImage iconImage;
            public Image rimGlowImage;
            public Text labelText;
            public Color rimGlowBaseColor;
            public bool logicalActive;
            public Coroutine transitionCo;
        }
        [NonSerialized] private PaintedTopEmblemSlot curseTopSlot;
        [NonSerialized] private PaintedTopEmblemSlot silenceTopSlot;
        private static Texture2D s_curseVortexTex;
        private static Texture2D s_silenceSealTex;

        // Full-Card Status Overlays (Freeze static frosted glass & Stealth living shadow veil)
        [NonSerialized] private GameObject freezeOverlayRoot;
        [NonSerialized] private RectTransform freezeOverlayRect;
        [NonSerialized] private RawImage freezeIceFrameImage;
        [NonSerialized] private bool isFreezeVisualActive = false;
        [NonSerialized] private bool isFreezeTransitioning = false;
        [NonSerialized] private Coroutine freezeTransitionCo;
        private static Texture2D s_freezeIceOverlayTex;

        [NonSerialized] private GameObject stealthOverlayRoot;
        [NonSerialized] private CanvasGroup stealthOverlayCanvasGroup;
        [NonSerialized] private CardStatusParticleVFX stealthParticleVfx;
        [NonSerialized] private bool isStealthVisualActive = false;
        [NonSerialized] private bool isStealthTransitioning = false;
        [NonSerialized] private Coroutine stealthTransitionCo;

        // Precision Forged-Iron Thorns Frame for Reflect (#19)
        [NonSerialized] private GameObject reflectThornsRoot;
        [NonSerialized] private RectTransform reflectThornsRect;
        [NonSerialized] private RawImage reflectThornsImage;
        [NonSerialized] private bool isReflectVisualActive = false;
        [NonSerialized] private Coroutine reflectTransitionCo;
        private static Texture2D s_reflectThornsTex;

        // Horizontal Bottom-Edge Gnarled Roots Clamp for Root / Lock (#13)
        [NonSerialized] private GameObject rootVinesRoot;
        [NonSerialized] private RectTransform rootVinesRect;
        [NonSerialized] private RawImage rootVinesImage;
        [NonSerialized] private bool isRootVisualActive = false;
        [NonSerialized] private Coroutine rootTransitionCo;
        private static Texture2D s_rootVinesTex;

        // Life Leech (#22) & Blood Siphon (#30, mutually exclusive): Real Painted Ring locked around the ATK socket
        [NonSerialized] private GameObject leechRingRoot;
        [NonSerialized] private RectTransform leechRingRect;
        [NonSerialized] private CanvasGroup leechCanvasGroup;
        [NonSerialized] private RawImage leechRingImage;
        [NonSerialized] private CardStatusParticleVFX leechParticleVfx;
        [NonSerialized] private bool isLeechVisualActive = false;
        [NonSerialized] private bool isBloodSiphonVisualMode = false;
        [NonSerialized] private Coroutine leechTransitionCo;
        private static Texture2D s_leechCrimsonRingTex;
        private static Texture2D s_bloodSiphonRingTex;

        // Weaken (#14): Real Painted Downward Arcane Arrow gliding above Bottom-Left ATK socket
        [NonSerialized] private GameObject weakenArrowRoot;
        [NonSerialized] private RectTransform weakenArrowRect;
        [NonSerialized] private CanvasGroup weakenCanvasGroup;
        [NonSerialized] private RawImage weakenArrowImage;
        [NonSerialized] private bool isWeakenVisualActive = false;
        [NonSerialized] private Coroutine weakenTransitionCo;
        private static Texture2D s_weakenDownArrowTex;

        // Vulnerable (#15): Real Painted Cracked Iron Shield trembling above Bottom-Right DEF socket
        [NonSerialized] private GameObject vulnerableShieldRoot;
        [NonSerialized] private RectTransform vulnerableShieldRect;
        [NonSerialized] private CanvasGroup vulnerableCanvasGroup;
        [NonSerialized] private RawImage vulnerableShieldImage;
        [NonSerialized] private bool isVulnerableVisualActive = false;
        [NonSerialized] private Coroutine vulnerableTransitionCo;
        private static Texture2D s_vulnerableBrokenShieldTex;

        // Evasion (#21): Real Painted Pure White Bidirectional Horizontal Wind Streaks
        [NonSerialized] private GameObject evasionWindRoot;
        [NonSerialized] private CanvasGroup evasionCanvasGroup;
        [NonSerialized] private CardStatusParticleVFX evasionParticleVfx;
        [NonSerialized] private bool isEvasionVisualActive = false;
        [NonSerialized] private Coroutine evasionTransitionCo;
        [NonSerialized] private Coroutine dodgeVanishCo;
        [NonSerialized] private bool isDodgeVanishing = false;
        [NonSerialized] private float lastDodgeSideDir = 0f;

        // Tracks which MonsterInstance is currently displayed so transitions fire only on live status changes
        [NonSerialized] private MonsterInstance lastStatusVfxUnit;
        [NonSerialized] private MonsterInstance lastTraitVfxUnit;

        // Real Painted Translucent Marching Footsteps (top-right corner, smooth Fade)
        [NonSerialized] private GameObject marchingStepsObj;
        [NonSerialized] private CanvasGroup marchingCanvasGroup;
        [NonSerialized] private RawImage marchingLeftFootImg;
        [NonSerialized] private RawImage marchingRightFootImg;
        [NonSerialized] private bool isMarchingActive = false;
        [NonSerialized] private Coroutine marchingTransitionCo;
        private static Texture2D s_marchingFootstepTex;

        // Evolution Stage I/II/III (#40): Sleek Feathered Underglow + Painted Energy Rim (02) + Rising Motes + Ultra-Thin Stage 3 Lightning (03)
        [NonSerialized] private GameObject evoCrestRoot;
        [NonSerialized] private RectTransform evoCrestRect;
        [NonSerialized] private CanvasGroup evoCrestCanvasGroup;
        [NonSerialized] private RawImage evoRimImage;
        [NonSerialized] private RawImage evoPaintedFrameImage;
        [NonSerialized] private RawImage evoEdgeWrapImage;
        [NonSerialized] private CardStatusParticleVFX evoAuraParticles;
        [NonSerialized] private CardStatusParticleVFX evoLightningParticles;
        [NonSerialized] private int displayedEvoStage = 0;
        [NonSerialized] private Color displayedEvoColor = new Color(1.0f, 0.94f, 0.62f, 1f);
        [NonSerialized] private Coroutine evoCrestTransitionCo;
        private static Texture2D s_evoUnderglowTex;
        private static Texture2D s_evoPaintedRimTex;
        private static Texture2D s_evoEdgeWrapTex;

        // Multi-Target Attack Arcs (#23 Cleave / Dual Assault / #25 All-Attack / Total Sweep)
        // Tier 1=Cleave (Cyan), 2=Dual Assault (Gold), 3=All-Attack (Fiery Orange), 4=Total Sweep (Crimson Danger!)
        [NonSerialized] private GameObject allAttackArcsRoot;
        [NonSerialized] private CanvasGroup allAttackCanvasGroup;
        [NonSerialized] private RawImage allAttackLeftArc;
        [NonSerialized] private RawImage allAttackRightArc;
        [NonSerialized] private bool isAllAttackVisualActive = false;
        [NonSerialized] private int multiAttackDangerTier = 0;
        [NonSerialized] private Coroutine allAttackTransitionCo;
        private static Texture2D s_allAttackSideArcTex;
        private static Material s_slotAdditiveMat;

        // English Trait / Keyword Pills directly below the Monster Card (e.g. TAUNTED, STEALTH, DOUBLE, MARCHING)
        private struct TraitBadgeSlot
        {
            public GameObject root;
            public RectTransform rect;
            public Image bgImg;
            public Outline outline;
            public Text labelText;
        }
        [NonSerialized] private GameObject traitBadgesRoot;
        [NonSerialized] private readonly TraitBadgeSlot[] traitBadgePool = new TraitBadgeSlot[6];

        // V4.2 Hidden Dual-Stance Floating Veil Eye Emblem & Frozen-Locked Empty Lane Overlay
        [NonSerialized] private GameObject hiddenStanceCrestObj;
        [NonSerialized] private Image hiddenStanceCrestBg;
        [NonSerialized] private Image hiddenStanceEyeBloomImg;
        [NonSerialized] private Image hiddenStanceEyePupilImg;
        [NonSerialized] private RectTransform hiddenStanceEyePupilRect;
        [NonSerialized] private CanvasGroup hiddenStanceCrestCanvasGroup;
        [NonSerialized] private Coroutine hiddenStanceCrestTransitionCo;
        [NonSerialized] private bool displayedHiddenStanceEye;
        [NonSerialized] private Vector2 hiddenStanceEyeBasePos = new Vector2(0f, 60f);
        [NonSerialized] private bool isSigil1ActiveStance;
        [NonSerialized] private bool isSigil2ActiveStance;
        [NonSerialized] private GameObject laneLockedOverlayObj;
        [NonSerialized] private Text laneLockedOverlayText;
        [NonSerialized] private GameObject spyCrestObj;
        [NonSerialized] private Image spyCrestBg;
        [NonSerialized] private Text spyCrestText;
        private static readonly System.Collections.Generic.Dictionary<string, Sprite> spyTokenSpriteCache = new System.Collections.Generic.Dictionary<string, Sprite>();
        private static Sprite s_skill1GemSprite;
        private static Sprite s_skill2GemSprite;
        private static Sprite s_stanceAGemSprite;
        private static Sprite s_stanceBGemSprite;
        private static Sprite s_skillManaPipSprite;
        private static Sprite s_hiddenStanceEyeShellSprite;
        private static Sprite s_hiddenStanceEyePupilSprite;
        private static Sprite s_skillLockPadlockSprite;
        private static Sprite s_targetCornerBracketSprite;
        private static Sprite s_frozenLaneLockSprite;
        private static Sprite s_slotTrapArmedSprite;
        private static Sprite s_tauntBarrierPlateSprite;
        private static Sprite s_tauntMonsterFaceSprite;
        private static Sprite s_doubleStrikeX2Sprite;
        private static Sprite s_doubleSkillX2Sprite;
        private static Texture2D s_disarmBrokenSwordTex;
        private static Texture2D s_evoAuraS2Tex;
        private static Texture2D s_evoAuraS3Tex;

        // Taunt (#18): Barrier = Twin side steel-gold guard plates; Monster = Fierce crimson warrior mask with glowing red eyes
        [NonSerialized] private GameObject tauntBarrierRoot;
        [NonSerialized] private CanvasGroup tauntBarrierCg;
        [NonSerialized] private Image tauntBarrierLeftImg;
        [NonSerialized] private Image tauntBarrierRightImg;
        [NonSerialized] private bool isTauntBarrierActive = false;
        [NonSerialized] private Coroutine tauntBarrierCo;

        [NonSerialized] private GameObject tauntMonsterRoot;
        [NonSerialized] private CanvasGroup tauntMonsterCg;
        [NonSerialized] private Image tauntMonsterImg;
        [NonSerialized] private bool isTauntMonsterActive = false;
        [NonSerialized] private Coroutine tauntMonsterCo;

        // Double Strike & 2x Skill (#24): x2 under ATK & x2 above Skill gems
        [NonSerialized] private GameObject doubleStrikeRoot;
        [NonSerialized] private CanvasGroup doubleStrikeCg;
        [NonSerialized] private Image doubleStrikeImg;
        [NonSerialized] private bool isDoubleStrikeActive = false;
        [NonSerialized] private Coroutine doubleStrikeCo;

        // Law #35 Arrival Ward (30% Entry Shield): True 3D-tilted Orbiting Arcane Ward Ring wrapping AROUND the card
        // (Back Arc strictly behind fieldCardToken + Front Arc sweeping across front of card + 8-shard painted break burst!)
        [NonSerialized] private GameObject arrivalWardBackRoot;
        [NonSerialized] private RectTransform arrivalWardBackRect;
        [NonSerialized] private RawImage arrivalWardBackImg;
        [NonSerialized] private GameObject arrivalWardFrontRoot;
        [NonSerialized] private RectTransform arrivalWardFrontRect;
        [NonSerialized] private RawImage arrivalWardFrontImg;
        [NonSerialized] private bool isArrivalWardVisualActive = false;
        [NonSerialized] private Coroutine arrivalWardBreakCo;
        private static Texture2D s_entryShieldRingTex;
        private static Texture2D s_entryShieldBloomTex;
        private static Material s_entryShieldBackMat;
        private static Material s_entryShieldFrontMat;

        [NonSerialized] private GameObject doubleSkillRoot;
        [NonSerialized] private CanvasGroup doubleSkillCg;
        [NonSerialized] private Image doubleSkillImg;
        [NonSerialized] private bool isDoubleSkillActive = false;
        [NonSerialized] private Coroutine doubleSkillCo;

        // Frozen Lane Lock (#38): Real Painted Crossed Frost Chains & Ice Clasp over empty lane
        [NonSerialized] private GameObject frozenLaneVfxRoot;
        [NonSerialized] private CanvasGroup frozenLaneVfxCg;
        [NonSerialized] private Image frozenLaneVfxImg;
        [NonSerialized] private bool isFrozenLaneVfxActive = false;
        [NonSerialized] private Coroutine frozenLaneFadeCo;

        // Slot Trap (#39): Real Painted Armed Iron Jaw Trap over empty lane + Snap-Shut Trigger Burst
        [NonSerialized] private GameObject slotTrapVfxRoot;
        [NonSerialized] private CanvasGroup slotTrapVfxCg;
        [NonSerialized] private Image slotTrapVfxImg;
        [NonSerialized] private Image slotTrapGlowImg;
        [NonSerialized] private bool isSlotTrapVfxActive = false;
        [NonSerialized] private Coroutine slotTrapFadeCo;
        [NonSerialized] private Coroutine slotTrapTriggerCo;

        // Graphic 4-Corner Target Lock-On Brackets (PC + Mobile friendly, zero text boxes!)
        [NonSerialized] private GameObject targetBracketsRoot;
        [NonSerialized] private CanvasGroup targetBracketsCg;
        [NonSerialized] private readonly RectTransform[] targetBracketRects = new RectTransform[4];
        [NonSerialized] private readonly Image[] targetBracketImages = new Image[4];
        [NonSerialized] private readonly Image[] targetBracketGlows = new Image[4];
        [NonSerialized] private Color targetBracketColor = new Color(1.0f, 0.16f, 0.24f, 1f);
        [NonSerialized] private bool isTargetBracketsActive = false;
        [NonSerialized] private Coroutine targetBracketsFadeCo;

        // Disarm (#11): Real Painted Broken Sword locked over Bottom-Left ATK socket (hides ATK number while active)
        [NonSerialized] private GameObject disarmSwordRoot;
        [NonSerialized] private RectTransform disarmSwordRect;
        [NonSerialized] private CanvasGroup disarmCanvasGroup;
        [NonSerialized] private RawImage disarmSwordImage;
        [NonSerialized] private bool isDisarmVisualActive = false;
        [NonSerialized] private Coroutine disarmTransitionCo;

        // Skill Lock (#12): Two small painted chained padlocks directly overlaid on Skill 1/2 & Stance A/B gems (and Enemy Eye)
        [NonSerialized] private GameObject sigil1LockObj;
        [NonSerialized] private CanvasGroup sigil1LockCg;
        [NonSerialized] private Coroutine sigil1LockCo;
        [NonSerialized] private GameObject sigil2LockObj;
        [NonSerialized] private CanvasGroup sigil2LockCg;
        [NonSerialized] private Coroutine sigil2LockCo;
        [NonSerialized] private GameObject hiddenEyeLockObj;
        [NonSerialized] private CanvasGroup hiddenEyeLockCg;
        [NonSerialized] private Coroutine hiddenEyeLockCo;
        [NonSerialized] private bool isSkillLockVisualActive = false;

        private static Sprite LoadStatusVfxSpriteCached(ref Sprite cache, string resPath)
        {
            if (cache != null) return cache;
            var sp = Resources.Load<Sprite>(resPath);
            if (sp == null)
            {
                var tex = Resources.Load<Texture2D>(resPath);
                if (tex != null)
                    sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
            }
            cache = sp;
            return cache;
        }

        private static Sprite LoadSpyTokenSprite(string resourcePath)
        {
            if (string.IsNullOrEmpty(resourcePath)) return null;
            if (spyTokenSpriteCache.TryGetValue(resourcePath, out Sprite cached) && cached != null)
                return cached;
            var tex = Resources.Load<Texture2D>(resourcePath);
            if (tex == null) return null;
            var sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
            spyTokenSpriteCache[resourcePath] = sp;
            return sp;
        }

        private void UpdateSpyCrestBadge(MonsterInstance instance)
        {
            // Programmatic colored text boxes disabled globally
            if (spyCrestObj != null) spyCrestObj.SetActive(false);
            return;
#pragma warning disable CS0162
            bool show = instance != null && instance.IsAlive && instance.IsSpy;
            if (!show)
            {
                if (spyCrestObj != null) spyCrestObj.SetActive(false);
                return;
            }
            if (spyCrestObj == null)
            {
                spyCrestObj = GameBootstrapper.CreatePanel(transform, "SpyInfiltratorCrest",
                    new Color(0.36f, 0.08f, 0.42f, 0.96f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 94f), new Vector2(118f, 22f));
                spyCrestBg = spyCrestObj.GetComponent<Image>();
                spyCrestBg.raycastTarget = false;
                var ol = spyCrestObj.AddComponent<Outline>();
                ol.effectColor = new Color(0.95f, 0.42f, 0.85f, 1f);
                ol.effectDistance = new Vector2(1.4f, 1.4f);
                spyCrestText = GameBootstrapper.CreateText(spyCrestObj.transform, "SpyCrestText",
                    "SPY", 10, Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(114f, 20f));
                spyCrestText.fontStyle = FontStyle.Bold;
                spyCrestText.raycastTarget = false;
                GameBootstrapper.AddTextShadow(spyCrestText);
            }
            spyCrestObj.SetActive(true);
            spyCrestObj.transform.SetAsLastSibling();
            string fx = string.IsNullOrEmpty(instance.spyParasiteEffect) ? "none" : instance.spyParasiteEffect.ToLowerInvariant();
            string fxTag = fx switch
            {
                "poison" => "SPY • POISON",
                "freeze" => "SPY • FREEZE",
                "burn" => "SPY • BURN",
                "bleed" => "SPY • BLEED",
                "weaken" => "SPY • WEAKEN",
                _ => "SPY • DMG"
            };
            if (spyCrestText != null) spyCrestText.text = fxTag;
            if (spyCrestBg != null)
            {
                spyCrestBg.color = fx switch
                {
                    "poison" => new Color(0.14f, 0.38f, 0.16f, 0.96f),
                    "freeze" => new Color(0.10f, 0.34f, 0.54f, 0.96f),
                    "burn" => new Color(0.56f, 0.16f, 0.08f, 0.96f),
                    "bleed" => new Color(0.52f, 0.08f, 0.16f, 0.96f),
                    _ => new Color(0.36f, 0.08f, 0.42f, 0.96f)
                };
            }
        }

        public void UpdateHiddenStanceCrest(MonsterInstance instance)
        {
            // Watchful Violet Eye appears ONLY on the Enemy's card when the enemy locks in a hidden stance
            bool show = !isPlayerSide && instance != null && instance.IsAlive && !isFlightHidden &&
                        instance.hasHiddenStance && (instance.hiddenStanceMode == 1 || instance.hiddenStanceMode == 2);
            if (!show)
            {
                if (displayedHiddenStanceEye && hiddenStanceCrestObj != null && gameObject.activeInHierarchy)
                {
                    displayedHiddenStanceEye = false;
                    if (hiddenStanceCrestTransitionCo != null) StopCoroutine(hiddenStanceCrestTransitionCo);
                    hiddenStanceCrestTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        hiddenStanceCrestObj, hiddenStanceCrestCanvasGroup, hiddenStanceCrestObj.GetComponent<RectTransform>(),
                        false, 0.20f, 0.18f, () => hiddenStanceCrestTransitionCo = null));
                }
                else
                {
                    displayedHiddenStanceEye = false;
                    if (hiddenStanceCrestObj != null) hiddenStanceCrestObj.SetActive(false);
                }
                if (spyCrestObj != null) spyCrestObj.SetActive(false);
                return;
            }
            if (hiddenStanceCrestObj == null)
            {
                EnsureFieldTokenCreated();
                Transform eyeParent = fieldCardToken != null ? fieldCardToken.transform : transform;
                hiddenStanceCrestObj = new GameObject("HiddenStanceVeilEye");
                hiddenStanceCrestObj.transform.SetParent(eyeParent, false);
                var eyeRt = hiddenStanceCrestObj.AddComponent<RectTransform>();
                eyeRt.anchorMin = new Vector2(0.5f, 0.5f);
                eyeRt.anchorMax = new Vector2(0.5f, 0.5f);
                eyeRt.pivot = new Vector2(0.5f, 0.5f);
                eyeRt.anchoredPosition = new Vector2(0f, -66f);
                eyeRt.sizeDelta = new Vector2(48f, 48f);

                hiddenStanceCrestCanvasGroup = hiddenStanceCrestObj.AddComponent<CanvasGroup>();
                hiddenStanceCrestCanvasGroup.blocksRaycasts = false;
                hiddenStanceCrestCanvasGroup.interactable = false;

                var shellSprite = LoadStatusVfxSpriteCached(ref s_hiddenStanceEyeShellSprite, "StatusVFX/vfx_hidden_stance_eye_shell");
                var pupilSprite = LoadStatusVfxSpriteCached(ref s_hiddenStanceEyePupilSprite, "StatusVFX/vfx_hidden_stance_eye_pupil");
                var addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

                hiddenStanceCrestBg = hiddenStanceCrestObj.AddComponent<Image>();
                hiddenStanceCrestBg.sprite = shellSprite;
                hiddenStanceCrestBg.preserveAspect = true;
                hiddenStanceCrestBg.raycastTarget = false;
                // Keep standard opaque alpha-blended material (NOT additive!) so the violet eye is 100% solid & vivid

                // Soft outer bloom layer behind the solid eye
                var bloomObj = new GameObject("HiddenStanceVeilEyeBloom");
                bloomObj.transform.SetParent(hiddenStanceCrestObj.transform, false);
                bloomObj.transform.SetAsFirstSibling();
                var bloomRt = bloomObj.AddComponent<RectTransform>();
                bloomRt.anchorMin = Vector2.zero;
                bloomRt.anchorMax = Vector2.one;
                bloomRt.offsetMin = new Vector2(-5f, -5f);
                bloomRt.offsetMax = new Vector2(5f, 5f);
                hiddenStanceEyeBloomImg = bloomObj.AddComponent<Image>();
                hiddenStanceEyeBloomImg.sprite = shellSprite;
                hiddenStanceEyeBloomImg.preserveAspect = true;
                hiddenStanceEyeBloomImg.raycastTarget = false;
                hiddenStanceEyeBloomImg.color = new Color(0.72f, 0.20f, 1.0f, 0.55f);
                if (addMat != null) hiddenStanceEyeBloomImg.material = addMat;

                // Watchful animated pupil (solid opaque alpha-blended so it glides sharply over the dark-violet cavity)
                var pupilObj = new GameObject("HiddenStanceEyePupil");
                pupilObj.transform.SetParent(hiddenStanceCrestObj.transform, false);
                hiddenStanceEyePupilRect = pupilObj.AddComponent<RectTransform>();
                hiddenStanceEyePupilRect.anchorMin = Vector2.zero;
                hiddenStanceEyePupilRect.anchorMax = Vector2.one;
                hiddenStanceEyePupilRect.offsetMin = Vector2.zero;
                hiddenStanceEyePupilRect.offsetMax = Vector2.zero;
                hiddenStanceEyePupilImg = pupilObj.AddComponent<Image>();
                hiddenStanceEyePupilImg.sprite = pupilSprite;
                hiddenStanceEyePupilImg.preserveAspect = true;
                hiddenStanceEyePupilImg.raycastTarget = false;
            }
            else if (fieldCardToken != null && hiddenStanceCrestObj.transform.parent != fieldCardToken.transform)
            {
                hiddenStanceCrestObj.transform.SetParent(fieldCardToken.transform, false);
            }

            // On Enemy side: replaces the two hidden A/B gems right at bottom-center (0, -66) at crisp 50x50!
            // On Player side: floats subtly above at (0, 60) at 42x42 while player's A/B gems stay visible below.
            var rtEye = hiddenStanceCrestObj.GetComponent<RectTransform>();
            hiddenStanceEyeBasePos = isPlayerSide ? new Vector2(0f, 60f) : new Vector2(0f, -66f);
            if (rtEye != null)
            {
                rtEye.sizeDelta = isPlayerSide ? new Vector2(42f, 42f) : new Vector2(50f, 50f);
                rtEye.anchoredPosition = hiddenStanceEyeBasePos;
            }

            if (hiddenStanceCrestBg != null)
            {
                hiddenStanceCrestBg.color = Color.white;
                if (hiddenStanceEyeBloomImg != null) hiddenStanceEyeBloomImg.color = new Color(0.72f, 0.22f, 1.0f, 0.52f);
                if (hiddenStanceEyePupilImg != null) hiddenStanceEyePupilImg.color = Color.white;
            }

            if (!displayedHiddenStanceEye)
            {
                displayedHiddenStanceEye = true;
                if (hiddenStanceCrestTransitionCo != null) StopCoroutine(hiddenStanceCrestTransitionCo);
                if (gameObject.activeInHierarchy)
                {
                    hiddenStanceCrestTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        hiddenStanceCrestObj, hiddenStanceCrestCanvasGroup, hiddenStanceCrestObj.GetComponent<RectTransform>(),
                        true, 0.24f, 0.18f, () => hiddenStanceCrestTransitionCo = null));
                }
                else
                {
                    hiddenStanceCrestObj.SetActive(true);
                    if (hiddenStanceCrestCanvasGroup != null) hiddenStanceCrestCanvasGroup.alpha = 1f;
                }
            }
            else if (!hiddenStanceCrestObj.activeSelf)
            {
                hiddenStanceCrestObj.SetActive(true);
            }
            hiddenStanceCrestObj.transform.SetAsLastSibling();
        }

        public void UpdateLaneLockVisual(int lockedTurns)
        {
            if (laneLockedOverlayObj != null) laneLockedOverlayObj.SetActive(false);

            bool show = lockedTurns > 0 && currentCardData == null;
            bool prev = isFrozenLaneVfxActive;
            isFrozenLaneVfxActive = show;

            if (show && frozenLaneVfxRoot == null)
            {
                frozenLaneVfxRoot = new GameObject("FrozenLaneLockVFX");
                frozenLaneVfxRoot.transform.SetParent(transform, false);
                var rt = frozenLaneVfxRoot.AddComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                rt.sizeDelta = new Vector2(138f, 138f);
                rt.anchoredPosition = Vector2.zero;

                frozenLaneVfxCg = frozenLaneVfxRoot.AddComponent<CanvasGroup>();
                frozenLaneVfxCg.blocksRaycasts = false;
                frozenLaneVfxCg.interactable = false;

                frozenLaneVfxImg = frozenLaneVfxRoot.AddComponent<Image>();
                frozenLaneVfxImg.sprite = LoadStatusVfxSpriteCached(ref s_frozenLaneLockSprite, "StatusVFX/vfx_frozen_lane_lock");
                frozenLaneVfxImg.preserveAspect = true;
                frozenLaneVfxImg.color = Color.white;
                frozenLaneVfxImg.raycastTarget = false;

                frozenLaneVfxRoot.SetActive(false);
            }

            if (show != prev)
            {
                if (frozenLaneFadeCo != null) StopCoroutine(frozenLaneFadeCo);
                if (frozenLaneVfxRoot != null && isActiveAndEnabled && gameObject.activeInHierarchy)
                {
                    frozenLaneFadeCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        frozenLaneVfxRoot, frozenLaneVfxCg, frozenLaneVfxRoot.GetComponent<RectTransform>(),
                        show, 0.24f, 0.22f, () => frozenLaneFadeCo = null));
                }
                else if (frozenLaneVfxRoot != null)
                {
                    frozenLaneVfxRoot.SetActive(show);
                    if (frozenLaneVfxCg != null) frozenLaneVfxCg.alpha = show ? 1f : 0f;
                }
            }
            else if (show && frozenLaneVfxRoot != null)
            {
                if (!frozenLaneVfxRoot.activeSelf) frozenLaneVfxRoot.SetActive(true);
                frozenLaneVfxRoot.transform.SetAsLastSibling();
            }
        }

        public void UpdateSlotTrapVisual(int trapDmg)
        {
            if (slotTrapTriggerCo != null) return; // Don't interrupt active snap-shut burst!

            bool show = trapDmg > 0 && currentCardData == null;
            bool prev = isSlotTrapVfxActive;
            isSlotTrapVfxActive = show;

            if (show && slotTrapVfxRoot == null)
            {
                var sp = LoadStatusVfxSpriteCached(ref s_slotTrapArmedSprite, "StatusVFX/vfx_slot_trap_armed");
                var addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

                slotTrapVfxRoot = new GameObject("SlotTrapArmedVFX");
                slotTrapVfxRoot.transform.SetParent(transform, false);
                var rt = slotTrapVfxRoot.AddComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                rt.sizeDelta = new Vector2(118f, 118f);
                rt.anchoredPosition = Vector2.zero;

                slotTrapVfxCg = slotTrapVfxRoot.AddComponent<CanvasGroup>();
                slotTrapVfxCg.blocksRaycasts = false;
                slotTrapVfxCg.interactable = false;

                // Soft additive crimson-amber warning glow behind the iron jaws
                var gObj = new GameObject("TrapGlow");
                gObj.transform.SetParent(slotTrapVfxRoot.transform, false);
                var gRt = gObj.AddComponent<RectTransform>();
                gRt.anchorMin = Vector2.zero;
                gRt.anchorMax = Vector2.one;
                gRt.offsetMin = new Vector2(-8f, -8f);
                gRt.offsetMax = new Vector2(8f, 8f);
                slotTrapGlowImg = gObj.AddComponent<Image>();
                slotTrapGlowImg.sprite = sp;
                slotTrapGlowImg.preserveAspect = true;
                slotTrapGlowImg.color = new Color(1.0f, 0.28f, 0.12f, 0.42f);
                slotTrapGlowImg.raycastTarget = false;
                if (addMat != null) slotTrapGlowImg.material = addMat;

                // Crisp painted serrated iron bear-trap
                var mObj = new GameObject("TrapJaws");
                mObj.transform.SetParent(slotTrapVfxRoot.transform, false);
                var mRt = mObj.AddComponent<RectTransform>();
                mRt.anchorMin = Vector2.zero;
                mRt.anchorMax = Vector2.one;
                mRt.offsetMin = Vector2.zero;
                mRt.offsetMax = Vector2.zero;
                slotTrapVfxImg = mObj.AddComponent<Image>();
                slotTrapVfxImg.sprite = sp;
                slotTrapVfxImg.preserveAspect = true;
                slotTrapVfxImg.color = Color.white;
                slotTrapVfxImg.raycastTarget = false;

                slotTrapVfxRoot.SetActive(false);
            }

            if (show != prev)
            {
                if (slotTrapFadeCo != null) StopCoroutine(slotTrapFadeCo);
                if (slotTrapVfxRoot != null && isActiveAndEnabled && gameObject.activeInHierarchy)
                {
                    slotTrapFadeCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        slotTrapVfxRoot, slotTrapVfxCg, slotTrapVfxRoot.GetComponent<RectTransform>(),
                        show, 0.24f, 0.20f, () => slotTrapFadeCo = null));
                }
                else if (slotTrapVfxRoot != null)
                {
                    slotTrapVfxRoot.SetActive(show);
                    if (slotTrapVfxCg != null) slotTrapVfxCg.alpha = show ? 1f : 0f;
                }
            }
            else if (show && slotTrapVfxRoot != null)
            {
                if (!slotTrapVfxRoot.activeSelf) slotTrapVfxRoot.SetActive(true);
                slotTrapVfxRoot.transform.SetAsLastSibling();
            }
        }

        public void PlaySlotTrapTriggerBurst()
        {
            if (!isActiveAndEnabled || !gameObject.activeInHierarchy) return;
            if (slotTrapVfxRoot == null) UpdateSlotTrapVisual(1);
            if (slotTrapVfxRoot == null) return;
            if (slotTrapFadeCo != null) { StopCoroutine(slotTrapFadeCo); slotTrapFadeCo = null; }
            if (slotTrapTriggerCo != null) StopCoroutine(slotTrapTriggerCo);
            slotTrapTriggerCo = StartCoroutine(AnimateSlotTrapSnapShut());
        }

        private System.Collections.IEnumerator AnimateSlotTrapSnapShut()
        {
            isSlotTrapVfxActive = false;
            slotTrapVfxRoot.SetActive(true);
            slotTrapVfxRoot.transform.SetAsLastSibling();
            var rt = slotTrapVfxRoot.GetComponent<RectTransform>();
            if (slotTrapVfxCg != null) slotTrapVfxCg.alpha = 1f;

            // Phase 1 (0.14s): Violent jaw-clamp snap shut!
            float t = 0f;
            while (t < 0.14f)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / 0.14f);
                float sx = Mathf.Lerp(1.08f, 1.24f, p);
                float sy = Mathf.Lerp(1.08f, 0.34f, p * p); // Jaws clamp violently together vertically!
                if (rt != null) rt.localScale = new Vector3(sx, sy, 1f);
                if (slotTrapGlowImg != null) slotTrapGlowImg.color = new Color(1.0f, 0.24f, 0.10f, Mathf.Lerp(0.55f, 1.0f, p));
                yield return null;
            }

            PlayHitFlashAndShake(new Color(1.0f, 0.25f, 0.12f, 1f));

            // Phase 2 (0.28s): Hold clamped crimson bite & fade out cleanly
            t = 0f;
            while (t < 0.28f)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / 0.28f);
                if (slotTrapVfxCg != null) slotTrapVfxCg.alpha = 1f - p * p;
                yield return null;
            }

            if (rt != null) rt.localScale = Vector3.one;
            slotTrapVfxRoot.SetActive(false);
            slotTrapTriggerCo = null;
        }

        public void SetSummonHighlight(bool active)
        {
            isHighlightedForSummon = active && (currentCardData == null) && isPlayerSide;
        }

        /// <summary>
        /// Temporarily hides the landed token & aura while the card is flying from hand/deck into this slot.
        /// Keeps the summoning circle visible until touch-down so no sudden flash occurs.
        /// </summary>
        public void SetFlightHidden(bool hidden)
        {
            isFlightHidden = hidden;
            if (fieldCardToken != null && tokenCanvasGroup == null)
            {
                tokenCanvasGroup = fieldCardToken.GetComponent<CanvasGroup>();
                if (tokenCanvasGroup == null) tokenCanvasGroup = fieldCardToken.AddComponent<CanvasGroup>();
            }

            if (hidden)
            {
                if (tokenCanvasGroup != null) tokenCanvasGroup.alpha = 0f;
                if (auraRoot != null) auraRoot.SetActive(false);
                if (statusOrbsRoot != null) statusOrbsRoot.SetActive(false);
                HideAllGraphicStatusVfx();
                if (marchingStepsObj != null) marchingStepsObj.SetActive(false);
                if (traitBadgesRoot != null) traitBadgesRoot.SetActive(false);
                if (hiddenStanceCrestTransitionCo != null) { StopCoroutine(hiddenStanceCrestTransitionCo); hiddenStanceCrestTransitionCo = null; }
                displayedHiddenStanceEye = false;
                if (hiddenStanceCrestObj != null) hiddenStanceCrestObj.SetActive(false);
                if (spyCrestObj != null) spyCrestObj.SetActive(false);
                if (abilitySigilObj != null) abilitySigilObj.SetActive(false);
                if (abilitySigil2Obj != null) abilitySigil2Obj.SetActive(false);
                if (skillCastBadgeObj != null) skillCastBadgeObj.SetActive(false);
                if (summoningCircleImage != null) summoningCircleImage.gameObject.SetActive(true);
                if (innerRuneRingImage != null) innerRuneRingImage.gameObject.SetActive(true);
                if (slotAuraFlare != null) slotAuraFlare.gameObject.SetActive(true);
                if (slotFlareCore != null) slotFlareCore.gameObject.SetActive(true);
            }
            else
            {
                if (tokenCanvasGroup != null) tokenCanvasGroup.alpha = 1f;
                if (currentCardData != null)
                {
                    if (summoningCircleImage != null) summoningCircleImage.gameObject.SetActive(false);
                    if (innerRuneRingImage != null) innerRuneRingImage.gameObject.SetActive(false);
                    if (slotFlareCore != null) slotFlareCore.gameObject.SetActive(false);
                    if (slotAuraFlare != null) slotAuraFlare.color = new Color(1f, 1f, 1f, 0.12f);
                }
                if (currentMonsterInstance != null && currentCardData != null)
                {
                    UpdateAbilityAuraAndSigil(currentMonsterInstance, MonsterArtLoader.GetElementColor(currentCardData.element));
                    UpdateEvolutionStageCrest(currentMonsterInstance, false);
                    UpdateArrivalWardRing(currentMonsterInstance, false);
                    UpdateStatusOrbs(currentMonsterInstance);
                    UpdateTraitBadges(currentMonsterInstance);
                    UpdateHiddenStanceCrest(currentMonsterInstance);
                }
            }
        }

        public void SetBoardSelected(bool selected)
        {
            isSelectedOnBoard = selected && (currentCardData != null);
            RefreshTokenOutline();
        }

        public void SetAbilityTargetHighlight(bool active, bool enemyTarget = true, string customLabel = null)
        {
            isTargetedForAbility = active && (currentCardData != null) && (currentMonsterInstance != null) && currentMonsterInstance.IsAlive;
            if (isTargetedForAbility) isTargetedForEmptySlot = false;
            isEnemyAbilityTarget = enemyTarget;
            if (targetReticleBadge != null) targetReticleBadge.SetActive(false);

            bool isSacrifice = !string.IsNullOrEmpty(customLabel) && customLabel.Contains("SACRIFICE");
            Color col = isSacrifice
                ? new Color(1.00f, 0.54f, 0.12f, 1f)   // Orange: Sacrifice
                : (enemyTarget
                    ? new Color(1.00f, 0.18f, 0.26f, 1f)  // Crimson: Enemy target
                    : new Color(0.20f, 1.00f, 0.56f, 1f)); // Emerald: Ally target
            UpdateTargetCornerBrackets(isTargetedForAbility || isTargetedForEmptySlot, col);

            UpdatePersistentSkillCastBadge();
            RefreshTokenOutline();
        }

        public void SetEmptySlotTargetHighlight(bool active, string badgeLabel = "📍 PLACE HERE")
        {
            isTargetedForEmptySlot = active && (currentCardData == null) && isPlayerSide;
            if (isTargetedForEmptySlot) isTargetedForAbility = false;
            if (targetReticleBadge != null) targetReticleBadge.SetActive(false);

            UpdateTargetCornerBrackets(isTargetedForEmptySlot || isTargetedForAbility, new Color(0.22f, 0.90f, 1.00f, 1f)); // Cyan: Empty Slot
            RefreshTokenOutline();
        }

        private void EnsureTargetCornerBracketsCreated()
        {
            if (targetBracketsRoot != null) return;

            var sp = LoadStatusVfxSpriteCached(ref s_targetCornerBracketSprite, "StatusVFX/vfx_target_corner_bracket");
            var addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            targetBracketsRoot = new GameObject("TargetCornerBracketsVFX");
            targetBracketsRoot.transform.SetParent(transform, false);
            var rootRt = targetBracketsRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.sizeDelta = new Vector2(148f, 184f);
            rootRt.anchoredPosition = Vector2.zero;

            targetBracketsCg = targetBracketsRoot.AddComponent<CanvasGroup>();
            targetBracketsCg.blocksRaycasts = false;
            targetBracketsCg.interactable = false;

            // 4 corners: 0=Top-Left, 1=Top-Right, 2=Bottom-Left, 3=Bottom-Right
            Vector2[] anchors = {
                new Vector2(0f, 1f),
                new Vector2(1f, 1f),
                new Vector2(0f, 0f),
                new Vector2(1f, 0f)
            };
            Vector3[] flips = {
                new Vector3(1f, 1f, 1f),
                new Vector3(-1f, 1f, 1f),
                new Vector3(1f, -1f, 1f),
                new Vector3(-1f, -1f, 1f)
            };

            for (int i = 0; i < 4; i++)
            {
                var cObj = new GameObject($"TargetCorner_{i}");
                cObj.transform.SetParent(targetBracketsRoot.transform, false);
                var cRt = cObj.AddComponent<RectTransform>();
                cRt.anchorMin = anchors[i];
                cRt.anchorMax = anchors[i];
                cRt.pivot = new Vector2(0.18f, 0.82f);
                cRt.sizeDelta = new Vector2(40f, 40f);
                cRt.localScale = flips[i];

                // Soft additive outer bloom layer so brackets pop unmistakably on Mobile & PC
                var glowObj = new GameObject("Glow");
                glowObj.transform.SetParent(cObj.transform, false);
                var gRt = glowObj.AddComponent<RectTransform>();
                gRt.anchorMin = Vector2.zero;
                gRt.anchorMax = Vector2.one;
                gRt.offsetMin = new Vector2(-4f, -4f);
                gRt.offsetMax = new Vector2(4f, 4f);
                var gImg = glowObj.AddComponent<Image>();
                gImg.sprite = sp;
                gImg.preserveAspect = true;
                gImg.raycastTarget = false;
                if (addMat != null) gImg.material = addMat;

                // Crisp painted fantasy spearpoint corner bracket
                var mainObj = new GameObject("Blade");
                mainObj.transform.SetParent(cObj.transform, false);
                var mRt = mainObj.AddComponent<RectTransform>();
                mRt.anchorMin = Vector2.zero;
                mRt.anchorMax = Vector2.one;
                mRt.offsetMin = Vector2.zero;
                mRt.offsetMax = Vector2.zero;
                var mImg = mainObj.AddComponent<Image>();
                mImg.sprite = sp;
                mImg.preserveAspect = true;
                mImg.raycastTarget = false;

                targetBracketRects[i] = cRt;
                targetBracketGlows[i] = gImg;
                targetBracketImages[i] = mImg;
            }

            targetBracketsRoot.SetActive(false);
        }

        private void UpdateTargetCornerBrackets(bool show, Color color)
        {
            targetBracketColor = color;
            bool prev = isTargetBracketsActive;
            isTargetBracketsActive = show;

            if (show)
            {
                EnsureTargetCornerBracketsCreated();
                if (targetBracketsRoot != null) targetBracketsRoot.transform.SetAsLastSibling();
            }

            if (show != prev)
            {
                if (targetBracketsFadeCo != null) StopCoroutine(targetBracketsFadeCo);
                if (targetBracketsRoot != null && isActiveAndEnabled && gameObject.activeInHierarchy)
                {
                    targetBracketsFadeCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        targetBracketsRoot, targetBracketsCg, null, show, 0.16f, 0.14f, () => targetBracketsFadeCo = null));
                }
                else if (targetBracketsRoot != null)
                {
                    targetBracketsRoot.SetActive(show);
                    if (targetBracketsCg != null) targetBracketsCg.alpha = show ? 1f : 0f;
                }
            }
            else if (show && targetBracketsRoot != null)
            {
                if (!targetBracketsRoot.activeSelf) targetBracketsRoot.SetActive(true);
                targetBracketsRoot.transform.SetAsLastSibling();
            }
        }

        private void EnsureTargetReticleCreated()
        {
            if (targetReticleBadge != null) return;
            targetReticleBadge = GameBootstrapper.CreatePanel(transform, "TargetReticleBadge",
                new Color(0.78f, 0.12f, 0.18f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 76f), new Vector2(132f, 24f));
            targetReticleBg = targetReticleBadge.GetComponent<Image>();
            targetReticleBg.raycastTarget = false;
            var outline = targetReticleBadge.AddComponent<Outline>();
            outline.effectColor = new Color(1f, 0.88f, 0.35f, 1f);
            outline.effectDistance = new Vector2(1.5f, 1.5f);

            targetReticleText = GameBootstrapper.CreateText(targetReticleBadge.transform, "TargetReticleText",
                "🎯 CLICK TARGET", 11, Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(128f, 22f));
            targetReticleText.fontStyle = FontStyle.Bold;
            targetReticleText.raycastTarget = false;
            GameBootstrapper.AddTextShadow(targetReticleText);
            targetReticleBadge.SetActive(false);
        }

        private void EnsureSkillCastBadgeCreated()
        {
            if (skillCastBadgeObj != null) return;
            skillCastBadgeObj = GameBootstrapper.CreatePanel(transform, "SkillCastBadge",
                new Color(0.06f, 0.36f, 0.68f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 76f), new Vector2(142f, 24f));
            skillCastBadgeBg = skillCastBadgeObj.GetComponent<Image>();
            skillCastBadgeBg.raycastTarget = false;
            skillCastBadgeOutline = skillCastBadgeObj.AddComponent<Outline>();
            skillCastBadgeOutline.effectColor = new Color(0.35f, 0.92f, 1f, 1f);
            skillCastBadgeOutline.effectDistance = new Vector2(1.5f, 1.5f);

            skillCastBadgeText = GameBootstrapper.CreateText(skillCastBadgeObj.transform, "SkillCastText",
                "⚡🔵 SKILL USED", 10, Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(138f, 22f));
            skillCastBadgeText.fontStyle = FontStyle.Bold;
            skillCastBadgeText.raycastTarget = false;
            GameBootstrapper.AddTextShadow(skillCastBadgeText);
            skillCastBadgeObj.SetActive(false);
        }

        public void PlaySkillCastHighlight(int skillIndex, string shortSkillName)
        {
            if (!gameObject.activeInHierarchy || currentMonsterInstance == null || !currentMonsterInstance.IsAlive)
                return;
            // V4.2 Anti-Leakage: Never reveal whether enemy armed Stance A (Blue) vs Stance B (Red)!
            if (!isPlayerSide && currentMonsterInstance.hasHiddenStance)
                return;

            EnsureSkillCastBadgeCreated();
            if (skillCastHighlightCoroutine != null)
            {
                StopCoroutine(skillCastHighlightCoroutine);
                skillCastHighlightCoroutine = null;
            }
            skillCastHighlightCoroutine = StartCoroutine(SkillCastHighlightRoutine(skillIndex, shortSkillName));
        }

        private System.Collections.IEnumerator SkillCastHighlightRoutine(int skillIndex, string shortSkillName)
        {
            Color accent = skillIndex == 0 ? Skill1BlueColor : Skill2RedColor;
            Color bgCol = skillIndex == 0
                ? new Color(0.05f, 0.34f, 0.66f, 0.98f)
                : new Color(0.68f, 0.10f, 0.18f, 0.98f);
            string emoji = skillIndex == 0 ? "🔵" : "🔴";

            isFlashingSkillCast = true;
            flashingSkillCastColor = accent;
            RefreshTokenOutline();

            if (skillCastBadgeObj != null) skillCastBadgeObj.SetActive(false);

            GameObject activeSigil = (skillIndex == 1 && abilitySigil2Obj != null && abilitySigil2Obj.activeSelf)
                ? abilitySigil2Obj
                : abilitySigilObj;

            float duration = 1.1f;
            float elapsed = 0f;
            while (elapsed < duration && currentMonsterInstance != null && currentMonsterInstance.IsAlive)
            {
                elapsed += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                if (activeSigil != null && activeSigil.activeSelf)
                {
                    float sigScale = 1f + 0.28f * Mathf.Sin(Mathf.Clamp01(elapsed / 0.55f) * Mathf.PI);
                    activeSigil.transform.localScale = new Vector3(sigScale, sigScale, 1f);
                }
                yield return null;
            }

            if (activeSigil != null) activeSigil.transform.localScale = Vector3.one;

            isFlashingSkillCast = false;
            skillCastHighlightCoroutine = null;
            UpdatePersistentSkillCastBadge();
            RefreshTokenOutline();
        }

        private void UpdatePersistentSkillCastBadge()
        {
            // Programmatic "SKILL USED" colored text boxes disabled globally (gem checkmark pip already shows used state!)
            if (skillCastBadgeObj != null) skillCastBadgeObj.SetActive(false);
            return;
#pragma warning disable CS0162
            if (skillCastHighlightCoroutine != null) return;

            if (isTargetedForAbility || currentMonsterInstance == null || !currentMonsterInstance.IsAlive ||
                !currentMonsterInstance.hasUsedActiveThisTurn || !currentMonsterInstance.HasActiveSkill)
            {
                if (skillCastBadgeObj != null) skillCastBadgeObj.SetActive(false);
                return;
            }

            EnsureSkillCastBadgeCreated();
            if (skillCastBadgeObj == null) return;

            var gm = GameManager.Instance;
            var ownerPlayer = gm != null ? (isPlayerSide ? gm.humanPlayer : gm.aiPlayer) : null;
            bool used0 = currentMonsterInstance.HasActiveSkillAt(0) && currentMonsterInstance.IsActiveSkillUsed(0, ownerPlayer);
            if (currentMonsterInstance.hasHiddenStance)
            {
                // Hidden-Stance cards use the dedicated top Crest (STANCE A / STANCE B / SECRET) instead of generic Skill 1/2 badge
                skillCastBadgeObj.SetActive(false);
                return;
            }
            bool used1 = currentMonsterInstance.HasActiveSkillAt(1) && currentMonsterInstance.IsActiveSkillUsed(1, ownerPlayer);
            if (!used0 && !used1)
            {
                skillCastBadgeObj.SetActive(false);
                return;
            }

            string label;
            Color bgCol;
            Color borderCol;
            if (used0 && used1)
            {
                label = "✓ USED 🔵+🔴 SKILLS";
                bgCol = new Color(0.24f, 0.14f, 0.42f, 0.94f);
                borderCol = new Color(0.45f, 0.95f, 0.65f, 0.95f);
            }
            else if (used1 && currentMonsterInstance.HasActiveSkillAt(1))
            {
                string sName = CombatSystem.GetShortSkillName(currentMonsterInstance.actives[1]);
                label = $"✓🔴 {sName}";
                bgCol = new Color(0.48f, 0.10f, 0.16f, 0.92f);
                borderCol = new Color(1f, 0.42f, 0.50f, 0.92f);
            }
            else if (currentMonsterInstance.HasActiveSkillAt(0))
            {
                string sName = CombatSystem.GetShortSkillName(currentMonsterInstance.actives[0]);
                label = $"✓🔵 {sName}";
                bgCol = new Color(0.06f, 0.28f, 0.52f, 0.92f);
                borderCol = new Color(0.35f, 0.88f, 1f, 0.92f);
            }
            else
            {
                skillCastBadgeObj.SetActive(false);
                return;
            }

            skillCastBadgeObj.SetActive(true);
            skillCastBadgeObj.transform.localScale = Vector3.one;
            skillCastBadgeObj.transform.SetAsLastSibling();
            if (skillCastBadgeBg != null) skillCastBadgeBg.color = bgCol;
            if (skillCastBadgeOutline != null) skillCastBadgeOutline.effectColor = borderCol;
            if (skillCastBadgeText != null)
            {
                skillCastBadgeText.text = label;
                skillCastBadgeText.color = new Color(0.92f, 1f, 0.95f, 1f);
            }
        }

        private void RefreshTokenOutline()
        {
            // Zero procedural rectangular outlines on battlefield cards
            if (tokenOutline != null) tokenOutline.enabled = false;
        }

        public void OnPointerClick(PointerEventData eventData)
        {
            if (BattleUIManager.Instance == null) return;

            // If we are currently selecting a target for an active ability or spell, single-click immediately selects this slot as the target!
            if (BattleUIManager.Instance.IsSelectingAnyTarget)
            {
                BattleUIManager.Instance.OnSlotClicked(slotIndex, isPlayerSide);
                return;
            }

            bool isMobile = UILayoutProfile.IsMobile;

            // Mobile: Double-Tap opens Details Popup for any occupied monster on the board!
            if (isMobile && eventData != null && eventData.clickCount >= 2 && currentCardData != null)
            {
                BattleUIManager.Instance.ShowMonsterDetails(currentCardData, currentMonsterInstance, isPlayerSide);
                BattleUIManager.Instance.OpenMobileInspectPopup();
                return;
            }

            if (!isMobile && eventData != null && eventData.clickCount >= 2 && isPlayerSide &&
                currentMonsterInstance != null && currentMonsterInstance.HasActiveSkill)
            {
                BattleUIManager.Instance.OnSlotAbilityButtonClicked(slotIndex, 0);
                return;
            }

            BattleUIManager.Instance.OnSlotClicked(slotIndex, isPlayerSide);
            if (!isMobile && currentCardData != null)
            {
                BattleUIManager.Instance.ShowMonsterDetails(currentCardData, currentMonsterInstance, isPlayerSide);
            }
        }

        public void SetSigilHovered(bool hovered)
        {
            isSigilHovered = hovered;
            if (hovered && currentCardData != null && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ShowMonsterDetails(currentCardData, currentMonsterInstance, isPlayerSide);
            }
        }

        public void SetSigil2Hovered(bool hovered)
        {
            isSigil2Hovered = hovered;
            if (hovered && currentCardData != null && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ShowMonsterDetails(currentCardData, currentMonsterInstance, isPlayerSide);
            }
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            if (isHovered) return;
            isHovered = true;
            if (currentCardData != null && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ShowMonsterDetails(currentCardData, currentMonsterInstance, isPlayerSide);
            }
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            if (!isHovered) return;
            isHovered = false;
        }

        private void Update()
        {
            // 1. Occupied Slot: Static Card Scale (Rock-solid for Ability Sigil) + Steady Aura & Floating Status Orbs
            if (fieldCardToken != null && fieldCardToken.activeSelf)
            {
                fieldCardToken.transform.localScale = Vector3.one;

                if (isMarchingActive && marchingStepsObj != null && marchingStepsObj.activeSelf)
                {
                    float stepPhase = Time.unscaledTime * 3.0f + slotIndex * 0.7f;
                    // Clear, crisp alternating spectral footsteps (translucent yet clearly visible over any art)
                    float leftAlpha = Mathf.Lerp(0.34f, 0.98f, 0.5f + 0.5f * Mathf.Sin(stepPhase));
                    float rightAlpha = Mathf.Lerp(0.34f, 0.98f, 0.5f - 0.5f * Mathf.Sin(stepPhase));
                    if (marchingLeftFootImg != null)
                        marchingLeftFootImg.color = new Color(0.92f, 0.98f, 1f, leftAlpha);
                    if (marchingRightFootImg != null)
                        marchingRightFootImg.color = new Color(0.92f, 0.98f, 1f, rightAlpha);
                }

                PulseParticleSlotGlow(ref burnParticleSlot, 9.2f, 0.0f);
                PulseParticleSlotGlow(ref poisonParticleSlot, 5.4f, 1.3f);
                PulseParticleSlotGlow(ref bleedParticleSlot, 4.6f, 2.7f);
                PulseParticleSlotGlow(ref contagionParticleSlot, 3.8f, 4.1f);
                if (curseTopSlot.root != null && curseTopSlot.root.activeSelf)
                {
                    float nowC = Time.unscaledTime;
                    if (curseTopSlot.iconRect != null)
                        curseTopSlot.iconRect.localRotation = Quaternion.Euler(0f, 0f, -nowC * 58f);
                    if (curseTopSlot.rimGlowImage != null)
                    {
                        Color cc = curseTopSlot.rimGlowBaseColor;
                        cc.a = Mathf.Lerp(0.24f, 0.54f, 0.5f + 0.5f * Mathf.Sin(nowC * 4.2f + slotIndex * 1.5f));
                        curseTopSlot.rimGlowImage.color = cc;
                    }
                }
                if (silenceTopSlot.root != null && silenceTopSlot.root.activeSelf)
                {
                    float nowS = Time.unscaledTime;
                    if (silenceTopSlot.iconRect != null)
                        silenceTopSlot.iconRect.anchoredPosition = new Vector2(0f, 3f + Mathf.Sin(nowS * 3.0f + slotIndex * 1.3f) * 1.4f);
                    if (silenceTopSlot.rimGlowImage != null)
                    {
                        Color sc = silenceTopSlot.rimGlowBaseColor;
                        sc.a = Mathf.Lerp(0.24f, 0.52f, 0.5f + 0.5f * Mathf.Sin(nowS * 3.6f + slotIndex * 1.9f));
                        silenceTopSlot.rimGlowImage.color = sc;
                    }
                }
                if (isFreezeVisualActive && !isFreezeTransitioning && freezeIceFrameImage != null)
                {
                    // Very subtle, calm icy glass glint fading gently in and out
                    float iceGlint = Mathf.Lerp(0.84f, 1.00f, 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 1.45f + slotIndex * 1.1f));
                    freezeIceFrameImage.color = new Color(0.88f, 0.96f, 1.0f, iceGlint);
                }
                if (isStealthVisualActive && !isStealthTransitioning && !isDodgeVanishing && !isFlightHidden && fieldCardToken != null)
                {
                    if (tokenCanvasGroup == null)
                    {
                        tokenCanvasGroup = fieldCardToken.GetComponent<CanvasGroup>();
                        if (tokenCanvasGroup == null) tokenCanvasGroup = fieldCardToken.AddComponent<CanvasGroup>();
                    }
                    float phaseAlpha = Mathf.Lerp(0.40f, 0.78f, 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 2.0f + slotIndex * 1.35f));
                    tokenCanvasGroup.alpha = phaseAlpha;
                }
                if (isLeechVisualActive && leechRingImage != null && leechRingRoot != null && leechRingRoot.activeSelf)
                {
                    float nowL = Time.unscaledTime;
                    if (!isBloodSiphonVisualMode)
                    {
                        // Life Leech (#22 — swapped to Siphon visual): Always vividly glowing at rest (0.88 alpha), with a subtle crisp 2-beat biting clench!
                        leechRingImage.transform.localRotation = Quaternion.identity;
                        float cyc = (nowL + slotIndex * 0.43f) % 2.15f;
                        float beat = 0f;
                        if (cyc < 0.20f)
                        {
                            // Beat 1 (subtle crisp clench)
                            beat = Mathf.Sin((cyc / 0.20f) * Mathf.PI);
                        }
                        else if (cyc >= 0.27f && cyc < 0.47f)
                        {
                            // Beat 2 (slightly lighter follow-up clench)
                            beat = 0.78f * Mathf.Sin(((cyc - 0.27f) / 0.20f) * Mathf.PI);
                        }
                        float sc = 1.0f + 0.11f * beat;
                        leechRingImage.transform.localScale = new Vector3(sc, sc, 1f);
                        float a = Mathf.Lerp(0.88f, 1.0f, beat);
                        leechRingImage.color = new Color(1.0f, Mathf.Lerp(0.86f, 1.0f, beat), Mathf.Lerp(0.86f, 1.0f, beat), a);
                    }
                    else
                    {
                        // Blood Siphon (#30 — swapped to original Leech visual): Dark-blood fanged crimson ring rotating clockwise
                        leechRingImage.transform.localRotation = Quaternion.Euler(0f, 0f, -nowL * 36f);
                        leechRingImage.transform.localScale = Vector3.one;
                        float pulse = Mathf.Lerp(0.84f, 1.0f, 0.5f + 0.5f * Mathf.Sin(nowL * 4.4f + slotIndex * 1.4f));
                        leechRingImage.color = new Color(1.0f, 1.0f, 1.0f, pulse);
                    }
                }
                if (isDisarmVisualActive && disarmSwordImage != null && disarmSwordRoot != null && disarmSwordRoot.activeSelf)
                {
                    float nowD = Time.unscaledTime + slotIndex * 0.41f;
                    float scD = 1.0f + 0.04f * Mathf.Sin(nowD * 3.0f);
                    disarmSwordImage.rectTransform.localScale = new Vector3(scD, scD, 1f);
                    float glowD = Mathf.Lerp(0.88f, 1.0f, 0.5f + 0.5f * Mathf.Sin(nowD * 4.2f));
                    disarmSwordImage.color = new Color(1.0f, glowD, glowD, 1f);
                }
                if (isSkillLockVisualActive)
                {
                    float nowLk = Time.unscaledTime + slotIndex * 0.57f;
                    float tilt = Mathf.Sin(nowLk * 2.6f) * 3.2f;
                    if (sigil1LockObj != null && sigil1LockObj.activeSelf)
                        sigil1LockObj.transform.localRotation = Quaternion.Euler(0f, 0f, tilt);
                    if (sigil2LockObj != null && sigil2LockObj.activeSelf)
                        sigil2LockObj.transform.localRotation = Quaternion.Euler(0f, 0f, -tilt);
                    if (hiddenEyeLockObj != null && hiddenEyeLockObj.activeSelf)
                        hiddenEyeLockObj.transform.localRotation = Quaternion.Euler(0f, 0f, tilt);
                }
                if (isWeakenVisualActive && weakenArrowImage != null && weakenArrowRoot != null && weakenArrowRoot.activeSelf)
                {
                    // Smooth downward draining glide directly above ATK
                    float cycle = Mathf.Repeat(Time.unscaledTime * 0.88f + slotIndex * 0.31f, 1f);
                    float yOff = Mathf.Lerp(5.5f, -4.0f, cycle * cycle * (3f - 2f * cycle));
                    float a = cycle < 0.16f ? Mathf.Lerp(0.38f, 1.0f, cycle / 0.16f)
                            : (cycle > 0.80f ? Mathf.Lerp(1.0f, 0.38f, (cycle - 0.80f) / 0.20f) : 1.0f);
                    float stretchY = 1.0f + Mathf.Sin(cycle * Mathf.PI) * 0.10f;
                    var imgRt = weakenArrowImage.rectTransform;
                    imgRt.anchoredPosition = new Vector2(0f, yOff);
                    imgRt.localScale = new Vector3(1f / Mathf.Sqrt(stretchY), stretchY, 1f);
                    weakenArrowImage.color = new Color(1.0f, 1.0f, 1.0f, a);
                }
                if (isVulnerableVisualActive && vulnerableShieldImage != null && vulnerableShieldRoot != null && vulnerableShieldRoot.activeSelf)
                {
                    // Brittle fracture tremor burst + molten crack pulse directly above DEF
                    float nowV = Time.unscaledTime + slotIndex * 0.47f;
                    float beat = Mathf.Repeat(nowV * 0.74f, 1f);
                    float tremorEnv = beat < 0.28f ? Mathf.Sin((beat / 0.28f) * Mathf.PI) : 0f;
                    float rotZ = Mathf.Sin(nowV * 44f) * 6.5f * tremorEnv + Mathf.Sin(nowV * 2.4f) * 2.2f;
                    float jitterX = Mathf.Cos(nowV * 52f) * 1.15f * tremorEnv;
                    float pulseSc = 1.00f + 0.055f * Mathf.Sin(nowV * 3.8f) + tremorEnv * 0.06f;
                    var imgRt = vulnerableShieldImage.rectTransform;
                    imgRt.anchoredPosition = new Vector2(jitterX, Mathf.Sin(nowV * 2.6f) * 1.4f);
                    imgRt.localRotation = Quaternion.Euler(0f, 0f, rotZ);
                    imgRt.localScale = new Vector3(pulseSc, pulseSc, 1f);
                    float glow = Mathf.Lerp(0.88f, 1.0f, 0.5f + 0.5f * Mathf.Sin(nowV * 4.2f) + tremorEnv * 0.3f);
                    vulnerableShieldImage.color = new Color(1.0f, glow, glow, 1.0f);
                }
                if (displayedEvoStage > 0 && evoCrestRoot != null && evoCrestRoot.activeSelf && evoCrestRect != null)
                {
                    // ALWAYS stay strictly behind fieldCardToken (never ping-ponging with cardGroundShadowObj!)
                    if (fieldCardToken != null && evoCrestRoot.transform.GetSiblingIndex() >= fieldCardToken.transform.GetSiblingIndex())
                        evoCrestRoot.transform.SetSiblingIndex(Mathf.Max(0, fieldCardToken.transform.GetSiblingIndex()));

                    // Lock 100% pixel-aligned strictly behind fieldCardToken (tracks card position, size & scale!)
                    if (fieldCardToken != null)
                    {
                        var tokRt = fieldCardToken.transform as RectTransform;
                        if (tokRt != null)
                        {
                            evoCrestRect.anchoredPosition = tokRt.anchoredPosition;
                            evoCrestRect.sizeDelta = tokRt.sizeDelta;
                            evoCrestRect.localScale = tokRt.localScale;
                        }
                    }
                    if (evoRimImage != null)
                    {
                        float nowE = Time.unscaledTime + slotIndex * 0.61f;
                        float freq = displayedEvoStage == 1 ? 2.2f : (displayedEvoStage == 2 ? 3.2f : 4.4f);
                        float b = 0.5f + 0.5f * Mathf.Sin(nowE * freq);
                        float minA = displayedEvoStage == 1 ? 0.52f : (displayedEvoStage == 2 ? 0.72f : 0.86f);
                        float maxA = displayedEvoStage == 1 ? 0.74f : (displayedEvoStage == 2 ? 0.94f : 1.00f);
                        Color rc = displayedEvoColor;
                        rc.a = Mathf.Lerp(minA, maxA, b);
                        evoRimImage.color = rc;
                        float sc = displayedEvoStage == 1
                            ? Mathf.Lerp(0.985f, 1.015f, b)
                            : (displayedEvoStage == 2 ? Mathf.Lerp(1.00f, 1.035f, b) : Mathf.Lerp(1.015f, 1.055f, b));
                        evoRimImage.rectTransform.localScale = new Vector3(sc, sc, 1f);

                        if (evoPaintedFrameImage != null)
                        {
                            // Painted 02.jpeg energy aura frame tinted smoothly to match Element x Stage!
                            Color fc = displayedEvoColor;
                            float fMinA = displayedEvoStage == 1 ? 0.38f : (displayedEvoStage == 2 ? 0.62f : 0.80f);
                            float fMaxA = displayedEvoStage == 1 ? 0.56f : (displayedEvoStage == 2 ? 0.84f : 0.98f);
                            fc.a = Mathf.Lerp(fMinA, fMaxA, b);
                            evoPaintedFrameImage.color = fc;
                            float fSc = displayedEvoStage == 1
                                ? Mathf.Lerp(0.99f, 1.01f, b)
                                : (displayedEvoStage == 2 ? Mathf.Lerp(1.00f, 1.022f, b) : Mathf.Lerp(1.008f, 1.035f, b));
                            evoPaintedFrameImage.rectTransform.localScale = new Vector3(fSc, fSc, 1f);
                        }
                        if (evoEdgeWrapImage != null && evoEdgeWrapImage.gameObject.activeSelf)
                        {
                            // Deeper feathered 4-edge rim-light spill over the card's outer border so the card blends organically with the aura!
                            Color wc = displayedEvoColor;
                            float wMinA = displayedEvoStage == 1 ? 0.34f : (displayedEvoStage == 2 ? 0.48f : 0.62f);
                            float wMaxA = displayedEvoStage == 1 ? 0.50f : (displayedEvoStage == 2 ? 0.68f : 0.84f);
                            wc.a = Mathf.Lerp(wMinA, wMaxA, b) * (evoCrestCanvasGroup != null ? evoCrestCanvasGroup.alpha : 1f);
                            evoEdgeWrapImage.color = wc;
                        }
                    }
                }
                // Whisper Floating Hover for Combat Monsters ONLY (Barriers stay 100% solid & grounded!)
                UpdateMonsterHoverAndShadow();
                if (isArrivalWardVisualActive && arrivalWardBackRoot != null && arrivalWardBackRoot.activeSelf)
                {
                    // Keep Back Arc strictly behind fieldCardToken while Front Arc sweeps ON TOP (without dirtying Canvas every frame!)
                    if (fieldCardToken != null)
                    {
                        int tokIdx = fieldCardToken.transform.GetSiblingIndex();
                        if (arrivalWardBackRoot.transform.GetSiblingIndex() >= tokIdx)
                            arrivalWardBackRoot.transform.SetSiblingIndex(Mathf.Max(0, tokIdx));

                        var tokRt = fieldCardToken.transform as RectTransform;
                        if (tokRt != null && arrivalWardBackRect != null)
                        {
                            arrivalWardBackRect.anchoredPosition = tokRt.anchoredPosition + new Vector2(0f, -4f);
                            arrivalWardBackRect.localScale = tokRt.localScale;
                        }
                    }
                    if (arrivalWardFrontRoot != null && arrivalWardFrontRoot.activeSelf)
                    {
                        var p = arrivalWardFrontRoot.transform.parent;
                        if (p != null && arrivalWardFrontRoot.transform.GetSiblingIndex() != p.childCount - 1)
                            arrivalWardFrontRoot.transform.SetAsLastSibling();
                    }

                    float nowAw = Time.unscaledTime + slotIndex * 0.73f;
                    float pulseAw = 0.86f + 0.14f * Mathf.Sin(nowAw * 2.6f);
                    Color awCol = new Color(1.00f, 0.96f, 0.86f, pulseAw);
                    if (arrivalWardBackImg != null) arrivalWardBackImg.color = awCol;
                    if (arrivalWardFrontImg != null) arrivalWardFrontImg.color = awCol;
                }
                if (isTauntBarrierActive && tauntBarrierRoot != null && tauntBarrierRoot.activeSelf)
                {
                    float nowTb = Time.unscaledTime + slotIndex * 0.51f;
                    float pulse = 0.5f + 0.5f * Mathf.Sin(nowTb * 2.8f);
                    Color tc = Color.Lerp(new Color(0.92f, 0.90f, 0.86f, 1f), Color.white, pulse);
                    if (tauntBarrierLeftImg != null) tauntBarrierLeftImg.color = tc;
                    if (tauntBarrierRightImg != null) tauntBarrierRightImg.color = tc;
                }
                if (isTauntMonsterActive && tauntMonsterImg != null && tauntMonsterRoot != null && tauntMonsterRoot.activeSelf)
                {
                    float nowTm = Time.unscaledTime + slotIndex * 0.67f;
                    float pulse = 0.5f + 0.5f * Mathf.Sin(nowTm * 3.6f);
                    float sc = Mathf.Lerp(0.96f, 1.06f, pulse);
                    tauntMonsterRoot.transform.localScale = new Vector3(sc, sc, 1f);
                    tauntMonsterImg.color = Color.Lerp(new Color(0.96f, 0.86f, 0.86f, 1f), Color.white, pulse);
                }
                if (isDoubleStrikeActive && doubleStrikeRoot != null && doubleStrikeRoot.activeSelf)
                {
                    float nowDs = Time.unscaledTime + slotIndex * 0.43f;
                    float sc = 1.0f + 0.05f * Mathf.Sin(nowDs * 4.0f);
                    doubleStrikeRoot.transform.localScale = new Vector3(sc, sc, 1f);
                }
                if (isDoubleSkillActive && doubleSkillRoot != null && doubleSkillRoot.activeSelf)
                {
                    float nowDsk = Time.unscaledTime + slotIndex * 0.59f;
                    float sc = 1.0f + 0.06f * Mathf.Sin(nowDsk * 4.4f);
                    doubleSkillRoot.transform.localScale = new Vector3(sc, sc, 1f);
                }
                if (isAllAttackVisualActive && allAttackArcsRoot != null && allAttackArcsRoot.activeSelf)
                {
                    // Top-Left & Top-Right corner slash arcs color-coded by Danger Tier (1=Cleave, 2=Dual, 3=All-Atk, 4=Total Sweep!)
                    float nowA = Time.unscaledTime + slotIndex * 0.53f;
                    bool isApexDanger = multiAttackDangerTier >= 4;
                    float breath = 0.5f + 0.5f * Mathf.Sin(nowA * (isApexDanger ? 3.8f : 2.8f));
                    float glint = Mathf.Pow(0.5f + 0.5f * Mathf.Sin(nowA * (isApexDanger ? 5.6f : 4.4f)), 4f);
                    float diagShift = Mathf.Lerp(1.5f, isApexDanger ? 5.5f : 4.5f, breath) + glint * (isApexDanger ? 3.2f : 2.5f);
                    float sc = Mathf.Lerp(0.95f, isApexDanger ? 1.12f : 1.05f, breath) + glint * 0.08f;
                    float a = Mathf.Clamp01(Mathf.Lerp(0.66f, 0.96f, breath) + glint * 0.35f);

                    Color tierCol = multiAttackDangerTier switch
                    {
                        4 => new Color(1.00f, 0.10f, 0.20f, 1f), // Tier 4 (Max Danger): Total Sweep (All Board + Commander) -> Intense Crimson Red
                        3 => new Color(1.00f, 0.44f, 0.08f, 1f), // Tier 3 (High): All-Attack (All Enemy Board) -> Fiery Orange
                        2 => new Color(1.00f, 0.84f, 0.20f, 1f), // Tier 2 (Med-High): Dual Assault (Lane + Commander) -> Blazing Solar Gold
                        _ => new Color(0.24f, 0.86f, 1.00f, 1f), // Tier 1 (Tactical): Cleave (Target + Adjacent 50%) -> Sharp Electric Cyan
                    };
                    Color hotGlint = Color.Lerp(tierCol, Color.white, 0.65f);
                    Color c = Color.Lerp(tierCol, hotGlint, glint);
                    c.a = a;

                    if (allAttackArcsRoot != null)
                        allAttackArcsRoot.transform.localScale = new Vector3(1f, isPlayerSide ? 1f : -1f, 1f);

                    if (allAttackLeftArc != null)
                    {
                        allAttackLeftArc.rectTransform.anchoredPosition = new Vector2(-diagShift, diagShift);
                        allAttackLeftArc.rectTransform.localScale = new Vector3(-sc, sc, 1f);
                        allAttackLeftArc.color = c;
                    }
                    if (allAttackRightArc != null)
                    {
                        allAttackRightArc.rectTransform.anchoredPosition = new Vector2(diagShift, diagShift);
                        allAttackRightArc.rectTransform.localScale = new Vector3(sc, sc, 1f);
                        allAttackRightArc.color = c;
                    }
                }
                if (statusOrbsRoot != null && statusOrbsRoot.activeSelf && activeStatusOrbCount > 0)
                {
                    float now = Time.unscaledTime;
                    for (int i = 0; i < activeStatusOrbCount && i < statusOrbPool.Length; i++)
                    {
                        var orb = statusOrbPool[i];
                        if (orb.rect == null) continue;
                        float wave = Mathf.Sin(now * 3.1f + orb.phaseOffset);
                        orb.rect.anchoredPosition = new Vector2(orb.basePos.x, orb.basePos.y + wave * 2.2f);
                        if (orb.haloImg != null)
                        {
                            float pulseA = Mathf.Lerp(0.55f, 0.96f, 0.5f + 0.5f * Mathf.Sin(now * 4.2f + orb.phaseOffset));
                            Color hc = orb.haloColor;
                            hc.a = pulseA;
                            orb.haloImg.color = hc;
                        }
                    }
                }

                if (isAbilityReady || isAbility2Ready)
                {
                    float pulse = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 4.2f);
                    float flashPulse = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 6.5f);
                    float speedMult = (isHovered || isSigilHovered || isSigil2Hovered) ? 1.8f : 1.0f;
                    auraRotation = (auraRotation + 28f * speedMult * Time.unscaledDeltaTime) % 360f;

                    if (auraRoot != null && auraRoot.activeSelf)
                    {
                        if (auraGlowImage != null)
                        {
                            auraGlowImage.transform.localScale = Vector3.one;
                            Color gc = Color.Lerp(activeAuraColor, Color.white, 0.15f + 0.20f * pulse);
                            gc.a = (isHovered || isSigilHovered || isSigil2Hovered) ? 0.96f : Mathf.Lerp(0.58f, 0.90f, pulse);
                            auraGlowImage.color = gc;
                        }
                        if (auraRuneRingImage != null)
                        {
                            auraRuneRingImage.transform.localRotation = Quaternion.Euler(0f, 0f, auraRotation);
                            Color rc = Color.Lerp(activeAuraColor, new Color(0.84f, 0.92f, 1f), 0.35f);
                            rc.a = (isHovered || isSigilHovered || isSigil2Hovered) ? 0.85f : Mathf.Lerp(0.38f, 0.68f, pulse);
                            auraRuneRingImage.color = rc;
                        }
                    }

                    // Skill 1 / Stance A Cut Arcane Gem
                    if (abilitySigilObj != null && abilitySigilObj.activeSelf)
                    {
                        bool glow1 = isAbilityReady || isSigil1ActiveStance;
                        float targetScale1 = isSigilHovered ? 1.14f : (glow1 ? Mathf.Lerp(1.00f, 1.055f, flashPulse) : 1.0f);
                        abilitySigilObj.transform.localScale = Vector3.Lerp(abilitySigilObj.transform.localScale, Vector3.one * targetScale1, Time.deltaTime * 14f);

                        if (sigilFlashImage != null)
                        {
                            Color baseGlow = (currentMonsterInstance != null && currentMonsterInstance.hasHiddenStance)
                                ? StanceAVioletColor : Skill1BlueColor;
                            if (glow1)
                            {
                                sigilFlashImage.enabled = true;
                                Color fc = Color.Lerp(baseGlow, Color.white, isSigilHovered ? 0.50f : 0.24f);
                                fc.a = isSigilHovered ? 1.0f : (isSigil1ActiveStance ? Mathf.Lerp(0.78f, 1.0f, flashPulse) : Mathf.Lerp(0.66f, 0.96f, flashPulse));
                                sigilFlashImage.color = fc;
                                float haloSc = isSigilHovered ? 1.44f : Mathf.Lerp(1.30f, 1.40f, flashPulse);
                                sigilFlashImage.rectTransform.localScale = new Vector3(haloSc, haloSc, 1f);
                            }
                            else
                            {
                                sigilFlashImage.enabled = true;
                                sigilFlashImage.color = new Color(baseGlow.r, baseGlow.g, baseGlow.b, 0.26f);
                                sigilFlashImage.rectTransform.localScale = new Vector3(1.22f, 1.22f, 1f);
                            }
                        }
                    }

                    // Skill 2 / Stance B Cut Arcane Gem
                    if (abilitySigil2Obj != null && abilitySigil2Obj.activeSelf)
                    {
                        bool glow2 = isAbility2Ready || isSigil2ActiveStance;
                        float targetScale2 = isSigil2Hovered ? 1.14f : (glow2 ? Mathf.Lerp(1.00f, 1.055f, flashPulse) : 1.0f);
                        abilitySigil2Obj.transform.localScale = Vector3.Lerp(abilitySigil2Obj.transform.localScale, Vector3.one * targetScale2, Time.deltaTime * 14f);

                        if (sigil2FlashImage != null)
                        {
                            Color baseGlow2 = (currentMonsterInstance != null && currentMonsterInstance.hasHiddenStance)
                                ? StanceBAmberColor : Skill2RedColor;
                            if (glow2)
                            {
                                sigil2FlashImage.enabled = true;
                                Color fc = Color.Lerp(baseGlow2, Color.white, isSigil2Hovered ? 0.50f : 0.24f);
                                fc.a = isSigil2Hovered ? 1.0f : (isSigil2ActiveStance ? Mathf.Lerp(0.78f, 1.0f, flashPulse) : Mathf.Lerp(0.66f, 0.96f, flashPulse));
                                sigil2FlashImage.color = fc;
                                float haloSc = isSigil2Hovered ? 1.44f : Mathf.Lerp(1.30f, 1.40f, flashPulse);
                                sigil2FlashImage.rectTransform.localScale = new Vector3(haloSc, haloSc, 1f);
                            }
                            else
                            {
                                sigil2FlashImage.enabled = true;
                                sigil2FlashImage.color = new Color(baseGlow2.r, baseGlow2.g, baseGlow2.b, 0.26f);
                                sigil2FlashImage.rectTransform.localScale = new Vector3(1.22f, 1.22f, 1f);
                            }
                        }
                    }
                }
                else
                {
                    // Even when neither skill is ready, keep hover lift, resting gem glow, & active Stance A/B lock glow alive
                    float stancePulse = 0.5f + 0.5f * Mathf.Sin(Time.time * 3.2f);
                    bool isHS = currentMonsterInstance != null && currentMonsterInstance.hasHiddenStance;
                    if (abilitySigilObj != null && abilitySigilObj.activeSelf)
                    {
                        float s1 = isSigilHovered ? 1.11f : (isSigil1ActiveStance ? Mathf.Lerp(1.00f, 1.05f, stancePulse) : 1.0f);
                        abilitySigilObj.transform.localScale = Vector3.Lerp(abilitySigilObj.transform.localScale, Vector3.one * s1, Time.deltaTime * 14f);
                        if (sigilFlashImage != null)
                        {
                            Color baseGlow1 = isHS ? StanceAVioletColor : Skill1BlueColor;
                            sigilFlashImage.enabled = true;
                            if (isSigil1ActiveStance)
                            {
                                Color fc = Color.Lerp(baseGlow1, Color.white, 0.24f);
                                fc.a = Mathf.Lerp(0.76f, 1.0f, stancePulse);
                                sigilFlashImage.color = fc;
                                float hs = Mathf.Lerp(1.30f, 1.40f, stancePulse);
                                sigilFlashImage.rectTransform.localScale = new Vector3(hs, hs, 1f);
                            }
                            else
                            {
                                sigilFlashImage.color = new Color(baseGlow1.r, baseGlow1.g, baseGlow1.b, isSigilHovered ? 0.45f : 0.24f);
                                sigilFlashImage.rectTransform.localScale = new Vector3(1.22f, 1.22f, 1f);
                            }
                        }
                    }
                    if (abilitySigil2Obj != null && abilitySigil2Obj.activeSelf)
                    {
                        float s2 = isSigil2Hovered ? 1.11f : (isSigil2ActiveStance ? Mathf.Lerp(1.00f, 1.05f, stancePulse) : 1.0f);
                        abilitySigil2Obj.transform.localScale = Vector3.Lerp(abilitySigil2Obj.transform.localScale, Vector3.one * s2, Time.deltaTime * 14f);
                        if (sigil2FlashImage != null)
                        {
                            Color baseGlow2 = isHS ? StanceBAmberColor : Skill2RedColor;
                            sigil2FlashImage.enabled = true;
                            if (isSigil2ActiveStance)
                            {
                                Color fc = Color.Lerp(baseGlow2, Color.white, 0.24f);
                                fc.a = Mathf.Lerp(0.76f, 1.0f, stancePulse);
                                sigil2FlashImage.color = fc;
                                float hs = Mathf.Lerp(1.30f, 1.40f, stancePulse);
                                sigil2FlashImage.rectTransform.localScale = new Vector3(hs, hs, 1f);
                            }
                            else
                            {
                                sigil2FlashImage.color = new Color(baseGlow2.r, baseGlow2.g, baseGlow2.b, isSigil2Hovered ? 0.45f : 0.24f);
                                sigil2FlashImage.rectTransform.localScale = new Vector3(1.22f, 1.22f, 1f);
                            }
                        }
                    }
                }

                // Watchful ethereal breathing & smooth left-right glancing pupil on the Hidden Stance Veil Eye
                if (displayedHiddenStanceEye && hiddenStanceCrestObj != null && hiddenStanceCrestObj.activeSelf && hiddenStanceCrestTransitionCo == null)
                {
                    float nowEye = Time.time + slotIndex * 0.85f;
                    float scEye = 1.0f + 0.055f * Mathf.Sin(nowEye * 2.4f);
                    var ert = hiddenStanceCrestObj.GetComponent<RectTransform>();
                    if (ert != null)
                    {
                        ert.localScale = new Vector3(scEye, scEye, 1f);
                        ert.anchoredPosition = new Vector2(hiddenStanceEyeBasePos.x, hiddenStanceEyeBasePos.y + Mathf.Sin(nowEye * 2.0f) * 1.6f);
                    }

                    if (hiddenStanceEyePupilRect != null)
                    {
                        // Natural watchful gaze cycle (3.8s): look left -> hold -> glide right -> hold -> glide left
                        float cycle = (nowEye % 3.8f) / 3.8f;
                        float gazeNorm; // -1 = left, +1 = right
                        if (cycle < 0.28f)
                            gazeNorm = -1f; // hold left
                        else if (cycle < 0.48f)
                            gazeNorm = Mathf.Lerp(-1f, 1f, Mathf.SmoothStep(0f, 1f, (cycle - 0.28f) / 0.20f)); // glance right
                        else if (cycle < 0.78f)
                            gazeNorm = 1f; // hold right
                        else
                            gazeNorm = Mathf.Lerp(1f, -1f, Mathf.SmoothStep(0f, 1f, (cycle - 0.78f) / 0.22f)); // glance left

                        float maxShift = isPlayerSide ? 4.4f : 5.4f;
                        float px = gazeNorm * maxShift;
                        float py = -0.55f * (gazeNorm * gazeNorm); // subtle natural almond curve dip at corners
                        hiddenStanceEyePupilRect.anchoredPosition = new Vector2(px, py);
                    }
                }
            }
            // 2. Empty Slot: Clean Summoning Dais with Calm Ambient Drift & Distinct Summoning Rotation
            else if (summoningCircleImage != null && summoningCircleImage.gameObject.activeSelf && currentCardData == null)
            {
                summoningCircleImage.transform.localScale = Vector3.one;

                float spinSpeed;
                float flareAlpha;
                float ringAlpha;
                Color activeAuraColor;

                if (isTargetedForEmptySlot)
                {
                    spinSpeed = isHovered ? 170f : 120f;
                    flareAlpha = isHovered ? 0.34f : 0.24f;
                    ringAlpha = isHovered ? 0.92f : 0.78f;
                    activeAuraColor = new Color(1.0f, 0.86f, 0.50f); // Crisp antique-gold highlight when choosing target
                }
                else if (isHighlightedForSummon)
                {
                    // Active Summoning Mode: clear antique-gold runic ring so valid lanes pop immediately
                    spinSpeed = isHovered ? 130f : 85f;
                    flareAlpha = isHovered ? 0.32f : 0.24f;
                    ringAlpha = isHovered ? 0.90f : 0.76f;
                    activeAuraColor = new Color(0.98f, 0.84f, 0.48f);
                }
                else if (isHovered)
                {
                    // Direct mouse hover over empty slot: crisp illuminated moon-silver ring
                    spinSpeed = 48f;
                    flareAlpha = 0.26f;
                    ringAlpha = 0.72f;
                    activeAuraColor = new Color(0.95f, 0.97f, 1.0f);
                }
                else
                {
                    // Idle: Clearly readable sculpted moon-silver runic circle over soft grounding shadow
                    float breatheSine = 0.5f + 0.5f * Mathf.Sin(Time.time * 1.6f + slotIndex * 0.5f);
                    spinSpeed = 14f;
                    flareAlpha = Mathf.Lerp(0.20f, 0.28f, breatheSine);
                    ringAlpha = Mathf.Lerp(0.46f, 0.58f, breatheSine);
                    activeAuraColor = new Color(0.88f, 0.92f, 0.98f);
                }

                // Clean Single Runic Ring Rotation (pauses while Frozen Lane Lock is active!)
                if (!isFrozenLaneVfxActive)
                    circleRotation = (circleRotation - spinSpeed * Time.unscaledDeltaTime) % 360f;
                summoningCircleImage.transform.localRotation = Quaternion.Euler(0, 0, circleRotation);
                summoningCircleImage.color = isFrozenLaneVfxActive
                    ? new Color(0.45f, 0.80f, 1.0f, 0.28f)
                    : new Color(activeAuraColor.r, activeAuraColor.g, activeAuraColor.b, ringAlpha);

                // Subtle icy shimmer on Frozen Lane Lock (#38)
                if (isFrozenLaneVfxActive && frozenLaneVfxImg != null && frozenLaneVfxRoot != null && frozenLaneVfxRoot.activeSelf)
                {
                    float icyPulse = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 2.2f + slotIndex * 0.7f);
                    frozenLaneVfxImg.color = Color.Lerp(new Color(0.88f, 0.96f, 1.0f, 1f), Color.white, icyPulse);
                }

                // Subtle armed crimson-amber rune pulse on Slot Trap (#39)
                if (isSlotTrapVfxActive && slotTrapVfxRoot != null && slotTrapVfxRoot.activeSelf && slotTrapTriggerCo == null)
                {
                    float trapPulse = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 3.4f + slotIndex * 0.9f);
                    float trapSc = Mathf.Lerp(0.98f, 1.04f, trapPulse);
                    slotTrapVfxRoot.transform.localScale = new Vector3(trapSc, trapSc, 1f);
                    if (slotTrapGlowImg != null)
                        slotTrapGlowImg.color = new Color(1.0f, Mathf.Lerp(0.24f, 0.48f, trapPulse), 0.12f, Mathf.Lerp(0.24f, 0.68f, trapPulse));
                }

                // Subtle Dark Shadow Flare behind Dais
                if (slotAuraFlare != null)
                {
                    Color flareTint = (isTargetedForEmptySlot || isHighlightedForSummon)
                        ? new Color(0.12f, 0.10f, 0.06f, flareAlpha)
                        : new Color(0f, 0f, 0f, flareAlpha);
                    slotAuraFlare.color = flareTint;
                }
            }

            // 3. Graphic 4-Corner Target Lock-On Brackets (works identically on Occupied Cards & Empty Slots, PC & Mobile!)
            if (isTargetBracketsActive && targetBracketsRoot != null && targetBracketsRoot.activeSelf)
            {
                float nowT = Time.unscaledTime;
                float pulse = 0.5f + 0.5f * Mathf.Sin(nowT * 5.2f + slotIndex * 0.45f);
                // On Mobile (no hover): bold breathing 3px..9px outward pulse; On PC hover: tight 0.5px Lock-On snap!
                float padOut = isHovered ? 0.5f : Mathf.Lerp(2.5f, 8.5f, pulse);
                float scaleMul = isHovered ? 1.08f : Mathf.Lerp(0.98f, 1.04f, pulse);
                Color bladeCol = Color.Lerp(targetBracketColor, Color.white, isHovered ? 0.45f : (0.12f + 0.20f * pulse));
                bladeCol.a = isHovered ? 1.0f : Mathf.Lerp(0.86f, 1.0f, pulse);
                Color glowCol = targetBracketColor;
                glowCol.a = isHovered ? 0.92f : Mathf.Lerp(0.48f, 0.80f, pulse);

                Vector2[] dirs = {
                    new Vector2(-1f,  1f), // Top-Left
                    new Vector2( 1f,  1f), // Top-Right
                    new Vector2(-1f, -1f), // Bottom-Left
                    new Vector2( 1f, -1f)  // Bottom-Right
                };
                Vector3[] flips = {
                    new Vector3( 1f,  1f, 1f),
                    new Vector3(-1f,  1f, 1f),
                    new Vector3( 1f, -1f, 1f),
                    new Vector3(-1f, -1f, 1f)
                };

                for (int i = 0; i < 4; i++)
                {
                    if (targetBracketRects[i] != null)
                    {
                        targetBracketRects[i].anchoredPosition = dirs[i] * padOut;
                        targetBracketRects[i].localScale = flips[i] * scaleMul;
                    }
                    if (targetBracketImages[i] != null) targetBracketImages[i].color = bladeCol;
                    if (targetBracketGlows[i] != null) targetBracketGlows[i].color = glowCol;
                }
            }
        }

        public void Setup(int index, bool playerSide, BoardSlot slot)
        {
            slotIndex = index;
            isPlayerSide = playerSide;
            logicSlot = slot;

            if (slotNameText != null)
            {
                slotNameText.text = GetSlotName(index);
            }
        }

        private string GetSlotName(int idx)
        {
            switch (idx)
            {
                case 0: return "Left Flank 1";
                case 1: return "Left Flank 2";
                case 2: return "Vanguard 1";
                case 3: return "Vanguard 2";
                case 4: return "Right Flank 1";
                case 5: return "Right Flank 2";
                default: return $"Slot {idx}";
            }
        }

        // Tracks live ATK/DEF values for automatic floating +ATK/-ATK/+DEF stat delta popups right above ATK/DEF sockets
        [NonSerialized] private MonsterInstance lastTrackedStatsMonster;
        [NonSerialized] private int lastTrackedAtk = 0;
        [NonSerialized] private int lastTrackedDef = 0;

        public Vector3 GetAtkSocketWorldPos()
        {
            return tokenAtkText != null ? tokenAtkText.transform.position : transform.position + new Vector3(-52f, -66f, 0f);
        }

        public Vector3 GetDefSocketWorldPos()
        {
            return tokenDefText != null ? tokenDefText.transform.position : transform.position + new Vector3(52f, -66f, 0f);
        }

        public void DisplayMonster(CardData data, MonsterInstance instance)
        {
            if (data == null || instance == null)
            {
                ClearDisplay();
                return;
            }

            currentCardData = data;
            currentMonsterInstance = instance;

            EnsureFieldTokenCreated();

            Color elemColor = MonsterArtLoader.GetElementColor(data.element);
            Color bgCol = MonsterArtLoader.GetEnvironmentAtmosphereColor(data.element);

            if (slotNameText != null)
            {
                slotNameText.gameObject.SetActive(false);
            }
            if (summoningCircleImage != null)
            {
                summoningCircleImage.gameObject.SetActive(false);
            }
            if (innerRuneRingImage != null)
            {
                innerRuneRingImage.gameObject.SetActive(false);
            }
            if (slotFlareCore != null)
            {
                slotFlareCore.gameObject.SetActive(false);
            }
            if (slotAuraFlare != null)
            {
                slotAuraFlare.color = new Color(0f, 0f, 0f, 0.16f);
            }
            var runeGlyph = transform.Find("RuneGlyph");
            if (runeGlyph != null) runeGlyph.gameObject.SetActive(false);

            fieldCardToken.SetActive(true);

            // 1. Load custom token art if assigned (Spies, Polymorph Goat, Stone Wall, Shadow Decoy, Eden/Rebirth/Ambush Tokens), else monster art by ID
            Sprite customArt = !string.IsNullOrEmpty(instance.spyArtResource)
                ? LoadSpyTokenSprite(instance.spyArtResource)
                : MonsterArtLoader.GetMonsterStageSprite(instance);
            if (customArt == null)
                customArt = MonsterArtLoader.GetMonsterStageSprite(instance);

            if (lastMorphInstance != instance)
            {
                if (evoMorphCoroutine != null)
                {
                    StopCoroutine(evoMorphCoroutine);
                    evoMorphCoroutine = null;
                }
                isMorphAnimating = false;
                morphPendingTargetSprite = null;
                if (evoFlashOverlay != null) evoFlashOverlay.gameObject.SetActive(false);
                lastMorphInstance = instance;
                lastMorphStage = instance.evoStage;
            }
            else if (instance.evoStage > lastMorphStage && lastMorphStage >= 1)
            {
                Sprite prevArt = tokenArtImage != null ? tokenArtImage.sprite : null;
                lastMorphStage = instance.evoStage;
                StartEvolutionMorph(prevArt, customArt, elemColor, instance.evoStage);
            }
            else
            {
                lastMorphStage = instance.evoStage;
            }

            if (tokenArtImage != null)
            {
                if (isMorphAnimating)
                {
                    morphPendingTargetSprite = customArt;
                }
                else if (customArt != null)
                {
                    tokenArtImage.sprite = customArt;
                    tokenArtImage.color = instance.IsSpy ? new Color(0.76f, 0.66f, 0.88f, 1f) : Color.white;
                    tokenArtImage.preserveAspect = false;
                    if (standbyAnimator == null)
                    {
                        standbyAnimator = tokenArtImage.gameObject.GetComponent<MonsterStandbyAnimator>();
                        if (standbyAnimator == null)
                            standbyAnimator = tokenArtImage.gameObject.AddComponent<MonsterStandbyAnimator>();
                    }
                    standbyAnimator.Configure(data, false);
                }
                else
                {
                    tokenArtImage.sprite = null;
                    tokenArtImage.color = bgCol;
                    standbyAnimator?.ClearStandby();
                }
            }

            UpdateSpyCrestBadge(instance);

            // 1.5. Dynamic Elemental Frame Overlay
            if (tokenFrameImage != null && data != null)
            {
                tokenFrameImage.sprite = MonsterArtLoader.GetCardFrameOverlaySprite(data.element);
            }

            // 1.6. Top-Left Clan / Tribe Emblem Badge
            if (tokenClanEmblemImage != null && data != null)
            {
                Sprite clanSprite = MonsterArtLoader.GetClanEmblemSprite(data.tribe);
                tokenClanEmblemImage.sprite = clanSprite;
                tokenClanEmblemImage.gameObject.SetActive(clanSprite != null);
            }

            // 2. Central Monster ID label (only shown when artwork is missing; Evolving units now use painted Stage I/II/III Crest!)
            if (tokenNameText != null)
            {
                tokenNameText.gameObject.SetActive(customArt == null);
                tokenNameText.text = instance.isEvolving && customArt == null
                    ? $"{instance.DisplayName}\n{instance.GetEvoBadgeText()}"
                    : instance.DisplayName;
                tokenNameText.color = elemColor;
            }
            UpdateEvolutionStageCrest(instance, lastStatusVfxUnit == instance);
            UpdateArrivalWardRing(instance, lastStatusVfxUnit == instance);

            // 3. Top-Center Summon Cost Circle
            if (tokenCostText != null)
            {
                CardNumeralStyler.ApplyFormattedNumber(tokenCostText, data.cost.ToString(), CardNumeralStyler.SlotKind.CostMedallion);
            }

            // 4. Bottom-Left ATK & Bottom-Right DEF Badges (Astral Masters Style)
            var gm = GameManager.Instance;
            var activeEnv = gm != null ? gm.activeEnvironment : null;
            var slotOwner = gm != null ? (isPlayerSide ? gm.humanPlayer : gm.aiPlayer) : null;
            int effectiveAtk = instance.GetEffectiveAtk(activeEnv, slotOwner);
            float envMod = instance.GetEnvironmentModifier(activeEnv);

            if (tokenAtkText != null)
            {
                tokenAtkText.enabled = instance.disarmTurns <= 0;
                CardNumeralStyler.ApplyFormattedNumber(tokenAtkText, effectiveAtk.ToString(), CardNumeralStyler.SlotKind.StatSocket);
                int origAtk = instance.OrigBaseAtk;
                if (effectiveAtk < origAtk)
                {
                    // Red: below normal base ATK
                    tokenAtkText.color = new Color(1f, 0.35f, 0.35f);
                }
                else if (instance.IsAtkPermCapped && effectiveAtk > origAtk)
                {
                    // Blue: reached +100% max permanent ATK cap (cannot grow further)
                    tokenAtkText.color = new Color(0.28f, 0.78f, 1f);
                }
                else if (effectiveAtk > origAtk)
                {
                    // Green: buffed above normal, still able to grow
                    tokenAtkText.color = new Color(0.32f, 1f, 0.48f);
                }
                else
                {
                    // White: normal base ATK
                    tokenAtkText.color = Color.white;
                }
            }

            if (tokenDefText != null)
            {
                CardNumeralStyler.ApplyFormattedNumber(tokenDefText, instance.currentDef.ToString(), CardNumeralStyler.SlotKind.StatSocket);
                int origDef = instance.OrigBaseDef;
                if (instance.currentDef < origDef)
                {
                    // Red: below normal base DEF
                    tokenDefText.color = new Color(1f, 0.35f, 0.35f);
                }
                else if (instance.IsDefPermCapped && instance.currentDef >= origDef)
                {
                    // Blue: reached +100% max permanent DEF cap (cannot grow further)
                    tokenDefText.color = new Color(0.28f, 0.78f, 1f);
                }
                else if (instance.currentDef > origDef)
                {
                    // Green: buffed above normal, still able to grow
                    tokenDefText.color = new Color(0.32f, 1f, 0.48f);
                }
                else
                {
                    // White: normal base DEF
                    tokenDefText.color = Color.white;
                }
            }

            // Automatic floating +ATK / -ATK (above ATK circle) & +DEF Heal/Buff (above DEF circle)
            if (lastTrackedStatsMonster == instance && !isFlightHidden && BattleUIManager.Instance != null)
            {
                int atkDiff = effectiveAtk - lastTrackedAtk;
                if (atkDiff != 0)
                {
                    BattleUIManager.Instance.SpawnStatDeltaNumber(
                        GetAtkSocketWorldPos(),
                        atkDiff,
                        atkDiff > 0 ? BattleAnimations.CombatNumKind.AtkBuff : BattleAnimations.CombatNumKind.AtkDebuff);
                }
                int defDiff = instance.currentDef - lastTrackedDef;
                if (defDiff > 0)
                {
                    BattleUIManager.Instance.SpawnStatDeltaNumber(
                        GetDefSocketWorldPos(),
                        defDiff,
                        BattleAnimations.CombatNumKind.Heal);
                }
            }
            lastTrackedStatsMonster = instance;
            lastTrackedAtk = effectiveAtk;
            lastTrackedDef = instance.currentDef;

            // 5. Ready-to-attack breathing pulse disabled (cards remain completely steady)
            if (pulseEffect != null)
            {
                pulseEffect.SetPulsing(false, elemColor);
            }
            if (fieldCardToken != null && !isMorphAnimating)
            {
                fieldCardToken.transform.localScale = Vector3.one;
            }
            RefreshTokenOutline();

            // 6. Living Elemental Aura & Clickable Star-Flash Sigil on Player Board Monsters
            UpdateAbilityAuraAndSigil(instance, elemColor);

            // 7. Floating Numbered Glowing Status Orbs above Top Border of Monster Card
            UpdateStatusOrbs(instance);

            // 8. Animated Marching Footsteps & English Trait Keywords below Card
            UpdateTraitBadges(instance);

            // 9. V4.2 Hidden Dual-Stance Armed Crest (Owner sees STANCE A / B; Enemy sees SECRET only!)
            UpdateHiddenStanceCrest(instance);

            if (isFlightHidden)
            {
                SetFlightHidden(true);
            }
        }

        private static Sprite GetOrCreateCleanSigilRingSprite()
        {
            if (s_cleanSigilRingSprite != null) return s_cleanSigilRingSprite;
            const int size = 128;
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, true);
            tex.filterMode = FilterMode.Trilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.48f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    if (r > 1.05f) { tex.SetPixel(x, y, Color.clear); continue; }

                    float ang = Mathf.Atan2(ny, nx);
                    float outerRing = Mathf.Exp(-Mathf.Pow((r - 0.86f) / 0.055f, 2f));
                    float innerRing = Mathf.Exp(-Mathf.Pow((r - 0.68f) / 0.032f, 2f)) * 0.65f;
                    float tickWave = Mathf.Pow(Mathf.Abs(Mathf.Cos(ang * 4f)), 14f);
                    float ticks = (r > 0.68f && r < 0.94f) ? tickWave * 0.85f : 0f;
                    float softHalo = Mathf.Exp(-Mathf.Pow((r - 0.80f) / 0.16f, 2f)) * 0.28f;

                    float a = Mathf.Clamp01(outerRing + innerRing + ticks + softHalo);
                    tex.SetPixel(x, y, new Color(1f, 1f, 1f, a));
                }
            }
            tex.Apply(true, false);
            s_cleanSigilRingSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f);
            return s_cleanSigilRingSprite;
        }

        private static Sprite GetOrCreateOrbHaloSprite()
        {
            if (s_orbHaloSprite != null) return s_orbHaloSprite;
            const int size = 32;
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            float half = (size - 1) * 0.5f;
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dx = (x - half) / half;
                    float dy = (y - half) / half;
                    float dist = Mathf.Sqrt(dx * dx + dy * dy);
                    float a = Mathf.Clamp01(1f - dist);
                    a = a * a * a;
                    tex.SetPixel(x, y, new Color(1f, 1f, 1f, a));
                }
            }
            tex.Apply();
            s_orbHaloSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return s_orbHaloSprite;
        }

        private static Sprite GetOrCreateOrbCoreSprite()
        {
            if (s_orbCoreSprite != null) return s_orbCoreSprite;
            const int size = 32;
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            float half = (size - 1) * 0.5f;
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dx = (x - half) / half;
                    float dy = (y - half) / half;
                    float dist = Mathf.Sqrt(dx * dx + dy * dy);
                    if (dist > 1.0f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                    }
                    else if (dist > 0.84f)
                    {
                        float edgeA = Mathf.Clamp01((1.0f - dist) / 0.16f);
                        tex.SetPixel(x, y, new Color(1f, 1f, 1f, edgeA * 0.92f));
                    }
                    else
                    {
                        // Bright inner white-rim glow fading slightly toward bottom-right
                        float spec = Mathf.Clamp01(1f - Mathf.Sqrt((dx + 0.25f) * (dx + 0.25f) + (dy - 0.25f) * (dy - 0.25f)) * 1.15f);
                        float shade = Mathf.Lerp(0.86f, 1.0f, spec);
                        tex.SetPixel(x, y, new Color(shade, shade, shade, 0.98f));
                    }
                }
            }
            tex.Apply();
            s_orbCoreSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return s_orbCoreSprite;
        }

        private void EnsureStatusOrbsCreated()
        {
            if (statusOrbsRoot != null) return;

            statusOrbsRoot = new GameObject("StatusOrbsTopRow");
            statusOrbsRoot.transform.SetParent(transform, false);
            var rootRt = statusOrbsRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = new Vector2(0f, 105f); // Floats cleanly 13px above top card border (y=+92)
            rootRt.sizeDelta = new Vector2(148f, 32f);

            Sprite haloSp = GetOrCreateOrbHaloSprite();
            Sprite coreSp = GetOrCreateOrbCoreSprite();

            for (int i = 0; i < statusOrbPool.Length; i++)
            {
                var orbObj = new GameObject($"StatusOrb_{i}");
                orbObj.transform.SetParent(statusOrbsRoot.transform, false);
                var orbRt = orbObj.AddComponent<RectTransform>();
                orbRt.anchorMin = new Vector2(0.5f, 0.5f);
                orbRt.anchorMax = new Vector2(0.5f, 0.5f);
                orbRt.sizeDelta = new Vector2(20f, 20f);

                var haloObj = new GameObject("Halo");
                haloObj.transform.SetParent(orbObj.transform, false);
                var haloRt = haloObj.AddComponent<RectTransform>();
                haloRt.anchorMin = new Vector2(0.5f, 0.5f);
                haloRt.anchorMax = new Vector2(0.5f, 0.5f);
                haloRt.sizeDelta = new Vector2(30f, 30f);
                var haloImg = haloObj.AddComponent<Image>();
                haloImg.sprite = haloSp;
                haloImg.raycastTarget = false;

                var coreObj = new GameObject("Core");
                coreObj.transform.SetParent(orbObj.transform, false);
                var coreRt = coreObj.AddComponent<RectTransform>();
                coreRt.anchorMin = new Vector2(0.5f, 0.5f);
                coreRt.anchorMax = new Vector2(0.5f, 0.5f);
                coreRt.sizeDelta = new Vector2(19f, 19f);
                var coreImg = coreObj.AddComponent<Image>();
                coreImg.sprite = coreSp;
                coreImg.raycastTarget = false;

                var valText = GameBootstrapper.CreateText(orbObj.transform, "Value", "", 9,
                    Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(24f, 18f));
                valText.fontStyle = FontStyle.Bold;
                valText.resizeTextForBestFit = true;
                valText.resizeTextMinSize = 6;
                valText.resizeTextMaxSize = 10;
                valText.raycastTarget = false;
                GameBootstrapper.AddTextShadow(valText);

                orbObj.SetActive(false);
                statusOrbPool[i] = new StatusOrbSlot
                {
                    root = orbObj,
                    rect = orbRt,
                    haloImg = haloImg,
                    coreImg = coreImg,
                    valueText = valText,
                    basePos = Vector2.zero,
                    phaseOffset = i * 1.15f,
                    haloColor = Color.white
                };
            }
            statusOrbsRoot.SetActive(false);
        }

        private void PulseParticleSlotGlow(ref ParticleStatusVfxSlot slot, float freq, float phase)
        {
            if (slot.root == null || !slot.root.activeSelf || slot.rimGlowImage == null) return;
            float glowA = Mathf.Lerp(0.22f, 0.50f, 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * freq + slotIndex * 1.7f + phase));
            Color c = slot.rimGlowBaseColor;
            c.a = glowA;
            slot.rimGlowImage.color = c;
        }

        private void StopSlotTransition(ref ParticleStatusVfxSlot slot)
        {
            if (slot.transitionCo != null)
            {
                StopCoroutine(slot.transitionCo);
                slot.transitionCo = null;
            }
            slot.logicalActive = false;
            if (slot.root != null) slot.root.SetActive(false);
        }

        private void StopPaintedTopTransition(ref PaintedTopEmblemSlot slot)
        {
            if (slot.transitionCo != null)
            {
                StopCoroutine(slot.transitionCo);
                slot.transitionCo = null;
            }
            slot.logicalActive = false;
            if (slot.root != null) slot.root.SetActive(false);
        }

        private void HideAllGraphicStatusVfx()
        {
            StopSlotTransition(ref burnParticleSlot);
            StopSlotTransition(ref poisonParticleSlot);
            StopSlotTransition(ref bleedParticleSlot);
            StopSlotTransition(ref contagionParticleSlot);
            StopPaintedTopTransition(ref curseTopSlot);
            StopPaintedTopTransition(ref silenceTopSlot);

            if (freezeTransitionCo != null) { StopCoroutine(freezeTransitionCo); freezeTransitionCo = null; }
            isFreezeVisualActive = false;
            isFreezeTransitioning = false;
            if (freezeOverlayRoot != null) freezeOverlayRoot.SetActive(false);

            if (stealthTransitionCo != null) { StopCoroutine(stealthTransitionCo); stealthTransitionCo = null; }
            isStealthVisualActive = false;
            isStealthTransitioning = false;
            if (stealthOverlayRoot != null) stealthOverlayRoot.SetActive(false);

            if (disarmTransitionCo != null) { StopCoroutine(disarmTransitionCo); disarmTransitionCo = null; }
            isDisarmVisualActive = false;
            if (disarmSwordRoot != null) disarmSwordRoot.SetActive(false);
            if (tokenAtkText != null) tokenAtkText.enabled = true;

            if (sigil1LockCo != null) { StopCoroutine(sigil1LockCo); sigil1LockCo = null; }
            if (sigil2LockCo != null) { StopCoroutine(sigil2LockCo); sigil2LockCo = null; }
            if (hiddenEyeLockCo != null) { StopCoroutine(hiddenEyeLockCo); hiddenEyeLockCo = null; }
            isSkillLockVisualActive = false;
            if (sigil1LockObj != null) sigil1LockObj.SetActive(false);
            if (sigil2LockObj != null) sigil2LockObj.SetActive(false);
            if (hiddenEyeLockObj != null) hiddenEyeLockObj.SetActive(false);

            if (tauntBarrierCo != null) { StopCoroutine(tauntBarrierCo); tauntBarrierCo = null; }
            isTauntBarrierActive = false;
            if (tauntBarrierRoot != null) tauntBarrierRoot.SetActive(false);

            if (arrivalWardBreakCo != null) { StopCoroutine(arrivalWardBreakCo); arrivalWardBreakCo = null; }
            isArrivalWardVisualActive = false;
            if (arrivalWardBackRoot != null) arrivalWardBackRoot.SetActive(false);
            if (arrivalWardFrontRoot != null) arrivalWardFrontRoot.SetActive(false);
            if (cardGroundShadowObj != null) cardGroundShadowObj.SetActive(false);
            hoverFloatCurrentY = 0f;

            if (tauntMonsterCo != null) { StopCoroutine(tauntMonsterCo); tauntMonsterCo = null; }
            isTauntMonsterActive = false;
            if (tauntMonsterRoot != null) tauntMonsterRoot.SetActive(false);

            if (doubleStrikeCo != null) { StopCoroutine(doubleStrikeCo); doubleStrikeCo = null; }
            isDoubleStrikeActive = false;
            if (doubleStrikeRoot != null) doubleStrikeRoot.SetActive(false);

            if (doubleSkillCo != null) { StopCoroutine(doubleSkillCo); doubleSkillCo = null; }
            isDoubleSkillActive = false;
            if (doubleSkillRoot != null) doubleSkillRoot.SetActive(false);

            if (reflectTransitionCo != null) { StopCoroutine(reflectTransitionCo); reflectTransitionCo = null; }
            isReflectVisualActive = false;
            if (reflectThornsRoot != null) reflectThornsRoot.SetActive(false);

            if (rootTransitionCo != null) { StopCoroutine(rootTransitionCo); rootTransitionCo = null; }
            isRootVisualActive = false;
            if (rootVinesRoot != null) rootVinesRoot.SetActive(false);

            if (leechTransitionCo != null) { StopCoroutine(leechTransitionCo); leechTransitionCo = null; }
            isLeechVisualActive = false;
            if (leechRingRoot != null) leechRingRoot.SetActive(false);

            if (weakenTransitionCo != null) { StopCoroutine(weakenTransitionCo); weakenTransitionCo = null; }
            isWeakenVisualActive = false;
            if (weakenArrowRoot != null) weakenArrowRoot.SetActive(false);

            if (vulnerableTransitionCo != null) { StopCoroutine(vulnerableTransitionCo); vulnerableTransitionCo = null; }
            isVulnerableVisualActive = false;
            if (vulnerableShieldRoot != null) vulnerableShieldRoot.SetActive(false);

            if (evasionTransitionCo != null) { StopCoroutine(evasionTransitionCo); evasionTransitionCo = null; }
            isEvasionVisualActive = false;
            if (evasionWindRoot != null) evasionWindRoot.SetActive(false);

            if (marchingTransitionCo != null) { StopCoroutine(marchingTransitionCo); marchingTransitionCo = null; }
            isMarchingActive = false;
            if (marchingStepsObj != null) marchingStepsObj.SetActive(false);

            if (evoCrestTransitionCo != null) { StopCoroutine(evoCrestTransitionCo); evoCrestTransitionCo = null; }
            displayedEvoStage = 0;
            if (evoCrestRoot != null) evoCrestRoot.SetActive(false);
            if (evoEdgeWrapImage != null) evoEdgeWrapImage.gameObject.SetActive(false);

            if (allAttackTransitionCo != null) { StopCoroutine(allAttackTransitionCo); allAttackTransitionCo = null; }
            isAllAttackVisualActive = false;
            multiAttackDangerTier = 0;
            if (allAttackArcsRoot != null) allAttackArcsRoot.SetActive(false);

            lastStatusVfxUnit = null;
            lastTraitVfxUnit = null;
            if (tokenCanvasGroup != null && !isFlightHidden) tokenCanvasGroup.alpha = 1f;
        }

        private System.Collections.IEnumerator AnimateParticleSlotTransition(
            GameObject rootObj, RectTransform pRt, CanvasGroup cg, bool entering)
        {
            float dur = 0.22f;
            float t = 0f;
            float startA = entering ? 0f : (cg != null ? cg.alpha : 1f);
            float endA = entering ? 1f : 0f;
            float startS = entering ? 0.30f : 0.84f;
            float endS = entering ? 0.84f : 0.42f;

            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                float ease = 1f - (1f - u) * (1f - u);
                if (cg != null) cg.alpha = Mathf.Lerp(startA, endA, ease);
                if (pRt != null)
                {
                    float s = Mathf.Lerp(startS, endS, ease);
                    pRt.localScale = new Vector3(s, s, 1f);
                }
                yield return null;
            }

            if (cg != null) cg.alpha = endA;
            if (pRt != null) pRt.localScale = new Vector3(entering ? 0.84f : 0.84f, entering ? 0.84f : 0.84f, 1f);
            if (!entering && rootObj != null) rootObj.SetActive(false);
        }

        private System.Collections.IEnumerator AnimateFreezeTransition(bool entering, bool isSpy)
        {
            isFreezeTransitioning = true;
            float dur = entering ? 0.34f : 0.24f;
            float t = 0f;
            Color frozenTint = new Color(0.58f, 0.84f, 1.0f, 1f);
            Color startArt = tokenArtImage != null ? tokenArtImage.color : Color.white;
            Color endArt = entering ? frozenTint : Color.white;
            float startA = entering ? 0f : (freezeIceFrameImage != null ? freezeIceFrameImage.color.a : 0.92f);
            float endA = entering ? 0.94f : 0f;

            if (entering && freezeOverlayRoot != null)
            {
                freezeOverlayRoot.SetActive(true);
                freezeOverlayRoot.transform.SetAsLastSibling();
            }

            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                float ease = 1f - (1f - u) * (1f - u);

                if (freezeIceFrameImage != null)
                {
                    // Brief frosty crystalline brightness flash on application
                    float flash = entering ? Mathf.Sin(u * Mathf.PI) * 0.14f : 0f;
                    freezeIceFrameImage.color = new Color(
                        Mathf.Clamp01(0.88f + flash),
                        Mathf.Clamp01(0.96f + flash),
                        1.0f,
                        Mathf.Lerp(startA, endA, ease));
                }
                if (freezeOverlayRect != null)
                {
                    float sc = entering ? Mathf.Lerp(1.045f, 1.0f, ease) : Mathf.Lerp(1.0f, 1.02f, ease);
                    freezeOverlayRect.localScale = new Vector3(sc, sc, 1f);
                }
                if (tokenArtImage != null && !isSpy)
                {
                    tokenArtImage.color = Color.Lerp(startArt, endArt, ease);
                }
                yield return null;
            }

            if (freezeOverlayRect != null) freezeOverlayRect.localScale = Vector3.one;
            if (tokenArtImage != null && !isSpy) tokenArtImage.color = endArt;
            if (!entering && freezeOverlayRoot != null) freezeOverlayRoot.SetActive(false);

            isFreezeTransitioning = false;
            freezeTransitionCo = null;
        }

        private System.Collections.IEnumerator AnimateStealthTransition(bool entering)
        {
            isStealthTransitioning = true;
            if (fieldCardToken != null && tokenCanvasGroup == null)
            {
                tokenCanvasGroup = fieldCardToken.GetComponent<CanvasGroup>();
                if (tokenCanvasGroup == null) tokenCanvasGroup = fieldCardToken.AddComponent<CanvasGroup>();
            }

            float dur = entering ? 0.38f : 0.25f;
            float t = 0f;
            float startCardA = tokenCanvasGroup != null ? tokenCanvasGroup.alpha : 1f;
            float endCardA = entering ? 0.59f : 1.0f;
            float startFogA = entering ? 0f : (stealthOverlayCanvasGroup != null ? stealthOverlayCanvasGroup.alpha : 1f);
            float endFogA = entering ? 1f : 0f;

            if (entering && stealthOverlayRoot != null)
            {
                stealthOverlayRoot.SetActive(true);
                stealthOverlayRoot.transform.SetAsLastSibling();
            }

            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                float ease = u * u * (3f - 2f * u);
                if (tokenCanvasGroup != null && !isFlightHidden)
                    tokenCanvasGroup.alpha = Mathf.Lerp(startCardA, endCardA, ease);
                if (stealthOverlayCanvasGroup != null)
                    stealthOverlayCanvasGroup.alpha = Mathf.Lerp(startFogA, endFogA, ease);
                yield return null;
            }

            if (tokenCanvasGroup != null && !isFlightHidden) tokenCanvasGroup.alpha = endCardA;
            if (stealthOverlayCanvasGroup != null) stealthOverlayCanvasGroup.alpha = endFogA;
            if (!entering && stealthOverlayRoot != null) stealthOverlayRoot.SetActive(false);

            isStealthTransitioning = false;
            stealthTransitionCo = null;
        }

        private System.Collections.IEnumerator AnimateReflectTransition(bool entering)
        {
            float dur = entering ? 0.30f : 0.22f;
            float t = 0f;
            float startS = entering ? 1.15f : 1.00f;
            float endS = entering ? 1.00f : 1.07f;
            float startA = entering ? 0f : (reflectThornsImage != null ? reflectThornsImage.color.a : 1f);
            float endA = entering ? 1f : 0f;

            if (entering && reflectThornsRoot != null)
            {
                reflectThornsRoot.SetActive(true);
                reflectThornsRoot.transform.SetAsLastSibling();
            }

            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                // Snappy metallic clamp-lock ease-out
                float ease = 1f - Mathf.Pow(1f - u, 3f);

                if (reflectThornsRect != null)
                {
                    float sc = Mathf.Lerp(startS, endS, ease);
                    reflectThornsRect.localScale = new Vector3(sc, sc, 1f);
                }
                if (reflectThornsImage != null)
                {
                    // Quick warm bronze-ember gleam when thorns clamp onto the card
                    float gleam = entering ? Mathf.Sin(u * Mathf.PI) * 0.28f : 0f;
                    reflectThornsImage.color = new Color(
                        Mathf.Clamp01(1.0f + gleam * 0.5f),
                        Mathf.Clamp01(1.0f - gleam * 0.12f),
                        Mathf.Clamp01(1.0f - gleam * 0.35f),
                        Mathf.Lerp(startA, endA, ease));
                }
                yield return null;
            }

            if (reflectThornsRect != null) reflectThornsRect.localScale = Vector3.one;
            if (reflectThornsImage != null) reflectThornsImage.color = new Color(1f, 1f, 1f, endA);
            if (!entering && reflectThornsRoot != null) reflectThornsRoot.SetActive(false);
            reflectTransitionCo = null;
        }

        private System.Collections.IEnumerator AnimateRootTransition(bool entering)
        {
            float dur = entering ? 0.34f : 0.24f;
            float t = 0f;
            float startY = entering ? -10f : 3f;
            float endY = entering ? 3f : -10f;
            float startSY = entering ? 0.45f : 1.0f;
            float endSY = entering ? 1.0f : 0.55f;
            float startA = entering ? 0f : (rootVinesImage != null ? rootVinesImage.color.a : 1f);
            float endA = entering ? 1f : 0f;

            if (entering && rootVinesRoot != null)
            {
                rootVinesRoot.SetActive(true);
                rootVinesRoot.transform.SetAsLastSibling();
            }

            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                float ease = 1f - Mathf.Pow(1f - u, 3f);

                if (rootVinesRect != null)
                {
                    var pos = rootVinesRect.anchoredPosition;
                    pos.y = Mathf.Lerp(startY, endY, ease);
                    rootVinesRect.anchoredPosition = pos;
                    rootVinesRect.localScale = new Vector3(1f, Mathf.Lerp(startSY, endSY, ease), 1f);
                }
                if (rootVinesImage != null)
                {
                    float mossGleam = entering ? Mathf.Sin(u * Mathf.PI) * 0.22f : 0f;
                    rootVinesImage.color = new Color(
                        Mathf.Clamp01(1f - mossGleam * 0.15f),
                        Mathf.Clamp01(1f + mossGleam * 0.4f),
                        Mathf.Clamp01(1f - mossGleam * 0.2f),
                        Mathf.Lerp(startA, endA, ease));
                }
                yield return null;
            }

            if (rootVinesRect != null)
            {
                var pos = rootVinesRect.anchoredPosition;
                pos.y = endY;
                rootVinesRect.anchoredPosition = pos;
                rootVinesRect.localScale = Vector3.one;
            }
            if (rootVinesImage != null) rootVinesImage.color = new Color(1f, 1f, 1f, endA);
            if (!entering && rootVinesRoot != null) rootVinesRoot.SetActive(false);
            rootTransitionCo = null;
        }

        private System.Collections.IEnumerator AnimateSimpleCanvasGroupFade(
            GameObject rootObj, CanvasGroup cg, RectTransform scaleRt, bool entering, float enterDur, float exitDur, System.Action onDone)
        {
            float dur = entering ? enterDur : exitDur;
            float t = 0f;
            float startA = entering ? 0f : (cg != null ? cg.alpha : 1f);
            float endA = entering ? 1f : 0f;
            float startS = entering ? 0.55f : 1.0f;
            float endS = entering ? 1.0f : 0.72f;

            if (entering && rootObj != null)
            {
                rootObj.SetActive(true);
                rootObj.transform.SetAsLastSibling();
            }

            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                float ease = 1f - (1f - u) * (1f - u);
                if (cg != null) cg.alpha = Mathf.Lerp(startA, endA, ease);
                if (scaleRt != null)
                {
                    float sc = Mathf.Lerp(startS, endS, ease);
                    scaleRt.localScale = new Vector3(sc, sc, 1f);
                }
                yield return null;
            }

            if (cg != null) cg.alpha = endA;
            if (scaleRt != null) scaleRt.localScale = Vector3.one;
            if (!entering && rootObj != null) rootObj.SetActive(false);
            onDone?.Invoke();
        }

        private void EnsureLeechRingCreated()
        {
            if (leechRingRoot != null) return;

            if (s_leechCrimsonRingTex == null)
                s_leechCrimsonRingTex = Resources.Load<Texture2D>("StatusVFX/vfx_leech_crimson_ring");
            if (s_bloodSiphonRingTex == null)
                s_bloodSiphonRingTex = Resources.Load<Texture2D>("StatusVFX/vfx_blood_siphon_ring");

            // Lock dead-center onto the new elemental frame ATK socket (exact match to tokenAtkText anchor 0.089, 0.072!)
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            Vector2 atkAnchor = (tokenAtkText != null) ? tokenAtkText.rectTransform.anchorMin : new Vector2(0.089f, 0.072f);
            leechRingRoot = new GameObject("LeechAtkRingVFX");
            leechRingRoot.transform.SetParent(parentTf, false);
            leechRingRect = leechRingRoot.AddComponent<RectTransform>();
            leechRingRect.anchorMin = atkAnchor;
            leechRingRect.anchorMax = atkAnchor;
            leechRingRect.anchoredPosition = Vector2.zero;
            leechRingRect.sizeDelta = new Vector2(44f, 44f);
            leechCanvasGroup = leechRingRoot.AddComponent<CanvasGroup>();
            leechCanvasGroup.blocksRaycasts = false;
            leechCanvasGroup.interactable = false;

            // Real painted fanged crimson blood-siphon ring rotating around ATK
            var ringObj = new GameObject("CrimsonBloodRing");
            ringObj.transform.SetParent(leechRingRoot.transform, false);
            var rRt = ringObj.AddComponent<RectTransform>();
            rRt.anchorMin = new Vector2(0.5f, 0.5f);
            rRt.anchorMax = new Vector2(0.5f, 0.5f);
            rRt.anchoredPosition = Vector2.zero;
            rRt.sizeDelta = new Vector2(44f, 44f);
            leechRingImage = ringObj.AddComponent<RawImage>();
            leechRingImage.texture = s_leechCrimsonRingTex;
            leechRingImage.color = Color.white;
            leechRingImage.raycastTarget = false;

            // Living crimson-ruby siphon sparks orbiting & rising around ATK
            var pObj = new GameObject("LeechParticles");
            pObj.transform.SetParent(leechRingRoot.transform, false);
            var pRt = pObj.AddComponent<RectTransform>();
            pRt.anchorMin = new Vector2(0.5f, 0.5f);
            pRt.anchorMax = new Vector2(0.5f, 0.5f);
            pRt.anchoredPosition = Vector2.zero;
            pRt.sizeDelta = new Vector2(54f, 64f);
            leechParticleVfx = pObj.AddComponent<CardStatusParticleVFX>();
            leechParticleVfx.Configure(CardStatusParticleVFX.EffectKind.Leech);

            leechRingRoot.SetActive(false);
        }

        private void EnsureDisarmSwordCreated()
        {
            if (disarmSwordRoot != null) return;

            if (s_disarmBrokenSwordTex == null)
                s_disarmBrokenSwordTex = Resources.Load<Texture2D>("StatusVFX/vfx_disarm_broken_sword");

            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            disarmSwordRoot = new GameObject("DisarmBrokenSwordVFX");
            disarmSwordRoot.transform.SetParent(parentTf, false);
            disarmSwordRect = disarmSwordRoot.AddComponent<RectTransform>();
            disarmSwordRect.anchorMin = new Vector2(0f, 0f);
            disarmSwordRect.anchorMax = new Vector2(0f, 0f);
            disarmSwordRect.anchoredPosition = new Vector2(17.5f, 20.5f);
            disarmSwordRect.sizeDelta = new Vector2(42f, 42f);
            disarmCanvasGroup = disarmSwordRoot.AddComponent<CanvasGroup>();
            disarmCanvasGroup.blocksRaycasts = false;
            disarmCanvasGroup.interactable = false;

            var imgObj = new GameObject("BrokenSwordIcon");
            imgObj.transform.SetParent(disarmSwordRoot.transform, false);
            var iRt = imgObj.AddComponent<RectTransform>();
            iRt.anchorMin = new Vector2(0.5f, 0.5f);
            iRt.anchorMax = new Vector2(0.5f, 0.5f);
            iRt.anchoredPosition = Vector2.zero;
            iRt.sizeDelta = new Vector2(42f, 42f);
            disarmSwordImage = imgObj.AddComponent<RawImage>();
            disarmSwordImage.texture = s_disarmBrokenSwordTex;
            disarmSwordImage.color = Color.white;
            disarmSwordImage.raycastTarget = false;

            disarmSwordRoot.SetActive(false);
        }

        private GameObject EnsureMiniSkillLockOverlay(Transform parentGem, ref GameObject lockObj, ref CanvasGroup lockCg, string name, float size)
        {
            if (parentGem == null) return null;
            if (lockObj == null)
            {
                lockObj = new GameObject(name);
                lockObj.transform.SetParent(parentGem, false);
                var rt = lockObj.AddComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                rt.anchoredPosition = Vector2.zero;
                rt.sizeDelta = new Vector2(size, size);

                lockCg = lockObj.AddComponent<CanvasGroup>();
                lockCg.blocksRaycasts = false;
                lockCg.interactable = false;

                var img = lockObj.AddComponent<Image>();
                img.sprite = LoadStatusVfxSpriteCached(ref s_skillLockPadlockSprite, "StatusVFX/vfx_skill_lock_seal");
                img.preserveAspect = true;
                img.color = Color.white;
                img.raycastTarget = false;

                lockObj.SetActive(false);
            }
            else if (lockObj.transform.parent != parentGem)
            {
                lockObj.transform.SetParent(parentGem, false);
            }
            lockObj.transform.SetAsLastSibling();
            return lockObj;
        }

        private void EnsureWeakenArrowCreated()
        {
            if (weakenArrowRoot != null) return;

            if (s_weakenDownArrowTex == null)
                s_weakenDownArrowTex = Resources.Load<Texture2D>("StatusVFX/vfx_weaken_down_arrow");

            // Positioned directly above the Bottom-Left ATK socket (17.5, 20.5)
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            weakenArrowRoot = new GameObject("WeakenAtkArrowVFX");
            weakenArrowRoot.transform.SetParent(parentTf, false);
            weakenArrowRect = weakenArrowRoot.AddComponent<RectTransform>();
            weakenArrowRect.anchorMin = new Vector2(0f, 0f);
            weakenArrowRect.anchorMax = new Vector2(0f, 0f);
            weakenArrowRect.anchoredPosition = new Vector2(17.5f, 48f);
            weakenArrowRect.sizeDelta = new Vector2(32f, 34f);
            weakenCanvasGroup = weakenArrowRoot.AddComponent<CanvasGroup>();
            weakenCanvasGroup.blocksRaycasts = false;
            weakenCanvasGroup.interactable = false;

            var imgObj = new GameObject("ArrowGraphic");
            imgObj.transform.SetParent(weakenArrowRoot.transform, false);
            var imgRt = imgObj.AddComponent<RectTransform>();
            imgRt.anchorMin = new Vector2(0.5f, 0.5f);
            imgRt.anchorMax = new Vector2(0.5f, 0.5f);
            imgRt.anchoredPosition = Vector2.zero;
            imgRt.sizeDelta = new Vector2(30f, 32f);
            weakenArrowImage = imgObj.AddComponent<RawImage>();
            weakenArrowImage.texture = s_weakenDownArrowTex;
            weakenArrowImage.color = Color.white;
            weakenArrowImage.raycastTarget = false;
            var sh = imgObj.AddComponent<Shadow>();
            sh.effectColor = new Color(0f, 0f, 0f, 0.72f);
            sh.effectDistance = new Vector2(1.2f, -1.5f);

            weakenArrowRoot.SetActive(false);
        }

        private void EnsureVulnerableShieldCreated()
        {
            if (vulnerableShieldRoot != null) return;

            if (s_vulnerableBrokenShieldTex == null)
                s_vulnerableBrokenShieldTex = Resources.Load<Texture2D>("StatusVFX/vfx_vulnerable_broken_shield");

            // Positioned directly above the Bottom-Right DEF socket (-17.5, 20.5)
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            vulnerableShieldRoot = new GameObject("VulnerableDefShieldVFX");
            vulnerableShieldRoot.transform.SetParent(parentTf, false);
            vulnerableShieldRect = vulnerableShieldRoot.AddComponent<RectTransform>();
            vulnerableShieldRect.anchorMin = new Vector2(1f, 0f);
            vulnerableShieldRect.anchorMax = new Vector2(1f, 0f);
            vulnerableShieldRect.anchoredPosition = new Vector2(-17.5f, 48f);
            vulnerableShieldRect.sizeDelta = new Vector2(32f, 34f);
            vulnerableCanvasGroup = vulnerableShieldRoot.AddComponent<CanvasGroup>();
            vulnerableCanvasGroup.blocksRaycasts = false;
            vulnerableCanvasGroup.interactable = false;

            var imgObj = new GameObject("BrokenShieldGraphic");
            imgObj.transform.SetParent(vulnerableShieldRoot.transform, false);
            var imgRt = imgObj.AddComponent<RectTransform>();
            imgRt.anchorMin = new Vector2(0.5f, 0.5f);
            imgRt.anchorMax = new Vector2(0.5f, 0.5f);
            imgRt.anchoredPosition = Vector2.zero;
            imgRt.sizeDelta = new Vector2(30f, 32f);
            vulnerableShieldImage = imgObj.AddComponent<RawImage>();
            vulnerableShieldImage.texture = s_vulnerableBrokenShieldTex;
            vulnerableShieldImage.color = Color.white;
            vulnerableShieldImage.raycastTarget = false;
            var sh = imgObj.AddComponent<Shadow>();
            sh.effectColor = new Color(0f, 0f, 0f, 0.72f);
            sh.effectDistance = new Vector2(1.2f, -1.5f);

            vulnerableShieldRoot.SetActive(false);
        }

        private static Material GetOrCreateSlotAdditiveMat()
        {
            if (s_slotAdditiveMat == null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/SpellAdditiveUI") ?? Shader.Find("UI/SpellAdditive");
                if (sh != null)
                {
                    s_slotAdditiveMat = new Material(sh);
                    s_slotAdditiveMat.hideFlags = HideFlags.HideAndDontSave;
                }
            }
            return s_slotAdditiveMat;
        }

        private void EnsureEvoCrestCreated()
        {
            if (evoCrestRoot != null) return;

            // Real-time rising Ki-Energy & Apex Lightning Aura placed STRICTLY BEHIND fieldCardToken (SetAsFirstSibling)
            // Exact 148x184 frame alignment — zero misalignment, zero fire look, all card art & VFX render cleanly on top!
            evoCrestRoot = new GameObject("EvolutionPowerAuraBehindVFX");
            evoCrestRoot.transform.SetParent(transform, false);
            evoCrestRoot.transform.SetAsFirstSibling();
            evoCrestRect = evoCrestRoot.AddComponent<RectTransform>();
            evoCrestRect.anchorMin = new Vector2(0.5f, 0.5f);
            evoCrestRect.anchorMax = new Vector2(0.5f, 0.5f);
            evoCrestRect.pivot = new Vector2(0.5f, 0.5f);
            evoCrestRect.anchoredPosition = Vector2.zero;
            evoCrestRect.sizeDelta = new Vector2(148f, 184f);
            evoCrestCanvasGroup = evoCrestRoot.AddComponent<CanvasGroup>();
            evoCrestCanvasGroup.blocksRaycasts = false;
            evoCrestCanvasGroup.interactable = false;

            if (s_evoUnderglowTex == null) s_evoUnderglowTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_underglow");
            if (s_evoPaintedRimTex == null) s_evoPaintedRimTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_rim_glow");
            if (s_evoEdgeWrapTex == null) s_evoEdgeWrapTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_edge_wrap");

            // Layer 1: Sleek thin feathered rectangular underglow (DeckVault ReadyAura style) hugging 148x184 card border!
            var rimObj = new GameObject("EvoFeatheredUnderglow");
            rimObj.transform.SetParent(evoCrestRoot.transform, false);
            var rimRt = rimObj.AddComponent<RectTransform>();
            rimRt.anchorMin = new Vector2(0.5f, 0.5f);
            rimRt.anchorMax = new Vector2(0.5f, 0.5f);
            rimRt.pivot = new Vector2(0.5f, 0.5f);
            rimRt.anchoredPosition = Vector2.zero;
            rimRt.sizeDelta = new Vector2(186f, 222f); // Thin sleek ~19px feathered bloom around 148x184 card!
            evoRimImage = rimObj.AddComponent<RawImage>();
            evoRimImage.texture = s_evoUnderglowTex;
            evoRimImage.color = displayedEvoColor;
            evoRimImage.raycastTarget = false;
            var addMat = GetOrCreateSlotAdditiveMat();
            if (addMat != null) evoRimImage.material = addMat;

            // Layer 2: Painted 02.jpeg wispy energy aura frame tinted per Element x Stage (strictly behind card!)
            var frameObj = new GameObject("EvoPaintedRimFrame");
            frameObj.transform.SetParent(evoCrestRoot.transform, false);
            var frameRt = frameObj.AddComponent<RectTransform>();
            frameRt.anchorMin = new Vector2(0.5f, 0.5f);
            frameRt.anchorMax = new Vector2(0.5f, 0.5f);
            frameRt.pivot = new Vector2(0.5f, 0.5f);
            frameRt.anchoredPosition = new Vector2(2.8f, -2.5f); // Exact inner-rect alignment of 02.jpeg to 148x184 card!
            frameRt.sizeDelta = new Vector2(204f, 246f);
            evoPaintedFrameImage = frameObj.AddComponent<RawImage>();
            evoPaintedFrameImage.texture = s_evoPaintedRimTex;
            evoPaintedFrameImage.color = displayedEvoColor;
            evoPaintedFrameImage.raycastTarget = false;
            if (addMat != null) evoPaintedFrameImage.material = addMat;

            // Layer 3: Compact rising glowing energy motes & fine sparks matching Element x Stage color
            var vfxObj = new GameObject("EvoEnergyParticleStream");
            vfxObj.transform.SetParent(evoCrestRoot.transform, false);
            var vfxRt = vfxObj.AddComponent<RectTransform>();
            vfxRt.anchorMin = Vector2.zero;
            vfxRt.anchorMax = Vector2.one;
            vfxRt.offsetMin = Vector2.zero;
            vfxRt.offsetMax = Vector2.zero;
            evoAuraParticles = vfxObj.AddComponent<CardStatusParticleVFX>();
            evoAuraParticles.Configure(CardStatusParticleVFX.EffectKind.EvolutionAura);

            // Layer 4 (Stage 3 Apex ONLY): Ultra-thin painted 03.jpeg lightning bolts crackling around edges!
            var boltObj = new GameObject("EvoStage3ThinLightning");
            boltObj.transform.SetParent(evoCrestRoot.transform, false);
            var boltRt = boltObj.AddComponent<RectTransform>();
            boltRt.anchorMin = Vector2.zero;
            boltRt.anchorMax = Vector2.one;
            boltRt.offsetMin = Vector2.zero;
            boltRt.offsetMax = Vector2.zero;
            evoLightningParticles = boltObj.AddComponent<CardStatusParticleVFX>();
            evoLightningParticles.Configure(CardStatusParticleVFX.EffectKind.EvoStage3Lightning);
            boltObj.SetActive(false);

            // Layer 5 (Over Card 4 Outer Edges ONLY — 100% transparent center!): Subtle Rim-Light Spill blending card border into aura!
            if (fieldCardToken != null && evoEdgeWrapImage == null)
            {
                var wrapObj = new GameObject("EvoCardEdgeWrapGlow");
                wrapObj.transform.SetParent(fieldCardToken.transform, false);
                // Place right above tokenFrameImage so it kisses the 4 outer edges without covering ATK/DEF circles or gems!
                int wrapIdx = tokenFrameImage != null ? tokenFrameImage.transform.GetSiblingIndex() + 1 : 2;
                wrapObj.transform.SetSiblingIndex(Mathf.Min(wrapIdx, fieldCardToken.transform.childCount - 1));
                var wrapRt = wrapObj.AddComponent<RectTransform>();
                wrapRt.anchorMin = Vector2.zero;
                wrapRt.anchorMax = Vector2.one;
                wrapRt.offsetMin = new Vector2(-2f, -2f);
                wrapRt.offsetMax = new Vector2(2f, 2f);
                evoEdgeWrapImage = wrapObj.AddComponent<RawImage>();
                evoEdgeWrapImage.texture = s_evoEdgeWrapTex;
                evoEdgeWrapImage.color = new Color(displayedEvoColor.r, displayedEvoColor.g, displayedEvoColor.b, 0.32f);
                evoEdgeWrapImage.raycastTarget = false;
                if (addMat != null) evoEdgeWrapImage.material = addMat;
                wrapObj.SetActive(false);
            }

            evoCrestRoot.SetActive(false);
        }

        private void EnsureTauntBarrierCreated()
        {
            if (tauntBarrierRoot != null) return;
            var sp = LoadStatusVfxSpriteCached(ref s_tauntBarrierPlateSprite, "StatusVFX/vfx_taunt_barrier_plate");
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            tauntBarrierRoot = new GameObject("TauntBarrierSidePlatesVFX");
            tauntBarrierRoot.transform.SetParent(parentTf, false);
            var rootRt = tauntBarrierRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = Vector2.zero;
            rootRt.anchorMax = Vector2.one;
            rootRt.offsetMin = Vector2.zero;
            rootRt.offsetMax = Vector2.zero;
            tauntBarrierCg = tauntBarrierRoot.AddComponent<CanvasGroup>();
            tauntBarrierCg.blocksRaycasts = false;
            tauntBarrierCg.interactable = false;

            // Left curved guard plate (mirrored horizontally) at middle-left edge
            var lObj = new GameObject("LeftGuardPlate");
            lObj.transform.SetParent(tauntBarrierRoot.transform, false);
            var lRt = lObj.AddComponent<RectTransform>();
            lRt.anchorMin = new Vector2(0f, 0.5f);
            lRt.anchorMax = new Vector2(0f, 0.5f);
            lRt.anchoredPosition = new Vector2(-4f, 0f);
            lRt.sizeDelta = new Vector2(28f, 64f);
            lRt.localScale = new Vector3(-1f, 1f, 1f);
            tauntBarrierLeftImg = lObj.AddComponent<Image>();
            tauntBarrierLeftImg.sprite = sp;
            tauntBarrierLeftImg.preserveAspect = true;
            tauntBarrierLeftImg.raycastTarget = false;

            // Right curved guard plate at middle-right edge
            var rObj = new GameObject("RightGuardPlate");
            rObj.transform.SetParent(tauntBarrierRoot.transform, false);
            var rRt = rObj.AddComponent<RectTransform>();
            rRt.anchorMin = new Vector2(1f, 0.5f);
            rRt.anchorMax = new Vector2(1f, 0.5f);
            rRt.anchoredPosition = new Vector2(4f, 0f);
            rRt.sizeDelta = new Vector2(28f, 64f);
            tauntBarrierRightImg = rObj.AddComponent<Image>();
            tauntBarrierRightImg.sprite = sp;
            tauntBarrierRightImg.preserveAspect = true;
            tauntBarrierRightImg.raycastTarget = false;

            tauntBarrierRoot.SetActive(false);
        }

        private void EnsureTauntMonsterCreated()
        {
            if (tauntMonsterRoot != null) return;
            var sp = LoadStatusVfxSpriteCached(ref s_tauntMonsterFaceSprite, "StatusVFX/vfx_taunt_monster_face");
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            tauntMonsterRoot = new GameObject("TauntMonsterCrimsonFaceVFX");
            tauntMonsterRoot.transform.SetParent(parentTf, false);
            var rt = tauntMonsterRoot.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 1f);
            rt.anchorMax = new Vector2(0.5f, 1f);
            rt.anchoredPosition = new Vector2(0f, -33f); // Cleanly below top-center Mana orb!
            rt.sizeDelta = new Vector2(36f, 36f);
            tauntMonsterCg = tauntMonsterRoot.AddComponent<CanvasGroup>();
            tauntMonsterCg.blocksRaycasts = false;
            tauntMonsterCg.interactable = false;

            tauntMonsterImg = tauntMonsterRoot.AddComponent<Image>();
            tauntMonsterImg.sprite = sp;
            tauntMonsterImg.preserveAspect = true;
            tauntMonsterImg.color = Color.white;
            tauntMonsterImg.raycastTarget = false;

            tauntMonsterRoot.SetActive(false);
        }

        private void EnsureDoubleStrikeCreated()
        {
            if (doubleStrikeRoot != null) return;
            var sp = LoadStatusVfxSpriteCached(ref s_doubleStrikeX2Sprite, "StatusVFX/vfx_double_strike_x2");
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            doubleStrikeRoot = new GameObject("DoubleStrikeX2VFX");
            doubleStrikeRoot.transform.SetParent(parentTf, false);
            var rt = doubleStrikeRoot.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0f, 0f);
            rt.anchorMax = new Vector2(0f, 0f);
            rt.anchoredPosition = new Vector2(17.5f, -5f); // Directly UNDER the Bottom-Left ATK circle (clear of Weaken above!)
            rt.sizeDelta = new Vector2(38f, 38f);
            doubleStrikeCg = doubleStrikeRoot.AddComponent<CanvasGroup>();
            doubleStrikeCg.blocksRaycasts = false;
            doubleStrikeCg.interactable = false;

            doubleStrikeImg = doubleStrikeRoot.AddComponent<Image>();
            doubleStrikeImg.sprite = sp;
            doubleStrikeImg.preserveAspect = true;
            doubleStrikeImg.color = Color.white;
            doubleStrikeImg.raycastTarget = false;
            var dsShadow = doubleStrikeRoot.AddComponent<Shadow>();
            dsShadow.effectColor = new Color(0f, 0f, 0f, 0.90f);
            dsShadow.effectDistance = new Vector2(1.5f, -1.5f);

            doubleStrikeRoot.SetActive(false);
        }

        private void EnsureDoubleSkillCreated()
        {
            if (doubleSkillRoot != null) return;
            var sp = LoadStatusVfxSpriteCached(ref s_doubleSkillX2Sprite, "StatusVFX/vfx_double_skill_x2");
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            doubleSkillRoot = new GameObject("DoubleSkillX2VFX");
            doubleSkillRoot.transform.SetParent(parentTf, false);
            var rt = doubleSkillRoot.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0f);
            rt.anchorMax = new Vector2(0.5f, 0f);
            rt.anchoredPosition = new Vector2(0f, -5f); // Bottom-Center right alongside Double Strike x2 (renders ABOVE Root vines!)
            rt.sizeDelta = new Vector2(38f, 38f);
            doubleSkillCg = doubleSkillRoot.AddComponent<CanvasGroup>();
            doubleSkillCg.blocksRaycasts = false;
            doubleSkillCg.interactable = false;

            doubleSkillImg = doubleSkillRoot.AddComponent<Image>();
            doubleSkillImg.sprite = sp;
            doubleSkillImg.preserveAspect = true;
            doubleSkillImg.color = Color.white;
            doubleSkillImg.raycastTarget = false;
            var dskShadow = doubleSkillRoot.AddComponent<Shadow>();
            dskShadow.effectColor = new Color(0f, 0f, 0f, 0.90f);
            dskShadow.effectDistance = new Vector2(1.5f, -1.5f);

            doubleSkillRoot.SetActive(false);
        }

        private static Color GetEvolutionStageColor(string element, int stage)
        {
            string el = (element ?? "").Trim();
            int s = Mathf.Clamp(stage, 1, 3);
            switch (el)
            {
                case "Fire":
                    // Fire: Stage 1 Light Yellow -> Stage 2 Strong Gold-Yellow -> Stage 3 Intense Crimson Red!
                    return s == 1 ? new Color(1.00f, 0.95f, 0.56f, 1f)
                         : (s == 2 ? new Color(1.00f, 0.80f, 0.14f, 1f) : new Color(1.00f, 0.18f, 0.10f, 1f));
                case "Water":
                    return s == 1 ? new Color(0.62f, 0.91f, 1.00f, 1f)
                         : (s == 2 ? new Color(0.18f, 0.74f, 1.00f, 1f) : new Color(0.12f, 0.44f, 1.00f, 1f));
                case "Ice":
                    return s == 1 ? new Color(0.84f, 0.98f, 1.00f, 1f)
                         : (s == 2 ? new Color(0.36f, 0.92f, 1.00f, 1f) : new Color(0.10f, 0.78f, 1.00f, 1f));
                case "Electric":
                    // Electric: Unified Light Purple / Electric Lavender across all 3 stages
                    return s == 1 ? new Color(0.80f, 0.62f, 1.00f, 1f)
                         : (s == 2 ? new Color(0.72f, 0.46f, 1.00f, 1f) : new Color(0.78f, 0.42f, 1.00f, 1f));
                case "Nature":
                case "Forest":
                    // Nature: Deeper richer forest emerald green (less bright neon)
                    return s == 1 ? new Color(0.28f, 0.72f, 0.34f, 1f)
                         : (s == 2 ? new Color(0.10f, 0.58f, 0.20f, 1f) : new Color(0.04f, 0.46f, 0.16f, 1f));
                case "Earth":
                    // Earth: Darker richer umber-terracotta-bronze (clearly darker than bright golden Sand!)
                    return s == 1 ? new Color(0.74f, 0.46f, 0.24f, 1f)
                         : (s == 2 ? new Color(0.62f, 0.32f, 0.12f, 1f) : new Color(0.54f, 0.20f, 0.08f, 1f));
                case "Desert":
                case "Sand":
                    return s == 1 ? new Color(1.00f, 0.94f, 0.70f, 1f)
                         : (s == 2 ? new Color(1.00f, 0.74f, 0.18f, 1f) : new Color(1.00f, 0.36f, 0.10f, 1f));
                case "Air":
                    return s == 1 ? new Color(0.76f, 1.00f, 0.94f, 1f)
                         : (s == 2 ? new Color(0.30f, 0.96f, 0.78f, 1f) : new Color(0.12f, 0.90f, 1.00f, 1f));
                case "Light":
                    return s == 1 ? new Color(1.00f, 0.99f, 0.84f, 1f)
                         : (s == 2 ? new Color(1.00f, 0.90f, 0.38f, 1f) : new Color(1.00f, 0.96f, 0.72f, 1f));
                case "Dark":
                    // Dark: Very dark abyssal purple + shadow black (rendered with alpha-blend!)
                    return s == 1 ? new Color(0.24f, 0.06f, 0.38f, 1f)
                         : (s == 2 ? new Color(0.15f, 0.02f, 0.25f, 1f) : new Color(0.06f, 0.01f, 0.11f, 1f));
                case "Arcane":
                case "Arcane Monsters":
                    return s == 1 ? new Color(1.00f, 0.76f, 0.96f, 1f)
                         : (s == 2 ? new Color(0.96f, 0.36f, 0.92f, 1f) : new Color(1.00f, 0.14f, 0.78f, 1f));
                default:
                    return s == 1 ? new Color(0.72f, 0.94f, 1.00f, 1f)
                         : (s == 2 ? new Color(1.00f, 0.88f, 0.36f, 1f) : new Color(1.00f, 0.34f, 0.22f, 1f));
            }
        }

        private void UpdateEvolutionStageCrest(MonsterInstance instance, bool animateChanges)
        {
            int targetStage = (instance != null && instance.IsAlive && instance.isEvolving && !isFlightHidden)
                ? Mathf.Clamp(instance.evoStage, 1, 3)
                : 0;

            int prevStage = displayedEvoStage;
            displayedEvoStage = targetStage;

            if (targetStage > 0)
            {
                string elem = instance.data != null ? instance.data.element : "";
                bool isDarkElem = string.Equals((elem ?? "").Trim(), "Dark", StringComparison.OrdinalIgnoreCase);
                displayedEvoColor = GetEvolutionStageColor(elem, targetStage);
                EnsureEvoCrestCreated();
                if (evoRimImage != null)
                {
                    evoRimImage.material = isDarkElem ? null : GetOrCreateSlotAdditiveMat();
                }
                if (evoPaintedFrameImage != null)
                {
                    evoPaintedFrameImage.material = isDarkElem ? null : GetOrCreateSlotAdditiveMat();
                }
                if (evoEdgeWrapImage != null)
                {
                    evoEdgeWrapImage.material = isDarkElem ? null : GetOrCreateSlotAdditiveMat();
                    if (!evoEdgeWrapImage.gameObject.activeSelf) evoEdgeWrapImage.gameObject.SetActive(true);
                }
                if (evoAuraParticles != null)
                {
                    evoAuraParticles.SetEvolutionStage(targetStage, displayedEvoColor, isDarkElem);
                }
                if (evoLightningParticles != null)
                {
                    bool showBolts = targetStage >= 3;
                    evoLightningParticles.evolutionAuraColor = isDarkElem ? new Color(0.68f, 0.24f, 1.0f, 1f) : displayedEvoColor;
                    if (evoLightningParticles.gameObject.activeSelf != showBolts)
                        evoLightningParticles.gameObject.SetActive(showBolts);
                }
                if (evoCrestRoot != null)
                {
                    // Always keep strictly BEHIND fieldCardToken so all card art & effects stay on top!
                    evoCrestRoot.transform.SetAsFirstSibling();
                }
            }

            if (targetStage <= 0 && evoEdgeWrapImage != null && evoEdgeWrapImage.gameObject.activeSelf)
            {
                evoEdgeWrapImage.gameObject.SetActive(false);
            }

            if (targetStage != prevStage)
            {
                if (evoCrestTransitionCo != null) StopCoroutine(evoCrestTransitionCo);
                bool entering = targetStage > 0;
                if (animateChanges && evoCrestRoot != null)
                {
                    evoCrestTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        evoCrestRoot, evoCrestCanvasGroup, evoCrestRect, entering, 0.28f, 0.20f, () => evoCrestTransitionCo = null));
                }
                else
                {
                    if (evoCrestRoot != null)
                    {
                        evoCrestRoot.SetActive(entering);
                        if (entering) evoCrestRoot.transform.SetAsFirstSibling();
                    }
                    if (evoCrestCanvasGroup != null) evoCrestCanvasGroup.alpha = entering ? 1f : 0f;
                    if (evoCrestRect != null) evoCrestRect.localScale = Vector3.one;
                }
            }
            else if (targetStage > 0 && evoCrestRoot != null)
            {
                if (!evoCrestRoot.activeSelf) evoCrestRoot.SetActive(true);
                evoCrestRoot.transform.SetAsFirstSibling();
            }
        }

        private static void EnsureEntryShieldMaterialsCreated()
        {
            if (s_entryShieldRingTex == null)
                s_entryShieldRingTex = Resources.Load<Texture2D>("StatusVFX/vfx_entry_shield_ring");
            if (s_entryShieldBloomTex == null)
                s_entryShieldBloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");

            if (s_entryShieldBackMat == null || s_entryShieldFrontMat == null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/EntryShieldOrbitRingUI") ?? Shader.Find("UI/EntryShieldOrbitRing");
                if (sh != null)
                {
                    s_entryShieldBackMat = new Material(sh);
                    s_entryShieldBackMat.hideFlags = HideFlags.HideAndDontSave;
                    s_entryShieldBackMat.SetFloat("_HalfMode", 0f);
                    s_entryShieldBackMat.SetFloat("_TiltRad", -0.26f);
                    s_entryShieldBackMat.SetFloat("_SquashY", 0.44f);
                    s_entryShieldBackMat.SetFloat("_SpinSpeed", 1.35f);

                    s_entryShieldFrontMat = new Material(sh);
                    s_entryShieldFrontMat.hideFlags = HideFlags.HideAndDontSave;
                    s_entryShieldFrontMat.SetFloat("_HalfMode", 1f);
                    s_entryShieldFrontMat.SetFloat("_TiltRad", -0.26f);
                    s_entryShieldFrontMat.SetFloat("_SquashY", 0.44f);
                    s_entryShieldFrontMat.SetFloat("_SpinSpeed", 1.35f);
                }
            }
        }

        private void UpdateMonsterHoverAndShadow()
        {
            if (fieldCardToken == null || !fieldCardToken.activeSelf || isFlightHidden || currentMonsterInstance == null || !currentMonsterInstance.IsAlive)
            {
                if (cardGroundShadowObj != null && cardGroundShadowObj.activeSelf)
                    cardGroundShadowObj.SetActive(false);
                hoverFloatCurrentY = 0f;
                return;
            }

            // Lazy-create soft feathered ground contact shadow (strictly behind fieldCardToken, zero programmatic rectangle!)
            if (cardGroundShadowObj == null)
            {
                if (s_evoUnderglowTex == null) s_evoUnderglowTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_underglow");
                if (s_evoUnderglowTex != null)
                {
                    cardGroundShadowObj = new GameObject("CardGroundContactShadow", typeof(RectTransform), typeof(RawImage));
                    cardGroundShadowObj.transform.SetParent(transform, false);
                    cardGroundShadowObj.transform.SetAsFirstSibling();
                    cardGroundShadowRect = cardGroundShadowObj.GetComponent<RectTransform>();
                    cardGroundShadowRect.anchorMin = new Vector2(0.5f, 0.5f);
                    cardGroundShadowRect.anchorMax = new Vector2(0.5f, 0.5f);
                    cardGroundShadowRect.pivot = new Vector2(0.5f, 0.5f);
                    cardGroundShadowRect.anchoredPosition = new Vector2(0f, -8f);
                    cardGroundShadowRect.sizeDelta = new Vector2(168f, 200f);
                    cardGroundShadowImg = cardGroundShadowObj.GetComponent<RawImage>();
                    cardGroundShadowImg.texture = s_evoUnderglowTex;
                    cardGroundShadowImg.color = new Color(0f, 0f, 0f, 0.42f);
                    cardGroundShadowImg.raycastTarget = false;
                }
            }

            bool isBarrier = currentMonsterInstance.IsBarrier || (currentCardData != null && currentCardData.is_barrier);
            bool isBusyAnimating = hitFlashCoroutine != null || skillFeedbackCo != null || isMorphAnimating || dodgeVanishCo != null;

            if (cardGroundShadowObj != null)
            {
                if (!cardGroundShadowObj.activeSelf) cardGroundShadowObj.SetActive(true);
                int tokIdx = fieldCardToken.transform.GetSiblingIndex();
                if (cardGroundShadowObj.transform.GetSiblingIndex() >= tokIdx)
                    cardGroundShadowObj.transform.SetSiblingIndex(Mathf.Max(0, tokIdx));
            }

            if (!EnableMonsterHoverFloat || isBarrier)
            {
                // Barriers stay 100% heavy, solid, and grounded on the arena floor
                if (!isBusyAnimating && Mathf.Abs(hoverFloatCurrentY) > 0.01f)
                {
                    hoverFloatCurrentY = 0f;
                    fieldCardToken.transform.localPosition = Vector3.zero;
                }
                if (cardGroundShadowImg != null && cardGroundShadowRect != null)
                {
                    cardGroundShadowRect.anchoredPosition = new Vector2(0f, -5f);
                    cardGroundShadowRect.localScale = new Vector3(0.98f, 0.98f, 1f);
                    cardGroundShadowImg.color = new Color(0f, 0f, 0f, 0.48f);
                }
                return;
            }

            // Desynchronized calm whisper float for Combat Monsters (~3.8s cycle, 0.4px..5.2px lift)
            float phase = slotIndex * 1.37f + (isPlayerSide ? 0.0f : 2.15f);
            float wave = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 1.65f + phase); // 0..1 smooth breath
            float targetY = 0.6f + wave * 4.6f;

            if (!isBusyAnimating)
            {
                hoverFloatCurrentY = Mathf.Lerp(hoverFloatCurrentY, targetY, Mathf.Clamp01(Time.unscaledDeltaTime * 8f));
                fieldCardToken.transform.localPosition = new Vector3(0f, hoverFloatCurrentY, 0f);
            }

            // Ground shadow stays anchored on the floor and softly expands/fades as the monster rises above it!
            if (cardGroundShadowImg != null && cardGroundShadowRect != null)
            {
                float liftNorm = Mathf.Clamp01(hoverFloatCurrentY / 5.2f);
                cardGroundShadowRect.anchoredPosition = new Vector2(0f, Mathf.Lerp(-6f, -10f, liftNorm));
                float shScale = Mathf.Lerp(0.99f, 1.05f, liftNorm);
                cardGroundShadowRect.localScale = new Vector3(shScale, shScale, 1f);
                cardGroundShadowImg.color = new Color(0f, 0f, 0f, Mathf.Lerp(0.46f, 0.28f, liftNorm));
            }
        }

        private void EnsureArrivalWardRingCreated()
        {
            EnsureEntryShieldMaterialsCreated();
            if (s_entryShieldRingTex == null) return;

            const float ringSize = 296f;

            // Back Arc (strictly BEHIND fieldCardToken so the upper arc wraps behind the monster!)
            if (arrivalWardBackRoot == null)
            {
                arrivalWardBackRoot = new GameObject("ArrivalWardBackArcVFX", typeof(RectTransform), typeof(RawImage));
                arrivalWardBackRoot.transform.SetParent(transform, false);
                if (fieldCardToken != null)
                    arrivalWardBackRoot.transform.SetSiblingIndex(Mathf.Max(0, fieldCardToken.transform.GetSiblingIndex()));
                else
                    arrivalWardBackRoot.transform.SetAsFirstSibling();

                arrivalWardBackRect = arrivalWardBackRoot.GetComponent<RectTransform>();
                arrivalWardBackRect.anchorMin = new Vector2(0.5f, 0.5f);
                arrivalWardBackRect.anchorMax = new Vector2(0.5f, 0.5f);
                arrivalWardBackRect.pivot = new Vector2(0.5f, 0.5f);
                arrivalWardBackRect.anchoredPosition = new Vector2(0f, -4f);
                arrivalWardBackRect.sizeDelta = new Vector2(ringSize, ringSize);

                arrivalWardBackImg = arrivalWardBackRoot.GetComponent<RawImage>();
                arrivalWardBackImg.texture = s_entryShieldRingTex;
                arrivalWardBackImg.color = new Color(1.00f, 0.96f, 0.86f, 0.94f);
                arrivalWardBackImg.raycastTarget = false;
                if (s_entryShieldBackMat != null) arrivalWardBackImg.material = s_entryShieldBackMat;
                arrivalWardBackRoot.SetActive(false);
            }

            // Front Arc (inside fieldCardToken, always SetAsLastSibling so the lower arc sweeps cleanly OVER Reflect Thorns & all card VFX!)
            if (arrivalWardFrontRoot == null && fieldCardToken != null)
            {
                arrivalWardFrontRoot = new GameObject("ArrivalWardFrontArcVFX", typeof(RectTransform), typeof(RawImage));
                arrivalWardFrontRoot.transform.SetParent(fieldCardToken.transform, false);
                arrivalWardFrontRoot.transform.SetAsLastSibling();

                arrivalWardFrontRect = arrivalWardFrontRoot.GetComponent<RectTransform>();
                arrivalWardFrontRect.anchorMin = new Vector2(0.5f, 0.5f);
                arrivalWardFrontRect.anchorMax = new Vector2(0.5f, 0.5f);
                arrivalWardFrontRect.pivot = new Vector2(0.5f, 0.5f);
                arrivalWardFrontRect.anchoredPosition = new Vector2(0f, -4f);
                arrivalWardFrontRect.sizeDelta = new Vector2(ringSize, ringSize);

                arrivalWardFrontImg = arrivalWardFrontRoot.GetComponent<RawImage>();
                arrivalWardFrontImg.texture = s_entryShieldRingTex;
                arrivalWardFrontImg.color = new Color(1.00f, 0.96f, 0.86f, 0.94f);
                arrivalWardFrontImg.raycastTarget = false;
                if (s_entryShieldFrontMat != null) arrivalWardFrontImg.material = s_entryShieldFrontMat;
                arrivalWardFrontRoot.SetActive(false);
            }
        }

        private void UpdateArrivalWardRing(MonsterInstance instance, bool animateChanges)
        {
            // Law #35 Arrival Ward: strictly for newly summoned non-Barrier, non-Haste, non-Spy monsters (both Player & Enemy!)
            bool isExcluded = instance == null
                || instance.IsBarrier
                || (instance.data != null && instance.data.is_barrier)
                || instance.IsSpy
                || instance.hasHaste
                || instance.HasPassiveSubstr("Haste") != null;
            bool showWard = !isExcluded && instance.IsAlive && instance.HasArrivalWard && !isFlightHidden;
            bool wasActive = isArrivalWardVisualActive;
            isArrivalWardVisualActive = showWard;

            if (showWard)
            {
                EnsureArrivalWardRingCreated();
                if (arrivalWardBackRoot != null && !arrivalWardBackRoot.activeSelf) arrivalWardBackRoot.SetActive(true);
                if (arrivalWardFrontRoot != null)
                {
                    if (!arrivalWardFrontRoot.activeSelf) arrivalWardFrontRoot.SetActive(true);
                    arrivalWardFrontRoot.transform.SetAsLastSibling();
                }
                if (arrivalWardBackRoot != null && fieldCardToken != null)
                {
                    int tokIdx = fieldCardToken.transform.GetSiblingIndex();
                    if (arrivalWardBackRoot.transform.GetSiblingIndex() >= tokIdx)
                        arrivalWardBackRoot.transform.SetSiblingIndex(Mathf.Max(0, tokIdx));
                }
            }
            else
            {
                if (arrivalWardBackRoot != null) arrivalWardBackRoot.SetActive(false);
                if (arrivalWardFrontRoot != null) arrivalWardFrontRoot.SetActive(false);

                // When Arrival Ward breaks/expires on the same unit, burst into glowing painted orbital shards!
                if (wasActive && animateChanges && gameObject.activeInHierarchy)
                {
                    if (arrivalWardBreakCo != null) StopCoroutine(arrivalWardBreakCo);
                    arrivalWardBreakCo = StartCoroutine(PlayArrivalWardBreakRoutine());
                }
            }
        }

        private System.Collections.IEnumerator PlayArrivalWardBreakRoutine()
        {
            EnsureEntryShieldMaterialsCreated();
            if (s_entryShieldRingTex == null) { arrivalWardBreakCo = null; yield break; }

            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            var burstRoot = new GameObject("ArrivalWardBreakBurstVFX", typeof(RectTransform), typeof(CanvasGroup));
            burstRoot.transform.SetParent(parentTf, false);
            burstRoot.transform.SetAsLastSibling();
            var rootRt = burstRoot.GetComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = new Vector2(0f, -4f);
            rootRt.sizeDelta = new Vector2(296f, 296f);
            var rootCg = burstRoot.GetComponent<CanvasGroup>();
            rootCg.blocksRaycasts = false;
            rootCg.interactable = false;

            Material addMat = GetOrCreateSlotAdditiveMat();

            // 1. Soft golden-silver fracture flash bloom
            RectTransform flashRt = null;
            RawImage flashImg = null;
            if (s_entryShieldBloomTex != null)
            {
                var fObj = new GameObject("WardBreakFlash", typeof(RectTransform), typeof(RawImage));
                fObj.transform.SetParent(burstRoot.transform, false);
                flashRt = fObj.GetComponent<RectTransform>();
                flashRt.anchorMin = new Vector2(0.5f, 0.5f);
                flashRt.anchorMax = new Vector2(0.5f, 0.5f);
                flashRt.sizeDelta = new Vector2(165f, 92f);
                flashRt.localRotation = Quaternion.Euler(0f, 0f, -15f);
                flashImg = fObj.GetComponent<RawImage>();
                flashImg.texture = s_entryShieldBloomTex;
                flashImg.color = new Color(1.0f, 0.94f, 0.74f, 0.85f);
                flashImg.raycastTarget = false;
                if (addMat != null) flashImg.material = addMat;
            }

            // 2. 8 Real painted ring-arc shards sampled directly from vfx_entry_shield_ring.png exploding along the tilted orbit!
            const int shardCount = 8;
            var shardRts = new RectTransform[shardCount];
            var shardImgs = new RawImage[shardCount];
            var shardStart = new Vector2[shardCount];
            var shardVel = new Vector2[shardCount];
            var shardRot0 = new float[shardCount];
            var shardRotVel = new float[shardCount];

            // 8 distinct painted rim crops around the circular ward ring
            Rect[] rimUvs = new Rect[]
            {
                new Rect(0.36f, 0.76f, 0.28f, 0.22f),
                new Rect(0.68f, 0.66f, 0.24f, 0.24f),
                new Rect(0.76f, 0.36f, 0.22f, 0.28f),
                new Rect(0.66f, 0.08f, 0.24f, 0.24f),
                new Rect(0.36f, 0.02f, 0.28f, 0.22f),
                new Rect(0.08f, 0.08f, 0.24f, 0.24f),
                new Rect(0.02f, 0.36f, 0.22f, 0.28f),
                new Rect(0.08f, 0.66f, 0.24f, 0.24f)
            };

            const float tilt = -0.26f;
            float cosT = Mathf.Cos(tilt);
            float sinT = Mathf.Sin(tilt);

            for (int i = 0; i < shardCount; i++)
            {
                float ang = (i / (float)shardCount) * Mathf.PI * 2f + UnityEngine.Random.Range(-0.18f, 0.18f);
                float ex = Mathf.Cos(ang) * 116f;
                float ey = Mathf.Sin(ang) * 116f * 0.44f;
                Vector2 orbitPos = new Vector2(ex * cosT - ey * sinT, ex * sinT + ey * cosT);

                var sObj = new GameObject($"WardArcShard_{i}", typeof(RectTransform), typeof(RawImage));
                sObj.transform.SetParent(burstRoot.transform, false);
                var rt = sObj.GetComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                rt.pivot = new Vector2(0.5f, 0.5f);
                rt.anchoredPosition = orbitPos;
                float sw = UnityEngine.Random.Range(34f, 48f);
                float sh = UnityEngine.Random.Range(24f, 36f);
                rt.sizeDelta = new Vector2(sw, sh);

                shardStart[i] = orbitPos;
                Vector2 dir = orbitPos.sqrMagnitude > 1f ? orbitPos.normalized : Vector2.up;
                shardVel[i] = dir * UnityEngine.Random.Range(36f, 68f) + new Vector2(0f, UnityEngine.Random.Range(-10f, 18f));
                shardRot0[i] = Mathf.Rad2Deg * ang + UnityEngine.Random.Range(-25f, 25f);
                shardRotVel[i] = UnityEngine.Random.Range(-190f, 190f);
                rt.localRotation = Quaternion.Euler(0f, 0f, shardRot0[i]);

                var img = sObj.GetComponent<RawImage>();
                img.texture = s_entryShieldRingTex;
                img.uvRect = rimUvs[i % rimUvs.Length];
                img.color = new Color(1.0f, 0.95f, 0.80f, 1f);
                img.raycastTarget = false;
                if (addMat != null) img.material = addMat;

                shardRts[i] = rt;
                shardImgs[i] = img;
            }

            float t = 0f;
            const float dur = 0.42f;
            while (t < dur && burstRoot != null)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / dur);
                float ease = 1f - (1f - u) * (1f - u);

                if (flashRt != null && flashImg != null)
                {
                    float fu = Mathf.Clamp01(u / 0.45f);
                    float fsc = Mathf.Lerp(0.70f, 1.48f, fu);
                    flashRt.localScale = new Vector3(fsc, fsc, 1f);
                    flashImg.color = new Color(1.0f, 0.95f, 0.78f, (1f - fu) * (1f - fu) * 0.85f);
                }

                float inv = 1f - u;
                for (int i = 0; i < shardCount; i++)
                {
                    if (shardRts[i] == null) continue;
                    shardRts[i].anchoredPosition = shardStart[i] + shardVel[i] * ease;
                    shardRts[i].localRotation = Quaternion.Euler(0f, 0f, shardRot0[i] + shardRotVel[i] * u);
                    float sc = Mathf.Lerp(1.05f, 0.35f, u);
                    shardRts[i].localScale = new Vector3(sc, sc, 1f);
                    shardImgs[i].color = new Color(1.0f, 0.95f, 0.80f, inv * inv);
                }

                yield return null;
            }

            if (burstRoot != null) GameObject.Destroy(burstRoot);
            arrivalWardBreakCo = null;
        }

        private void EnsureAllAttackArcsCreated()
        {
            if (allAttackArcsRoot != null) return;

            if (s_allAttackSideArcTex == null)
                s_allAttackSideArcTex = Resources.Load<Texture2D>("StatusVFX/vfx_all_attack_side_arc");

            Material addMat = GetOrCreateSlotAdditiveMat();

            // Hugs Top-Left (╭) & Top-Right (╮) upper corners of the card — zero overlap with neighbor cards or top-center DoTs!
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            allAttackArcsRoot = new GameObject("AllAttackSideArcsVFX");
            allAttackArcsRoot.transform.SetParent(parentTf, false);
            var rootRt = allAttackArcsRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = Vector2.zero;
            rootRt.anchorMax = Vector2.one;
            rootRt.offsetMin = Vector2.zero;
            rootRt.offsetMax = Vector2.zero;
            rootRt.localScale = new Vector3(1f, isPlayerSide ? 1f : -1f, 1f);
            allAttackCanvasGroup = allAttackArcsRoot.AddComponent<CanvasGroup>();
            allAttackCanvasGroup.blocksRaycasts = false;
            allAttackCanvasGroup.interactable = false;

            // Top-Left corner arc (╭): mirrored horizontally + rotated -45 deg to wrap cleanly around Top-Left corner
            var leftObj = new GameObject("TopLeftSlashArc");
            leftObj.transform.SetParent(allAttackArcsRoot.transform, false);
            var lRt = leftObj.AddComponent<RectTransform>();
            lRt.anchorMin = new Vector2(0f, 1f);
            lRt.anchorMax = new Vector2(0f, 1f);
            lRt.pivot = new Vector2(0.5f, 0.5f);
            lRt.anchoredPosition = new Vector2(-2f, 2f);
            lRt.sizeDelta = new Vector2(24f, 54f);
            lRt.localScale = new Vector3(-1f, 1f, 1f);
            lRt.localRotation = Quaternion.Euler(0f, 0f, -45f);
            allAttackLeftArc = leftObj.AddComponent<RawImage>();
            allAttackLeftArc.texture = s_allAttackSideArcTex;
            allAttackLeftArc.color = Color.white;
            allAttackLeftArc.raycastTarget = false;
            if (addMat != null) allAttackLeftArc.material = addMat;

            // Top-Right corner arc (╮): rotated +45 deg to wrap cleanly around Top-Right corner
            var rightObj = new GameObject("TopRightSlashArc");
            rightObj.transform.SetParent(allAttackArcsRoot.transform, false);
            var rRt = rightObj.AddComponent<RectTransform>();
            rRt.anchorMin = new Vector2(1f, 1f);
            rRt.anchorMax = new Vector2(1f, 1f);
            rRt.pivot = new Vector2(0.5f, 0.5f);
            rRt.anchoredPosition = new Vector2(2f, 2f);
            rRt.sizeDelta = new Vector2(24f, 54f);
            rRt.localRotation = Quaternion.Euler(0f, 0f, 45f);
            allAttackRightArc = rightObj.AddComponent<RawImage>();
            allAttackRightArc.texture = s_allAttackSideArcTex;
            allAttackRightArc.color = Color.white;
            allAttackRightArc.raycastTarget = false;
            if (addMat != null) allAttackRightArc.material = addMat;

            allAttackArcsRoot.SetActive(false);
        }

        /// <summary>
        /// Triggered when Evasion successfully dodges an incoming normal attack (or via Simulator TEST DODGE).
        /// Rapidly sidesteps & fades the card nearly invisible as the attack whiffs, then snaps back cleanly.
        /// </summary>
        public void PlayDodgeVanishFeedback()
        {
            if (fieldCardToken == null || !isActiveAndEnabled) return;
            var tokRt = fieldCardToken.GetComponent<RectTransform>();
            if (dodgeVanishCo != null)
            {
                StopCoroutine(dodgeVanishCo);
                // Reset immediately to true resting home position so rapid multi-dodges NEVER drift!
                if (tokRt != null) tokRt.anchoredPosition = Vector2.zero;
            }
            dodgeVanishCo = StartCoroutine(AnimateDodgeVanishRoutine());
        }

        private System.Collections.IEnumerator AnimateDodgeVanishRoutine()
        {
            isDodgeVanishing = true;
            if (tokenCanvasGroup == null)
            {
                tokenCanvasGroup = fieldCardToken.GetComponent<CanvasGroup>();
                if (tokenCanvasGroup == null) tokenCanvasGroup = fieldCardToken.AddComponent<CanvasGroup>();
            }
            var tokRt = fieldCardToken.GetComponent<RectTransform>();
            Vector2 origPos = Vector2.zero; // fieldCardToken home anchor is always (0, 0)
            // Dynamically alternate Right <-> Left on every dodge (first dodge chosen randomly!)
            float sideDir = lastDodgeSideDir == 0f ? (UnityEngine.Random.value < 0.5f ? 1f : -1f) : -lastDodgeSideDir;
            lastDodgeSideDir = sideDir;
            float shiftX = sideDir * 24f;

            // Fade behind-card auras (AbilityElementalAura / EvolutionAura) alongside the card so ZERO red/colored glow stays behind!
            CanvasGroup auraCg = null;
            if (auraRoot != null && auraRoot.activeSelf)
            {
                auraCg = auraRoot.GetComponent<CanvasGroup>();
                if (auraCg == null) auraCg = auraRoot.AddComponent<CanvasGroup>();
                auraCg.blocksRaycasts = false;
                auraCg.interactable = false;
            }
            bool hadEvoAura = evoCrestRoot != null && evoCrestRoot.activeSelf && evoCrestCanvasGroup != null;

            // Phase 1: Rapid sidestep + vanish fade (0.11s)
            float t = 0f;
            const float vanishDur = 0.11f;
            while (t < vanishDur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / vanishDur);
                float ease = 1f - (1f - u) * (1f - u);
                float a = Mathf.Lerp(1f, 0.08f, ease);
                if (tokenCanvasGroup != null) tokenCanvasGroup.alpha = a;
                if (auraCg != null) auraCg.alpha = Mathf.Lerp(1f, 0f, ease);
                if (hadEvoAura && evoCrestCanvasGroup != null) evoCrestCanvasGroup.alpha = Mathf.Lerp(1f, 0f, ease);
                if (tokRt != null) tokRt.anchoredPosition = origPos + new Vector2(Mathf.Lerp(0f, shiftX, ease), 4f * ease);
                yield return null;
            }

            // Phase 2: Hold vanished momentarily as attack whiffs through empty air (0.15s)
            yield return new WaitForSecondsRealtime(0.15f);

            // Phase 3: Snap smoothly back into place & full visibility (0.16s)
            t = 0f;
            const float returnDur = 0.16f;
            float targetA = isStealthVisualActive ? 0.59f : 1f;
            while (t < returnDur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / returnDur);
                float ease = 1f - (1f - u) * (1f - u);
                if (tokenCanvasGroup != null) tokenCanvasGroup.alpha = Mathf.Lerp(0.08f, targetA, ease);
                if (auraCg != null) auraCg.alpha = Mathf.Lerp(0f, 1f, ease);
                if (hadEvoAura && evoCrestCanvasGroup != null) evoCrestCanvasGroup.alpha = Mathf.Lerp(0f, 1f, ease);
                if (tokRt != null) tokRt.anchoredPosition = origPos + new Vector2(Mathf.Lerp(shiftX, 0f, ease), 4f * (1f - ease));
                yield return null;
            }

            if (tokenCanvasGroup != null && !isFlightHidden) tokenCanvasGroup.alpha = targetA;
            if (auraCg != null) auraCg.alpha = 1f;
            if (hadEvoAura && evoCrestCanvasGroup != null) evoCrestCanvasGroup.alpha = 1f;
            if (tokRt != null) tokRt.anchoredPosition = origPos;
            isDodgeVanishing = false;
            dodgeVanishCo = null;
        }

        private void EnsureEvasionWindCreated()
        {
            if (evasionWindRoot != null) return;

            evasionWindRoot = new GameObject("EvasionWhiteWindVFX");
            evasionWindRoot.transform.SetParent(transform, false);
            var rootRt = evasionWindRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = Vector2.zero;
            rootRt.sizeDelta = new Vector2(180f, 214f);
            evasionCanvasGroup = evasionWindRoot.AddComponent<CanvasGroup>();
            evasionCanvasGroup.blocksRaycasts = false;
            evasionCanvasGroup.interactable = false;

            var pObj = new GameObject("WhiteWindParticles");
            pObj.transform.SetParent(evasionWindRoot.transform, false);
            var pRt = pObj.AddComponent<RectTransform>();
            pRt.anchorMin = new Vector2(0.5f, 0.5f);
            pRt.anchorMax = new Vector2(0.5f, 0.5f);
            pRt.anchoredPosition = Vector2.zero;
            pRt.sizeDelta = new Vector2(180f, 214f);
            evasionParticleVfx = pObj.AddComponent<CardStatusParticleVFX>();
            evasionParticleVfx.Configure(CardStatusParticleVFX.EffectKind.Evasion);

            evasionWindRoot.SetActive(false);
        }

        private void EnsureRootVinesCreated()
        {
            if (rootVinesRoot != null) return;

            if (s_rootVinesTex == null)
                s_rootVinesTex = Resources.Load<Texture2D>("StatusVFX/vfx_root_bottom_vines");

            // Anchor cleanly across ONLY the bottom horizontal edge of fieldCardToken (zero clash with Reflect!)
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            rootVinesRoot = new GameObject("RootBottomVinesVFX");
            rootVinesRoot.transform.SetParent(parentTf, false);
            rootVinesRect = rootVinesRoot.AddComponent<RectTransform>();
            rootVinesRect.anchorMin = new Vector2(0f, 0f);
            rootVinesRect.anchorMax = new Vector2(1f, 0f);
            rootVinesRect.pivot = new Vector2(0.5f, 0.5f);
            rootVinesRect.offsetMin = new Vector2(-2f, 0f);
            rootVinesRect.offsetMax = new Vector2(2f, 0f);
            rootVinesRect.anchoredPosition = new Vector2(0f, 2f);
            rootVinesRect.sizeDelta = new Vector2(4f, 28f);

            rootVinesImage = rootVinesRoot.AddComponent<RawImage>();
            rootVinesImage.texture = s_rootVinesTex;
            rootVinesImage.color = Color.white;
            rootVinesImage.raycastTarget = false;

            rootVinesRoot.SetActive(false);
        }

        private void EnsureReflectThornsCreated()
        {
            if (reflectThornsRoot != null) return;

            if (s_reflectThornsTex == null)
                s_reflectThornsTex = Resources.Load<Texture2D>("StatusVFX/vfx_reflect_thorns_frame");

            // Parent directly inside fieldCardToken with calibrated outward overhang so the vine body locks
            // onto the exact card border while the razor thorn tips protrude cleanly outside the frame!
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            reflectThornsRoot = new GameObject("ReflectThornsFrameVFX");
            reflectThornsRoot.transform.SetParent(parentTf, false);
            reflectThornsRect = reflectThornsRoot.AddComponent<RectTransform>();
            reflectThornsRect.anchorMin = Vector2.zero;
            reflectThornsRect.anchorMax = Vector2.one;
            reflectThornsRect.offsetMin = new Vector2(-9f, -10f);
            reflectThornsRect.offsetMax = new Vector2(9f, 10f);

            reflectThornsImage = reflectThornsRoot.AddComponent<RawImage>();
            reflectThornsImage.texture = s_reflectThornsTex;
            reflectThornsImage.color = Color.white;
            reflectThornsImage.raycastTarget = false;

            reflectThornsRoot.SetActive(false);
        }

        private void EnsureFreezeOverlayCreated()
        {
            if (freezeOverlayRoot != null) return;

            if (s_freezeIceOverlayTex == null)
                s_freezeIceOverlayTex = Resources.Load<Texture2D>("StatusVFX/vfx_freeze_ice_overlay");

            // Parent directly inside fieldCardToken so it fits the exact pixel dimensions of the card with zero overhang!
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            freezeOverlayRoot = new GameObject("FreezeGlassOverlayVFX");
            freezeOverlayRoot.transform.SetParent(parentTf, false);
            freezeOverlayRect = freezeOverlayRoot.AddComponent<RectTransform>();
            freezeOverlayRect.anchorMin = Vector2.zero;
            freezeOverlayRect.anchorMax = Vector2.one;
            freezeOverlayRect.offsetMin = Vector2.zero;
            freezeOverlayRect.offsetMax = Vector2.zero;

            // Static sleek frosted-glass glaze with crisp hairline ice cracks
            freezeIceFrameImage = freezeOverlayRoot.AddComponent<RawImage>();
            freezeIceFrameImage.texture = s_freezeIceOverlayTex;
            freezeIceFrameImage.color = new Color(0.92f, 0.98f, 1.0f, 0.92f);
            freezeIceFrameImage.raycastTarget = false;

            freezeOverlayRoot.SetActive(false);
        }

        private void EnsureStealthOverlayCreated()
        {
            if (stealthOverlayRoot != null) return;

            stealthOverlayRoot = new GameObject("StealthFogOverlayVFX");
            stealthOverlayRoot.transform.SetParent(transform, false);
            var rootRt = stealthOverlayRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = Vector2.zero;
            rootRt.sizeDelta = new Vector2(160f, 206f);
            stealthOverlayCanvasGroup = stealthOverlayRoot.AddComponent<CanvasGroup>();
            stealthOverlayCanvasGroup.blocksRaycasts = false;
            stealthOverlayCanvasGroup.interactable = false;

            // Real-time living dark smoky shadow fog ribbons drifting across the phasing card
            var pObj = new GameObject("StealthFogParticles");
            pObj.transform.SetParent(stealthOverlayRoot.transform, false);
            var pRt = pObj.AddComponent<RectTransform>();
            pRt.anchorMin = new Vector2(0.5f, 0.5f);
            pRt.anchorMax = new Vector2(0.5f, 0.5f);
            pRt.anchoredPosition = Vector2.zero;
            pRt.sizeDelta = new Vector2(160f, 206f);
            stealthParticleVfx = pObj.AddComponent<CardStatusParticleVFX>();
            stealthParticleVfx.Configure(CardStatusParticleVFX.EffectKind.Stealth);

            stealthOverlayRoot.SetActive(false);
        }

        private ParticleStatusVfxSlot CreateParticleStatusSlot(
            string goName, CardStatusParticleVFX.EffectKind kind,
            Color rimColor, Color textColor, Color outlineColor)
        {
            var rootObj = new GameObject(goName);
            rootObj.transform.SetParent(transform, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = new Vector2(0f, 104f);
            rootRt.sizeDelta = new Vector2(36f, 42f);
            var cg = rootObj.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;

            var glowObj = new GameObject("RimGlow");
            glowObj.transform.SetParent(rootObj.transform, false);
            var glowRt = glowObj.AddComponent<RectTransform>();
            glowRt.anchorMin = new Vector2(0.5f, 0.5f);
            glowRt.anchorMax = new Vector2(0.5f, 0.5f);
            glowRt.anchoredPosition = new Vector2(0f, -10f);
            glowRt.sizeDelta = new Vector2(26f, 11f);
            var glowImg = glowObj.AddComponent<Image>();
            glowImg.sprite = GetOrCreateOrbHaloSprite();
            glowImg.color = rimColor;
            glowImg.raycastTarget = false;

            var pObj = new GameObject("Particles");
            pObj.transform.SetParent(rootObj.transform, false);
            var pRt = pObj.AddComponent<RectTransform>();
            pRt.anchorMin = new Vector2(0.5f, 0.5f);
            pRt.anchorMax = new Vector2(0.5f, 0.5f);
            pRt.anchoredPosition = Vector2.zero;
            pRt.sizeDelta = new Vector2(44f, 52f);
            pRt.localScale = new Vector3(0.84f, 0.84f, 1f);
            var pvfx = pObj.AddComponent<CardStatusParticleVFX>();
            pvfx.Configure(kind);

            var txt = GameBootstrapper.CreateText(rootObj.transform, "Value", "", 8,
                textColor, TextAnchor.MiddleCenter, new Vector2(0f, -11f), new Vector2(32f, 14f));
            txt.fontStyle = FontStyle.Bold;
            txt.raycastTarget = false;
            var outline = txt.gameObject.AddComponent<Outline>();
            outline.effectColor = outlineColor;
            outline.effectDistance = new Vector2(1.0f, -1.0f);
            GameBootstrapper.AddTextShadow(txt);

            rootObj.SetActive(false);
            return new ParticleStatusVfxSlot
            {
                root = rootObj,
                rect = rootRt,
                particleRect = pRt,
                canvasGroup = cg,
                particleVfx = pvfx,
                rimGlowImage = glowImg,
                labelText = txt,
                rimGlowBaseColor = rimColor,
                logicalActive = false,
                transitionCo = null
            };
        }

        private void SetParticleSlotActive(ref ParticleStatusVfxSlot slot, bool active, string label, bool animate, System.Action ensureFn)
        {
            bool wasActive = slot.logicalActive;
            if (active)
            {
                ensureFn();
                if (slot.labelText != null) slot.labelText.text = label;
                slot.logicalActive = true;
                if (!wasActive)
                {
                    if (slot.transitionCo != null) StopCoroutine(slot.transitionCo);
                    slot.root.SetActive(true);
                    slot.root.transform.SetAsLastSibling();
                    if (animate && isActiveAndEnabled)
                    {
                        slot.transitionCo = StartCoroutine(AnimateParticleSlotTransition(slot.root, slot.particleRect, slot.canvasGroup, true));
                    }
                    else
                    {
                        if (slot.canvasGroup != null) slot.canvasGroup.alpha = 1f;
                        if (slot.particleRect != null) slot.particleRect.localScale = new Vector3(0.84f, 0.84f, 1f);
                    }
                }
                else
                {
                    slot.root.transform.SetAsLastSibling();
                }
            }
            else if (wasActive)
            {
                slot.logicalActive = false;
                if (slot.transitionCo != null) StopCoroutine(slot.transitionCo);
                if (slot.root != null)
                {
                    if (animate && isActiveAndEnabled && slot.root.activeInHierarchy)
                        slot.transitionCo = StartCoroutine(AnimateParticleSlotTransition(slot.root, slot.particleRect, slot.canvasGroup, false));
                    else
                        slot.root.SetActive(false);
                }
            }
        }

        private PaintedTopEmblemSlot CreatePaintedTopEmblemSlot(
            string goName, Texture2D iconTex, Vector2 iconSize,
            Color rimColor, Color textColor, Color outlineColor)
        {
            var rootObj = new GameObject(goName);
            rootObj.transform.SetParent(transform, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = new Vector2(0f, 103f);
            rootRt.sizeDelta = new Vector2(34f, 40f);
            var cg = rootObj.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;

            var glowObj = new GameObject("RimGlow");
            glowObj.transform.SetParent(rootObj.transform, false);
            var glowRt = glowObj.AddComponent<RectTransform>();
            glowRt.anchorMin = new Vector2(0.5f, 0.5f);
            glowRt.anchorMax = new Vector2(0.5f, 0.5f);
            glowRt.anchoredPosition = new Vector2(0f, -10f);
            glowRt.sizeDelta = new Vector2(26f, 11f);
            var glowImg = glowObj.AddComponent<Image>();
            glowImg.sprite = GetOrCreateOrbHaloSprite();
            glowImg.color = rimColor;
            glowImg.raycastTarget = false;

            var iconObj = new GameObject("Icon");
            iconObj.transform.SetParent(rootObj.transform, false);
            var iconRt = iconObj.AddComponent<RectTransform>();
            iconRt.anchorMin = new Vector2(0.5f, 0.5f);
            iconRt.anchorMax = new Vector2(0.5f, 0.5f);
            iconRt.anchoredPosition = new Vector2(0f, 3f);
            iconRt.sizeDelta = iconSize;
            var rawImg = iconObj.AddComponent<RawImage>();
            rawImg.texture = iconTex;
            rawImg.color = Color.white;
            rawImg.raycastTarget = false;

            var txt = GameBootstrapper.CreateText(rootObj.transform, "Value", "", 8,
                textColor, TextAnchor.MiddleCenter, new Vector2(0f, -11f), new Vector2(32f, 14f));
            txt.fontStyle = FontStyle.Bold;
            txt.raycastTarget = false;
            var outline = txt.gameObject.AddComponent<Outline>();
            outline.effectColor = outlineColor;
            outline.effectDistance = new Vector2(1.0f, -1.0f);
            GameBootstrapper.AddTextShadow(txt);

            rootObj.SetActive(false);
            return new PaintedTopEmblemSlot
            {
                root = rootObj,
                rect = rootRt,
                iconRect = iconRt,
                canvasGroup = cg,
                iconImage = rawImg,
                rimGlowImage = glowImg,
                labelText = txt,
                rimGlowBaseColor = rimColor,
                logicalActive = false,
                transitionCo = null
            };
        }

        private void EnsureCurseTopSlot()
        {
            if (curseTopSlot.root != null) return;
            if (s_curseVortexTex == null)
                s_curseVortexTex = Resources.Load<Texture2D>("StatusVFX/vfx_curse_vortex");
            curseTopSlot = CreatePaintedTopEmblemSlot(
                "ShiftingCurseVFX", s_curseVortexTex, new Vector2(28f, 28f),
                new Color(0.76f, 0.22f, 0.88f, 0.44f),
                new Color(1.0f, 0.88f, 1.0f, 1f),
                new Color(0.22f, 0.02f, 0.28f, 0.98f));
        }

        private void EnsureSilenceTopSlot()
        {
            if (silenceTopSlot.root != null) return;
            if (s_silenceSealTex == null)
                s_silenceSealTex = Resources.Load<Texture2D>("StatusVFX/vfx_silence_seal");
            silenceTopSlot = CreatePaintedTopEmblemSlot(
                "SilenceSealVFX", s_silenceSealTex, new Vector2(30f, 30f),
                new Color(0.56f, 0.84f, 1.00f, 0.36f),
                new Color(0.92f, 0.97f, 1.00f, 1f),
                new Color(0.06f, 0.14f, 0.24f, 0.98f));
        }

        private void SetPaintedTopSlotActive(ref PaintedTopEmblemSlot slot, bool active, string label, bool animate, System.Action ensureFn)
        {
            bool wasActive = slot.logicalActive;
            if (active)
            {
                ensureFn();
                if (slot.labelText != null) slot.labelText.text = label;
                slot.logicalActive = true;
                if (!wasActive)
                {
                    if (slot.transitionCo != null) StopCoroutine(slot.transitionCo);
                    slot.root.SetActive(true);
                    slot.root.transform.SetAsLastSibling();
                    if (animate && isActiveAndEnabled)
                    {
                        slot.transitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                            slot.root, slot.canvasGroup, slot.iconRect, true, 0.22f, 0.22f, null));
                    }
                    else
                    {
                        if (slot.canvasGroup != null) slot.canvasGroup.alpha = 1f;
                        if (slot.iconRect != null) slot.iconRect.localScale = Vector3.one;
                    }
                }
                else
                {
                    slot.root.transform.SetAsLastSibling();
                }
            }
            else if (wasActive)
            {
                slot.logicalActive = false;
                if (slot.transitionCo != null) StopCoroutine(slot.transitionCo);
                if (slot.root != null)
                {
                    if (animate && isActiveAndEnabled && slot.root.activeInHierarchy)
                        slot.transitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                            slot.root, slot.canvasGroup, slot.iconRect, false, 0.22f, 0.22f, null));
                    else
                        slot.root.SetActive(false);
                }
            }
        }

        private void EnsureBurnParticleSlot()
        {
            if (burnParticleSlot.root != null) return;
            burnParticleSlot = CreateParticleStatusSlot(
                "BurnParticleVFX", CardStatusParticleVFX.EffectKind.Burn,
                new Color(1.0f, 0.42f, 0.08f, 0.44f),
                new Color(1.0f, 0.96f, 0.82f, 1f),
                new Color(0.26f, 0.03f, 0.0f, 0.98f));
        }

        private void EnsurePoisonParticleSlot()
        {
            if (poisonParticleSlot.root != null) return;
            poisonParticleSlot = CreateParticleStatusSlot(
                "PoisonParticleVFX", CardStatusParticleVFX.EffectKind.Poison,
                new Color(0.20f, 0.95f, 0.30f, 0.40f),
                new Color(0.88f, 1.0f, 0.84f, 1f),
                new Color(0.02f, 0.22f, 0.05f, 0.98f));
        }

        private void EnsureBleedParticleSlot()
        {
            if (bleedParticleSlot.root != null) return;
            bleedParticleSlot = CreateParticleStatusSlot(
                "BleedParticleVFX", CardStatusParticleVFX.EffectKind.Bleed,
                new Color(0.86f, 0.06f, 0.14f, 0.42f),
                new Color(1.0f, 0.88f, 0.90f, 1f),
                new Color(0.26f, 0.01f, 0.04f, 0.98f));
        }

        private void EnsureContagionParticleSlot()
        {
            if (contagionParticleSlot.root != null) return;
            contagionParticleSlot = CreateParticleStatusSlot(
                "ContagionParticleVFX", CardStatusParticleVFX.EffectKind.Contagion,
                new Color(0.68f, 0.88f, 0.14f, 0.40f),
                new Color(0.96f, 1.0f, 0.78f, 1f),
                new Color(0.14f, 0.18f, 0.02f, 0.98f));
        }

        public void UpdateStatusOrbs(MonsterInstance instance)
        {
            if (instance == null || !instance.IsAlive || isFlightHidden)
            {
                activeStatusOrbCount = 0;
                if (statusOrbsRoot != null) statusOrbsRoot.SetActive(false);
                HideAllGraphicStatusVfx();
                return;
            }

            var specs = new System.Collections.Generic.List<(Color core, Color halo, string text)>(12);
            bool hasBurn = instance.burnDmg > 0;
            bool hasPoison = instance.poisonDmg > 0;
            bool hasBleed = instance.bleedDmg > 0;
            bool hasContagion = instance.contagionTurns > 0;
            bool hasFreeze = instance.frozenTurns > 0;
            bool hasRoot = instance.rootedTurns > 0 || instance.IsLocked;
            bool hasSilence = instance.silencedTurns > 0;
            bool hasShiftingCurse = instance.shiftingCurseDmg > 0;
            bool hasWeaken = instance.weakenedTurns > 0 || instance.weakenedAtkFlat > 0;
            bool hasVulnerable = instance.vulnerableTurns > 0;
            bool hasDisarm = instance.disarmTurns > 0;
            bool hasSkillLock = instance.skillLockedTurns > 0;
            if (instance.deathProphecyTurns > 0)
                specs.Add((new Color(0.18f, 0.12f, 0.24f, 1f), new Color(0.88f, 0.30f, 0.95f, 0.95f), $"D:{instance.deathProphecyTurns}T"));
            if (instance.sharedPainTurns > 0)
                specs.Add((new Color(0.55f, 0.18f, 0.18f, 1f), new Color(0.95f, 0.42f, 0.42f, 0.90f), "PAIN"));
            if (instance.fateLinkSlot >= 0)
                specs.Add((new Color(0.28f, 0.14f, 0.32f, 1f), new Color(0.95f, 0.52f, 0.88f, 0.92f), "LINK"));

            bool animateChanges = (lastStatusVfxUnit == instance) && isActiveAndEnabled;
            lastStatusVfxUnit = instance;

            // Full-Card Frozen Glass Overlay with smooth Crystallize / Thaw transition
            bool prevFreeze = isFreezeVisualActive;
            isFreezeVisualActive = hasFreeze;
            if (hasFreeze != prevFreeze)
            {
                if (hasFreeze) EnsureFreezeOverlayCreated();
                if (freezeTransitionCo != null) StopCoroutine(freezeTransitionCo);
                if (animateChanges)
                {
                    freezeTransitionCo = StartCoroutine(AnimateFreezeTransition(hasFreeze, instance.IsSpy));
                }
                else
                {
                    isFreezeTransitioning = false;
                    if (freezeOverlayRoot != null)
                    {
                        freezeOverlayRoot.SetActive(hasFreeze);
                        if (hasFreeze) freezeOverlayRoot.transform.SetAsLastSibling();
                    }
                    if (freezeIceFrameImage != null && hasFreeze)
                        freezeIceFrameImage.color = new Color(0.88f, 0.96f, 1.0f, 0.94f);
                    if (tokenArtImage != null && !instance.IsSpy)
                        tokenArtImage.color = hasFreeze ? new Color(0.58f, 0.84f, 1.0f, 1f) : Color.white;
                }
            }
            else if (hasFreeze && freezeOverlayRoot != null)
            {
                if (!freezeOverlayRoot.activeSelf) freezeOverlayRoot.SetActive(true);
                freezeOverlayRoot.transform.SetAsLastSibling();
                if (!isFreezeTransitioning && tokenArtImage != null && !instance.IsSpy)
                    tokenArtImage.color = new Color(0.58f, 0.84f, 1.0f, 1f);
            }
            else if (!hasFreeze && !isFreezeTransitioning && tokenArtImage != null && !instance.IsSpy)
            {
                tokenArtImage.color = Color.white;
            }

            // Bottom-Edge Horizontal Gnarled Roots Clamp for Root / Lock (#13)
            bool prevRoot = isRootVisualActive;
            isRootVisualActive = hasRoot;
            if (hasRoot != prevRoot)
            {
                if (hasRoot) EnsureRootVinesCreated();
                if (rootTransitionCo != null) StopCoroutine(rootTransitionCo);
                if (animateChanges)
                {
                    rootTransitionCo = StartCoroutine(AnimateRootTransition(hasRoot));
                }
                else
                {
                    if (rootVinesRoot != null)
                    {
                        rootVinesRoot.SetActive(hasRoot);
                        if (hasRoot) rootVinesRoot.transform.SetAsLastSibling();
                    }
                    if (rootVinesRect != null)
                    {
                        var pos = rootVinesRect.anchoredPosition;
                        pos.y = 3f;
                        rootVinesRect.anchoredPosition = pos;
                        rootVinesRect.localScale = Vector3.one;
                    }
                    if (rootVinesImage != null) rootVinesImage.color = Color.white;
                }
            }
            else if (hasRoot && rootVinesRoot != null)
            {
                if (!rootVinesRoot.activeSelf) rootVinesRoot.SetActive(true);
                rootVinesRoot.transform.SetAsLastSibling();
            }

            // Render all top-row graphic status effects with smooth Enter/Exit fades
            SetParticleSlotActive(ref burnParticleSlot, hasBurn, $"-{instance.burnDmg}", animateChanges, EnsureBurnParticleSlot);
            SetParticleSlotActive(ref poisonParticleSlot, hasPoison, $"-{instance.poisonDmg}", animateChanges, EnsurePoisonParticleSlot);
            SetParticleSlotActive(ref bleedParticleSlot, hasBleed, $"-{instance.bleedDmg}", animateChanges, EnsureBleedParticleSlot);
            SetParticleSlotActive(ref contagionParticleSlot, hasContagion, $"C:{instance.contagionTurns}T", animateChanges, EnsureContagionParticleSlot);
            SetPaintedTopSlotActive(ref curseTopSlot, hasShiftingCurse, $"-{instance.shiftingCurseDmg}", animateChanges, EnsureCurseTopSlot);
            SetPaintedTopSlotActive(ref silenceTopSlot, hasSilence, $"{instance.silencedTurns}T", animateChanges, EnsureSilenceTopSlot);

            // Weaken (#14): Animated Downward Arcane Arrow above Bottom-Left ATK socket
            bool prevWeaken = isWeakenVisualActive;
            isWeakenVisualActive = hasWeaken;
            if (hasWeaken != prevWeaken)
            {
                if (hasWeaken) EnsureWeakenArrowCreated();
                if (weakenTransitionCo != null) StopCoroutine(weakenTransitionCo);
                if (animateChanges && weakenArrowRoot != null)
                {
                    weakenTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        weakenArrowRoot, weakenCanvasGroup, weakenArrowRect, hasWeaken, 0.25f, 0.20f, () => weakenTransitionCo = null));
                }
                else
                {
                    if (weakenArrowRoot != null)
                    {
                        weakenArrowRoot.SetActive(hasWeaken);
                        if (hasWeaken) weakenArrowRoot.transform.SetAsLastSibling();
                    }
                    if (weakenCanvasGroup != null) weakenCanvasGroup.alpha = hasWeaken ? 1f : 0f;
                    if (weakenArrowRect != null) weakenArrowRect.localScale = Vector3.one;
                }
            }
            else if (hasWeaken && weakenArrowRoot != null)
            {
                if (!weakenArrowRoot.activeSelf) weakenArrowRoot.SetActive(true);
                weakenArrowRoot.transform.SetAsLastSibling();
            }

            // Vulnerable (#15): Animated Cracked Iron Shield above Bottom-Right DEF socket
            bool prevVulnerable = isVulnerableVisualActive;
            isVulnerableVisualActive = hasVulnerable;
            if (hasVulnerable != prevVulnerable)
            {
                if (hasVulnerable) EnsureVulnerableShieldCreated();
                if (vulnerableTransitionCo != null) StopCoroutine(vulnerableTransitionCo);
                if (animateChanges && vulnerableShieldRoot != null)
                {
                    vulnerableTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        vulnerableShieldRoot, vulnerableCanvasGroup, vulnerableShieldRect, hasVulnerable, 0.25f, 0.20f, () => vulnerableTransitionCo = null));
                }
                else
                {
                    if (vulnerableShieldRoot != null)
                    {
                        vulnerableShieldRoot.SetActive(hasVulnerable);
                        if (hasVulnerable) vulnerableShieldRoot.transform.SetAsLastSibling();
                    }
                    if (vulnerableCanvasGroup != null) vulnerableCanvasGroup.alpha = hasVulnerable ? 1f : 0f;
                    if (vulnerableShieldRect != null) vulnerableShieldRect.localScale = Vector3.one;
                }
            }
            else if (hasVulnerable && vulnerableShieldRoot != null)
            {
                if (!vulnerableShieldRoot.activeSelf) vulnerableShieldRoot.SetActive(true);
                vulnerableShieldRoot.transform.SetAsLastSibling();
            }

            // Disarm (#11): Painted Broken Sword right over Bottom-Left ATK socket (hides ATK number cleanly)
            if (tokenAtkText != null) tokenAtkText.enabled = !hasDisarm;
            bool prevDisarm = isDisarmVisualActive;
            isDisarmVisualActive = hasDisarm;
            if (hasDisarm != prevDisarm)
            {
                if (hasDisarm) EnsureDisarmSwordCreated();
                if (disarmTransitionCo != null) StopCoroutine(disarmTransitionCo);
                if (animateChanges && disarmSwordRoot != null)
                {
                    disarmTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        disarmSwordRoot, disarmCanvasGroup, disarmSwordRect, hasDisarm, 0.24f, 0.20f, () => disarmTransitionCo = null));
                }
                else
                {
                    if (disarmSwordRoot != null)
                    {
                        disarmSwordRoot.SetActive(hasDisarm);
                        if (hasDisarm) disarmSwordRoot.transform.SetAsLastSibling();
                    }
                    if (disarmCanvasGroup != null) disarmCanvasGroup.alpha = hasDisarm ? 1f : 0f;
                    if (disarmSwordRect != null) disarmSwordRect.localScale = Vector3.one;
                }
            }
            else if (hasDisarm && disarmSwordRoot != null)
            {
                if (!disarmSwordRoot.activeSelf) disarmSwordRoot.SetActive(true);
                disarmSwordRoot.transform.SetAsLastSibling();
            }

            // Skill Lock (#12): Two small chained padlocks directly on top of Skill 1/2 & Stance A/B gems (or Enemy Eye)
            bool prevSkillLock = isSkillLockVisualActive;
            isSkillLockVisualActive = hasSkillLock;
            bool showLock1 = hasSkillLock && abilitySigilObj != null && abilitySigilObj.activeSelf;
            bool showLock2 = hasSkillLock && abilitySigil2Obj != null && abilitySigil2Obj.activeSelf;
            bool showLockEye = hasSkillLock && hiddenStanceCrestObj != null && hiddenStanceCrestObj.activeSelf;

            if (showLock1) EnsureMiniSkillLockOverlay(abilitySigilObj.transform, ref sigil1LockObj, ref sigil1LockCg, "Skill1LockPadlock", 30f);
            if (showLock2) EnsureMiniSkillLockOverlay(abilitySigil2Obj.transform, ref sigil2LockObj, ref sigil2LockCg, "Skill2LockPadlock", 30f);
            if (showLockEye) EnsureMiniSkillLockOverlay(hiddenStanceCrestObj.transform, ref hiddenEyeLockObj, ref hiddenEyeLockCg, "HiddenEyeLockPadlock", 34f);

            if (hasSkillLock != prevSkillLock)
            {
                if (sigil1LockCo != null) StopCoroutine(sigil1LockCo);
                if (sigil2LockCo != null) StopCoroutine(sigil2LockCo);
                if (hiddenEyeLockCo != null) StopCoroutine(hiddenEyeLockCo);

                if (animateChanges)
                {
                    if (sigil1LockObj != null)
                        sigil1LockCo = StartCoroutine(AnimateSimpleCanvasGroupFade(sigil1LockObj, sigil1LockCg, sigil1LockObj.GetComponent<RectTransform>(), showLock1, 0.24f, 0.18f, () => sigil1LockCo = null));
                    if (sigil2LockObj != null)
                        sigil2LockCo = StartCoroutine(AnimateSimpleCanvasGroupFade(sigil2LockObj, sigil2LockCg, sigil2LockObj.GetComponent<RectTransform>(), showLock2, 0.24f, 0.18f, () => sigil2LockCo = null));
                    if (hiddenEyeLockObj != null)
                        hiddenEyeLockCo = StartCoroutine(AnimateSimpleCanvasGroupFade(hiddenEyeLockObj, hiddenEyeLockCg, hiddenEyeLockObj.GetComponent<RectTransform>(), showLockEye, 0.24f, 0.18f, () => hiddenEyeLockCo = null));
                }
                else
                {
                    if (sigil1LockObj != null) { sigil1LockObj.SetActive(showLock1); if (sigil1LockCg != null) sigil1LockCg.alpha = showLock1 ? 1f : 0f; }
                    if (sigil2LockObj != null) { sigil2LockObj.SetActive(showLock2); if (sigil2LockCg != null) sigil2LockCg.alpha = showLock2 ? 1f : 0f; }
                    if (hiddenEyeLockObj != null) { hiddenEyeLockObj.SetActive(showLockEye); if (hiddenEyeLockCg != null) hiddenEyeLockCg.alpha = showLockEye ? 1f : 0f; }
                }
            }
            else if (hasSkillLock)
            {
                if (sigil1LockObj != null) { sigil1LockObj.SetActive(showLock1); if (showLock1) sigil1LockObj.transform.SetAsLastSibling(); }
                if (sigil2LockObj != null) { sigil2LockObj.SetActive(showLock2); if (showLock2) sigil2LockObj.transform.SetAsLastSibling(); }
                if (hiddenEyeLockObj != null) { hiddenEyeLockObj.SetActive(showLockEye); if (showLockEye) hiddenEyeLockObj.transform.SetAsLastSibling(); }
            }

            // Gently dim gems under the Skill Lock padlocks so the padlocks read crystal clear on top
            if (hasSkillLock)
            {
                if (sigilSwordsImage != null) sigilSwordsImage.color = new Color(0.55f, 0.55f, 0.62f, 1.0f);
                if (sigil2SwordsImage != null) sigil2SwordsImage.color = new Color(0.55f, 0.55f, 0.62f, 1.0f);
                if (sigilFlashImage != null) sigilFlashImage.enabled = false;
                if (sigil2FlashImage != null) sigil2FlashImage.enabled = false;
            }

            var activeGraphicRects = new System.Collections.Generic.List<RectTransform>(6);
            if (burnParticleSlot.logicalActive && burnParticleSlot.rect != null) activeGraphicRects.Add(burnParticleSlot.rect);
            if (poisonParticleSlot.logicalActive && poisonParticleSlot.rect != null) activeGraphicRects.Add(poisonParticleSlot.rect);
            if (bleedParticleSlot.logicalActive && bleedParticleSlot.rect != null) activeGraphicRects.Add(bleedParticleSlot.rect);
            if (contagionParticleSlot.logicalActive && contagionParticleSlot.rect != null) activeGraphicRects.Add(contagionParticleSlot.rect);
            if (curseTopSlot.logicalActive && curseTopSlot.rect != null) activeGraphicRects.Add(curseTopSlot.rect);
            if (silenceTopSlot.logicalActive && silenceTopSlot.rect != null) activeGraphicRects.Add(silenceTopSlot.rect);

            int gCount = activeGraphicRects.Count;
            if (gCount > 0)
            {
                float gSpacing = gCount <= 3 ? 30f : (gCount == 4 ? 27f : 24f);
                float gStartX = -((gCount - 1) * gSpacing) * 0.5f;
                if (specs.Count > 0) gStartX -= 16f;
                for (int gi = 0; gi < gCount; gi++)
                {
                    if (activeGraphicRects[gi] != null)
                        activeGraphicRects[gi].anchoredPosition = new Vector2(gStartX + gi * gSpacing, 103f);
                }
            }

            // Programmatic colored top status orbs disabled globally (all effects use painted graphic VFX)
            activeStatusOrbCount = 0;
            if (statusOrbsRoot != null) statusOrbsRoot.SetActive(false);
            return;
#pragma warning disable CS0162
            if (specs.Count == 0)
            {
                activeStatusOrbCount = 0;
                if (statusOrbsRoot != null) statusOrbsRoot.SetActive(false);
                return;
            }

            EnsureStatusOrbsCreated();
            int count = Mathf.Min(specs.Count, statusOrbPool.Length);
            activeStatusOrbCount = count;
            float spacing = count <= 4 ? 24f : 22f;
            float startX = -((count - 1) * spacing) * 0.5f;

            for (int i = 0; i < statusOrbPool.Length; i++)
            {
                var orb = statusOrbPool[i];
                if (orb.root == null) continue;
                if (i < count)
                {
                    var spec = specs[i];
                    orb.basePos = new Vector2(startX + i * spacing, 0f);
                    orb.rect.anchoredPosition = orb.basePos;
                    if (orb.coreImg != null) orb.coreImg.color = spec.core;
                    if (orb.haloImg != null) orb.haloImg.color = spec.halo;
                    orb.haloColor = spec.halo;
                    if (orb.valueText != null) orb.valueText.text = spec.text;
                    statusOrbPool[i] = orb;
                    orb.root.SetActive(true);
                }
                else
                {
                    orb.root.SetActive(false);
                }
            }

            statusOrbsRoot.SetActive(true);
            statusOrbsRoot.transform.SetAsLastSibling();
        }

        private static Sprite GetOrCreateFootprintSprite()
        {
            if (s_footprintSprite != null) return s_footprintSprite;
            const int w = 24, h = 24;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            tex.wrapMode = TextureWrapMode.Clamp;

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    float nx = (x - 11.5f) / 11.5f; // -1..1
                    float ny = (y - 11.5f) / 11.5f; // -1..1
                    // Forefoot oval centered around (0, +0.32), wider; Heel oval around (0, -0.45), narrower
                    float foreDist = (nx * nx) / (0.48f * 0.48f) + ((ny - 0.30f) * (ny - 0.30f)) / (0.44f * 0.44f);
                    float heelDist = (nx * nx) / (0.36f * 0.36f) + ((ny + 0.50f) * (ny + 0.50f)) / (0.30f * 0.30f);
                    // Small gap at ny = -0.14 separates sole and heel clearly like a real boot print!
                    bool inGap = ny > -0.22f && ny < -0.10f;
                    bool filled = !inGap && (foreDist <= 1.0f || heelDist <= 1.0f);
                    tex.SetPixel(x, y, filled ? Color.white : Color.clear);
                }
            }
            tex.Apply();
            s_footprintSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            return s_footprintSprite;
        }

        private void EnsureMarchingStepsCreated()
        {
            if (marchingStepsObj != null) return;

            if (s_marchingFootstepTex == null)
                s_marchingFootstepTex = Resources.Load<Texture2D>("StatusVFX/vfx_marching_footstep");

            // Anchor cleanly in the TOP-RIGHT corner of fieldCardToken — zero background box, pure translucent painted footsteps!
            Transform parentTf = fieldCardToken != null ? fieldCardToken.transform : transform;
            marchingStepsObj = new GameObject("MarchingFootstepsVFX");
            marchingStepsObj.transform.SetParent(parentTf, false);
            var rt = marchingStepsObj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(1f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.anchoredPosition = new Vector2(-21f, -24f);
            rt.sizeDelta = new Vector2(30f, 30f);
            marchingCanvasGroup = marchingStepsObj.AddComponent<CanvasGroup>();
            marchingCanvasGroup.blocksRaycasts = false;
            marchingCanvasGroup.interactable = false;

            var lObj = new GameObject("LeftFoot");
            lObj.transform.SetParent(marchingStepsObj.transform, false);
            var lrt = lObj.AddComponent<RectTransform>();
            lrt.anchorMin = new Vector2(0.5f, 0.5f);
            lrt.anchorMax = new Vector2(0.5f, 0.5f);
            lrt.anchoredPosition = new Vector2(-7.5f, -3f);
            lrt.sizeDelta = new Vector2(15f, 23f);
            lrt.localRotation = Quaternion.Euler(0f, 0f, 8f);
            marchingLeftFootImg = lObj.AddComponent<RawImage>();
            marchingLeftFootImg.texture = s_marchingFootstepTex;
            marchingLeftFootImg.color = new Color(0.92f, 0.98f, 1f, 0.92f);
            marchingLeftFootImg.raycastTarget = false;
            var lSh = lObj.AddComponent<Shadow>();
            lSh.effectColor = new Color(0f, 0.04f, 0.10f, 0.80f);
            lSh.effectDistance = new Vector2(1.2f, -1.2f);

            var rObj = new GameObject("RightFoot");
            rObj.transform.SetParent(marchingStepsObj.transform, false);
            var rrt = rObj.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.anchoredPosition = new Vector2(7.5f, 3f);
            rrt.sizeDelta = new Vector2(15f, 23f);
            rrt.localScale = new Vector3(-1f, 1f, 1f); // Mirrored right boot
            rrt.localRotation = Quaternion.Euler(0f, 0f, -8f);
            marchingRightFootImg = rObj.AddComponent<RawImage>();
            marchingRightFootImg.texture = s_marchingFootstepTex;
            marchingRightFootImg.color = new Color(0.92f, 0.98f, 1f, 0.45f);
            marchingRightFootImg.raycastTarget = false;
            var rSh = rObj.AddComponent<Shadow>();
            rSh.effectColor = new Color(0f, 0.04f, 0.10f, 0.80f);
            rSh.effectDistance = new Vector2(1.2f, -1.2f);

            marchingStepsObj.SetActive(false);
        }

        private void EnsureTraitBadgesCreated()
        {
            if (traitBadgesRoot != null) return;

            traitBadgesRoot = new GameObject("TraitKeywordsBottomRow");
            traitBadgesRoot.transform.SetParent(transform, false);
            var rootRt = traitBadgesRoot.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.anchoredPosition = new Vector2(0f, -103f); // Cleanly 11px below bottom border (y=-92)
            rootRt.sizeDelta = new Vector2(156f, 36f);

            for (int i = 0; i < traitBadgePool.Length; i++)
            {
                var pillObj = GameBootstrapper.CreatePanel(
                    traitBadgesRoot.transform, $"TraitPill_{i}",
                    new Color(0.10f, 0.14f, 0.22f, 0.94f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    Vector2.zero, new Vector2(72f, 16f));
                var bgImg = pillObj.GetComponent<Image>();
                bgImg.raycastTarget = false;

                var outl = pillObj.AddComponent<Outline>();
                outl.effectColor = new Color(0.55f, 0.80f, 1f, 0.95f);
                outl.effectDistance = new Vector2(1f, 1f);

                var lbl = GameBootstrapper.CreateText(
                    pillObj.transform, "Lbl", "", 9, Color.white,
                    TextAnchor.MiddleCenter, Vector2.zero, new Vector2(68f, 15f));
                lbl.fontStyle = FontStyle.Bold;
                lbl.resizeTextForBestFit = true;
                lbl.resizeTextMinSize = 6;
                lbl.resizeTextMaxSize = 9;
                lbl.raycastTarget = false;
                GameBootstrapper.AddTextShadow(lbl);

                pillObj.SetActive(false);
                traitBadgePool[i] = new TraitBadgeSlot
                {
                    root = pillObj,
                    rect = pillObj.GetComponent<RectTransform>(),
                    bgImg = bgImg,
                    outline = outl,
                    labelText = lbl
                };
            }
            traitBadgesRoot.SetActive(false);
        }

        private static bool UnitHasAnyLastBreath(MonsterInstance m)
        {
            if (m == null || m.data == null) return false;
            var mops = V2CardMechanicsEngine.GetMonsterOps(m.data);
            if (mops != null && mops.passives != null)
            {
                for (int i = 0; i < mops.passives.Count; i++)
                {
                    var p = mops.passives[i];
                    if (p != null && !string.IsNullOrEmpty(p.kind) && p.kind.StartsWith("lb_", StringComparison.OrdinalIgnoreCase))
                        return true;
                }
            }
            return m.HasPassiveSubstr("Last Breath") != null;
        }

        public void UpdateTraitBadges(MonsterInstance instance)
        {
            if (instance == null || !instance.IsAlive || isFlightHidden)
            {
                isMarchingActive = false;
                if (marchingStepsObj != null) marchingStepsObj.SetActive(false);
                if (traitBadgesRoot != null) traitBadgesRoot.SetActive(false);
                return;
            }

            var gm = GameManager.Instance;
            var slotOwner = gm != null ? (isPlayerSide ? gm.humanPlayer : gm.aiPlayer) : null;
            bool notSilenced = instance.silencedTurns <= 0;

            // 1. Animated Footsteps when monster was just summoned this turn and hasn't joined combat yet
            bool isMarching = !instance.canAttack && gm != null && instance.summonedTurn == gm.currentTurn &&
                              !instance.IsBarrier && instance.frozenTurns <= 0;
            bool prevMarching = isMarchingActive;
            isMarchingActive = isMarching;
            bool animateMarchingChange = (lastTraitVfxUnit == instance) && isActiveAndEnabled;
            if (isMarching != prevMarching)
            {
                if (isMarching) EnsureMarchingStepsCreated();
                if (marchingTransitionCo != null) StopCoroutine(marchingTransitionCo);
                if (animateMarchingChange && marchingStepsObj != null)
                {
                    marchingTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        marchingStepsObj, marchingCanvasGroup, null, isMarching, 0.26f, 0.24f, () => marchingTransitionCo = null));
                }
                else if (marchingStepsObj != null)
                {
                    marchingStepsObj.SetActive(isMarching);
                    if (isMarching) marchingStepsObj.transform.SetAsLastSibling();
                    if (marchingCanvasGroup != null) marchingCanvasGroup.alpha = isMarching ? 1f : 0f;
                }
            }
            else if (isMarching && marchingStepsObj != null)
            {
                if (!marchingStepsObj.activeSelf) marchingStepsObj.SetActive(true);
                marchingStepsObj.transform.SetAsLastSibling();
            }

            // 2. Collect clear English Keyword Badges for the bottom strip under the card
            var traits = new System.Collections.Generic.List<(string label, Color bg, Color border, Color fg)>(8);
            // (Hidden Stance A/B is now fully visualized by the 1:1 Amethyst/Amber gems & Enemy Watchful Violet Eye — no text pill!)

            bool animateTraitChanges = (lastTraitVfxUnit == instance) && isActiveAndEnabled;
            lastTraitVfxUnit = instance;

            // Taunt (#18): Barriers get twin curved steel-gold side guard plates; Monsters get fierce crimson warrior mask!
            bool isTaunt = instance.tauntGranted || instance.covTauntApplied ||
                (notSilenced && (instance.HasPassiveSubstr("Taunt") != null ||
                 V2CardMechanicsEngine.UnitHasPassiveKind(instance, "taunt") ||
                 V2CardMechanicsEngine.UnitHasPassiveKind(instance, "taunt_reflect_pct") ||
                 V2CardMechanicsEngine.UnitHasPassiveKind(instance, "taunt_evasion")));
            bool showTauntBarrier = isTaunt && instance.IsBarrier;
            bool showTauntMonster = isTaunt && !instance.IsBarrier;

            bool prevTB = isTauntBarrierActive;
            isTauntBarrierActive = showTauntBarrier;
            if (showTauntBarrier != prevTB)
            {
                if (showTauntBarrier) EnsureTauntBarrierCreated();
                if (tauntBarrierCo != null) StopCoroutine(tauntBarrierCo);
                if (animateTraitChanges && tauntBarrierRoot != null)
                    tauntBarrierCo = StartCoroutine(AnimateSimpleCanvasGroupFade(tauntBarrierRoot, tauntBarrierCg, null, showTauntBarrier, 0.24f, 0.20f, () => tauntBarrierCo = null));
                else if (tauntBarrierRoot != null)
                {
                    tauntBarrierRoot.SetActive(showTauntBarrier);
                    if (tauntBarrierCg != null) tauntBarrierCg.alpha = showTauntBarrier ? 1f : 0f;
                }
            }
            else if (showTauntBarrier && tauntBarrierRoot != null)
            {
                if (!tauntBarrierRoot.activeSelf) tauntBarrierRoot.SetActive(true);
                tauntBarrierRoot.transform.SetAsLastSibling();
            }

            bool prevTM = isTauntMonsterActive;
            isTauntMonsterActive = showTauntMonster;
            if (showTauntMonster != prevTM)
            {
                if (showTauntMonster) EnsureTauntMonsterCreated();
                if (tauntMonsterCo != null) StopCoroutine(tauntMonsterCo);
                if (animateTraitChanges && tauntMonsterRoot != null)
                    tauntMonsterCo = StartCoroutine(AnimateSimpleCanvasGroupFade(tauntMonsterRoot, tauntMonsterCg, tauntMonsterRoot.GetComponent<RectTransform>(), showTauntMonster, 0.24f, 0.20f, () => tauntMonsterCo = null));
                else if (tauntMonsterRoot != null)
                {
                    tauntMonsterRoot.SetActive(showTauntMonster);
                    if (tauntMonsterCg != null) tauntMonsterCg.alpha = showTauntMonster ? 1f : 0f;
                }
            }
            else if (showTauntMonster && tauntMonsterRoot != null)
            {
                if (!tauntMonsterRoot.activeSelf) tauntMonsterRoot.SetActive(true);
                tauntMonsterRoot.transform.SetAsLastSibling();
            }

            bool isStealthed = notSilenced && (instance.stealthGranted || instance.HasPassiveSubstr("Night Stealth") != null || V2CardMechanicsEngine.UnitHasPassiveKind(instance, "stealth"));
            bool prevStealth = isStealthVisualActive;
            isStealthVisualActive = isStealthed;
            if (isStealthed != prevStealth)
            {
                if (isStealthed) EnsureStealthOverlayCreated();
                if (stealthTransitionCo != null) StopCoroutine(stealthTransitionCo);
                if (animateTraitChanges)
                {
                    stealthTransitionCo = StartCoroutine(AnimateStealthTransition(isStealthed));
                }
                else
                {
                    isStealthTransitioning = false;
                    if (stealthOverlayRoot != null)
                    {
                        stealthOverlayRoot.SetActive(isStealthed);
                        if (isStealthed) stealthOverlayRoot.transform.SetAsLastSibling();
                    }
                    if (stealthOverlayCanvasGroup != null) stealthOverlayCanvasGroup.alpha = isStealthed ? 1f : 0f;
                    if (!isStealthed && tokenCanvasGroup != null && !isFlightHidden) tokenCanvasGroup.alpha = 1f;
                }
            }
            else if (isStealthed && stealthOverlayRoot != null)
            {
                if (!stealthOverlayRoot.activeSelf) stealthOverlayRoot.SetActive(true);
                stealthOverlayRoot.transform.SetAsLastSibling();
            }

            // Double Strike (#24a): Painted electric-cyan x2 directly UNDER the ATK circle
            bool showDblStrike = instance.doubleStrike;
            bool prevDS = isDoubleStrikeActive;
            isDoubleStrikeActive = showDblStrike;
            if (showDblStrike != prevDS)
            {
                if (showDblStrike) EnsureDoubleStrikeCreated();
                if (doubleStrikeCo != null) StopCoroutine(doubleStrikeCo);
                if (animateTraitChanges && doubleStrikeRoot != null)
                    doubleStrikeCo = StartCoroutine(AnimateSimpleCanvasGroupFade(doubleStrikeRoot, doubleStrikeCg, doubleStrikeRoot.GetComponent<RectTransform>(), showDblStrike, 0.24f, 0.18f, () => doubleStrikeCo = null));
                else if (doubleStrikeRoot != null)
                {
                    doubleStrikeRoot.SetActive(showDblStrike);
                    if (doubleStrikeCg != null) doubleStrikeCg.alpha = showDblStrike ? 1f : 0f;
                }
            }
            else if (showDblStrike && doubleStrikeRoot != null)
            {
                if (!doubleStrikeRoot.activeSelf) doubleStrikeRoot.SetActive(true);
                doubleStrikeRoot.transform.SetAsLastSibling();
            }

            // 2x Skill (#24b): Painted solar-gold x2 directly ABOVE the Skill 1/2 gems
            bool isDblSkill = instance.doubleSkillOneTurn ||
                (slotOwner != null && V2CardMechanicsEngine.IsCovenantActiveForPlayer(slotOwner) &&
                 V2CardMechanicsEngine.GetCovenantOps(slotOwner.activeCovenant)?.rew_double_skill == true);
            bool prevDSk = isDoubleSkillActive;
            isDoubleSkillActive = isDblSkill;
            if (isDblSkill != prevDSk)
            {
                if (isDblSkill) EnsureDoubleSkillCreated();
                if (doubleSkillCo != null) StopCoroutine(doubleSkillCo);
                if (animateTraitChanges && doubleSkillRoot != null)
                    doubleSkillCo = StartCoroutine(AnimateSimpleCanvasGroupFade(doubleSkillRoot, doubleSkillCg, doubleSkillRoot.GetComponent<RectTransform>(), isDblSkill, 0.24f, 0.18f, () => doubleSkillCo = null));
                else if (doubleSkillRoot != null)
                {
                    doubleSkillRoot.SetActive(isDblSkill);
                    if (doubleSkillCg != null) doubleSkillCg.alpha = isDblSkill ? 1f : 0f;
                }
            }
            else if (isDblSkill && doubleSkillRoot != null)
            {
                if (!doubleSkillRoot.activeSelf) doubleSkillRoot.SetActive(true);
                doubleSkillRoot.transform.SetAsLastSibling();
            }

            bool hasCleave = notSilenced && (V2CardMechanicsEngine.UnitHasPassiveKind(instance, "cleave") || instance.HasPassiveSubstr("Cleave") != null);
            int targetMultiTier = instance.IsAllBoardAndCommander ? 4
                                : (instance.IsAllAttack ? 3
                                : (instance.IsStrikeLaneAndCommander ? 2
                                : (hasCleave ? 1 : 0)));
            multiAttackDangerTier = targetMultiTier;
            bool isAllAttack = targetMultiTier > 0;
            bool prevAllAttack = isAllAttackVisualActive;
            isAllAttackVisualActive = isAllAttack;
            if (isAllAttack != prevAllAttack)
            {
                if (isAllAttack) EnsureAllAttackArcsCreated();
                if (allAttackTransitionCo != null) StopCoroutine(allAttackTransitionCo);
                if (animateTraitChanges && allAttackArcsRoot != null)
                {
                    allAttackTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        allAttackArcsRoot, allAttackCanvasGroup, null, isAllAttack, 0.26f, 0.20f, () => allAttackTransitionCo = null));
                }
                else
                {
                    if (allAttackArcsRoot != null)
                    {
                        allAttackArcsRoot.SetActive(isAllAttack);
                        if (isAllAttack) allAttackArcsRoot.transform.SetAsLastSibling();
                    }
                    if (allAttackCanvasGroup != null) allAttackCanvasGroup.alpha = isAllAttack ? 1f : 0f;
                }
            }
            else if (isAllAttack && allAttackArcsRoot != null)
            {
                if (!allAttackArcsRoot.activeSelf) allAttackArcsRoot.SetActive(true);
                allAttackArcsRoot.transform.SetAsLastSibling();
            }

            if (notSilenced && (V2CardMechanicsEngine.UnitHasPassiveKind(instance, "spell_immune") || instance.HasPassiveSubstr("Spell Ward") != null))
                traits.Add(("IMMUNE", new Color(0.34f, 0.30f, 0.12f, 0.96f), new Color(1f, 0.92f, 0.58f, 1f), new Color(1f, 0.98f, 0.88f)));

            if (instance.bubbleShield || (notSilenced && ((!instance.salvationUsed && instance.HasPassiveSubstr("Shield of Salvation") != null) || V2CardMechanicsEngine.UnitHasPassiveKind(instance, "undying_1def"))))
                traits.Add(("WARD", new Color(0.14f, 0.28f, 0.34f, 0.96f), new Color(0.68f, 0.95f, 1f, 1f), new Color(0.92f, 0.99f, 1f)));

            bool isReflect = instance.bonusReflectFlat > 0 || instance.bonusReflectPct > 0 ||
                (notSilenced && (V2CardMechanicsEngine.UnitHasPassiveKind(instance, "reflect") ||
                 V2CardMechanicsEngine.UnitHasPassiveKind(instance, "taunt_reflect_pct") ||
                 instance.HasPassiveSubstr("Reflect") != null ||
                 instance.HasPassiveSubstr("Thorns") != null));
            bool prevReflect = isReflectVisualActive;
            isReflectVisualActive = isReflect;
            if (isReflect != prevReflect)
            {
                if (isReflect) EnsureReflectThornsCreated();
                if (reflectTransitionCo != null) StopCoroutine(reflectTransitionCo);
                if (animateTraitChanges)
                {
                    reflectTransitionCo = StartCoroutine(AnimateReflectTransition(isReflect));
                }
                else
                {
                    if (reflectThornsRoot != null)
                    {
                        reflectThornsRoot.SetActive(isReflect);
                        if (isReflect) reflectThornsRoot.transform.SetAsLastSibling();
                    }
                    if (reflectThornsRect != null) reflectThornsRect.localScale = Vector3.one;
                    if (reflectThornsImage != null) reflectThornsImage.color = Color.white;
                }
            }
            else if (isReflect && reflectThornsRoot != null)
            {
                if (!reflectThornsRoot.activeSelf) reflectThornsRoot.SetActive(true);
                reflectThornsRoot.transform.SetAsLastSibling();
            }

            bool isEvasion = instance.bonusEvasionPct > 0 ||
                (notSilenced && (V2CardMechanicsEngine.UnitHasPassiveKind(instance, "evasion") ||
                 V2CardMechanicsEngine.UnitHasPassiveKind(instance, "taunt_evasion") ||
                 instance.HasPassiveSubstr("Evasion") != null));
            bool prevEvasion = isEvasionVisualActive;
            isEvasionVisualActive = isEvasion;
            if (isEvasion != prevEvasion)
            {
                if (isEvasion) EnsureEvasionWindCreated();
                if (evasionTransitionCo != null) StopCoroutine(evasionTransitionCo);
                if (animateTraitChanges)
                {
                    evasionTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        evasionWindRoot, evasionCanvasGroup, null, isEvasion, 0.28f, 0.22f, () => evasionTransitionCo = null));
                }
                else
                {
                    if (evasionWindRoot != null)
                    {
                        evasionWindRoot.SetActive(isEvasion);
                        if (isEvasion) evasionWindRoot.transform.SetAsLastSibling();
                    }
                    if (evasionCanvasGroup != null) evasionCanvasGroup.alpha = isEvasion ? 1f : 0f;
                }
            }
            else if (isEvasion && evasionWindRoot != null)
            {
                if (!evasionWindRoot.activeSelf) evasionWindRoot.SetActive(true);
                evasionWindRoot.transform.SetAsLastSibling();
            }

            if (instance.cocoonTurns > 0)
                traits.Add(("COCOON", new Color(0.24f, 0.36f, 0.28f, 0.96f), new Color(0.65f, 0.95f, 0.78f, 1f), new Color(0.92f, 1f, 0.95f)));

            if (instance.elixirRevive)
                traits.Add(("IMMORTAL", new Color(0.42f, 0.30f, 0.10f, 0.96f), new Color(1f, 0.85f, 0.38f, 1f), new Color(1f, 0.96f, 0.85f)));

            if (instance.spellReflectShield)
                traits.Add(("SPELL-REF", new Color(0.20f, 0.26f, 0.44f, 0.96f), new Color(0.58f, 0.82f, 1f, 1f), new Color(0.92f, 0.97f, 1f)));

            bool isBloodSiphon = instance.HasActiveBloodSiphon();
            bool isLeechOnly = !isBloodSiphon && instance.HasActiveLeech();
            bool hasDrainRing = isBloodSiphon || isLeechOnly;
            bool prevLeech = isLeechVisualActive;
            isLeechVisualActive = hasDrainRing;
            isBloodSiphonVisualMode = isBloodSiphon;
            if (hasDrainRing)
            {
                EnsureLeechRingCreated();
                if (leechRingImage != null)
                {
                    // Swapped visuals: Life Leech uses Siphon ring; Blood Siphon uses fanged crimson ring + sparks
                    leechRingImage.texture = isBloodSiphon ? s_leechCrimsonRingTex : s_bloodSiphonRingTex;
                    leechRingImage.rectTransform.sizeDelta = isBloodSiphon ? new Vector2(44f, 44f) : new Vector2(56f, 56f);
                    leechRingImage.material = isBloodSiphon ? null : GetOrCreateSlotAdditiveMat();
                }
                if (leechParticleVfx != null)
                {
                    leechParticleVfx.gameObject.SetActive(isBloodSiphon);
                }
            }
            if (hasDrainRing != prevLeech)
            {
                if (leechTransitionCo != null) StopCoroutine(leechTransitionCo);
                if (animateTraitChanges && leechRingRoot != null)
                {
                    leechTransitionCo = StartCoroutine(AnimateSimpleCanvasGroupFade(
                        leechRingRoot, leechCanvasGroup, leechRingRect, hasDrainRing, 0.28f, 0.22f, () => leechTransitionCo = null));
                }
                else
                {
                    if (leechRingRoot != null)
                    {
                        leechRingRoot.SetActive(hasDrainRing);
                        if (hasDrainRing) leechRingRoot.transform.SetAsLastSibling();
                    }
                    if (leechCanvasGroup != null) leechCanvasGroup.alpha = hasDrainRing ? 1f : 0f;
                    if (leechRingRect != null) leechRingRect.localScale = Vector3.one;
                }
            }
            else if (hasDrainRing && leechRingRoot != null)
            {
                if (!leechRingRoot.activeSelf) leechRingRoot.SetActive(true);
                leechRingRoot.transform.SetAsLastSibling();
            }

            if (notSilenced && UnitHasAnyLastBreath(instance))
                traits.Add(("DEATH FX", new Color(0.24f, 0.14f, 0.30f, 0.96f), new Color(0.76f, 0.58f, 0.95f, 1f), new Color(0.95f, 0.90f, 1f)));

            // Programmatic colored bottom trait text pills disabled globally (all traits use painted graphic VFX)
            if (traitBadgesRoot != null) traitBadgesRoot.SetActive(false);
            return;
#pragma warning disable CS0162
            if (traits.Count == 0)
            {
                if (traitBadgesRoot != null) traitBadgesRoot.SetActive(false);
                return;
            }

            EnsureTraitBadgesCreated();

            // Show up to 4 pills cleanly in 2 rows of 2 pills directly below the card (or overflow pill "+N MORE" in slot 4)
            int maxShow = 4;
            bool hasOverflow = traits.Count > maxShow;
            int visibleCount = Mathf.Min(traits.Count, maxShow);

            for (int i = 0; i < traitBadgePool.Length; i++)
            {
                var slotPill = traitBadgePool[i];
                if (slotPill.root == null) continue;
                if (i < visibleCount)
                {
                    bool isOverflowPill = hasOverflow && i == (visibleCount - 1);
                    (string label, Color bg, Color border, Color fg) entry = isOverflowPill
                        ? ($"+{traits.Count - (maxShow - 1)} MORE", new Color(0.18f, 0.20f, 0.28f, 0.96f), new Color(0.70f, 0.76f, 0.86f, 1f), Color.white)
                        : traits[i];

                    int row = i / 2;
                    int col = i % 2;
                    int itemsInThisRow = (row == 0) ? Mathf.Min(2, visibleCount) : (visibleCount - 2);
                    float x = (itemsInThisRow == 1) ? 0f : (col == 0 ? -38f : 38f);
                    float y = (row == 0) ? 0f : -18f;

                    slotPill.rect.anchoredPosition = new Vector2(x, y);
                    if (slotPill.bgImg != null) slotPill.bgImg.color = entry.bg;
                    if (slotPill.outline != null) slotPill.outline.effectColor = entry.border;
                    if (slotPill.labelText != null)
                    {
                        slotPill.labelText.text = entry.label;
                        slotPill.labelText.color = entry.fg;
                    }
                    slotPill.root.SetActive(true);
                }
                else
                {
                    slotPill.root.SetActive(false);
                }
            }

            traitBadgesRoot.SetActive(true);
            traitBadgesRoot.transform.SetAsLastSibling();
        }

        private void EnsureAbilityAuraAndSigilCreated()
        {
            if (auraRoot == null)
            {
                auraRoot = new GameObject("AbilityElementalAura");
                auraRoot.transform.SetParent(transform, false);
                auraRoot.transform.SetAsFirstSibling();

                var auraRect = auraRoot.AddComponent<RectTransform>();
                auraRect.anchorMin = new Vector2(0.5f, 0.5f);
                auraRect.anchorMax = new Vector2(0.5f, 0.5f);
                auraRect.sizeDelta = new Vector2(194f, 232f);
                auraRect.anchoredPosition = Vector2.zero;

                var glowObj = new GameObject("AuraBackGlow");
                glowObj.transform.SetParent(auraRoot.transform, false);
                var glowRect = glowObj.AddComponent<RectTransform>();
                glowRect.anchorMin = Vector2.zero;
                glowRect.anchorMax = Vector2.one;
                glowRect.sizeDelta = Vector2.zero;
                auraGlowImage = glowObj.AddComponent<Image>();
                auraGlowImage.sprite = GameBootstrapper.GetElementalAuraHaloSprite();
                auraGlowImage.raycastTarget = false;

                var ringObj = new GameObject("AuraRuneRing");
                ringObj.transform.SetParent(auraRoot.transform, false);
                var ringRect = ringObj.AddComponent<RectTransform>();
                ringRect.anchorMin = new Vector2(0.5f, 0.5f);
                ringRect.anchorMax = new Vector2(0.5f, 0.5f);
                ringRect.sizeDelta = new Vector2(192f, 192f);
                auraRuneRingImage = ringObj.AddComponent<Image>();
                auraRuneRingImage.sprite = GameBootstrapper.GetSummoningCircleSprite();
                auraRuneRingImage.raycastTarget = false;

                auraRoot.SetActive(false);
            }

            if (abilitySigilObj == null)
            {
                EnsureFieldTokenCreated();
                Transform sigilParent = fieldCardToken != null ? fieldCardToken.transform : transform;
                abilitySigilObj = new GameObject($"AbilitySigilFlash_{slotIndex}");
                abilitySigilObj.transform.SetParent(sigilParent, false);

                var sigilRect = abilitySigilObj.AddComponent<RectTransform>();
                sigilRect.anchorMin = new Vector2(0.5f, 0.5f);
                sigilRect.anchorMax = new Vector2(0.5f, 0.5f);
                sigilRect.sizeDelta = new Vector2(44f, 44f);
                sigilRect.anchoredPosition = new Vector2(0f, -66f);

                // Transparent raycast catcher (zero programmatic circle background!)
                var hitImg = abilitySigilObj.AddComponent<Image>();
                hitImg.color = new Color(0f, 0f, 0f, 0f);
                hitImg.raycastTarget = true;

                abilitySigilButton = abilitySigilObj.AddComponent<Button>();
                abilitySigilButton.transition = Selectable.Transition.None;
                abilitySigilButton.onClick.AddListener(() =>
                {
                    if (BattleUIManager.Instance != null)
                    {
                        if (isPlayerSide && !BattleUIManager.Instance.IsSelectingAbilityTarget)
                        {
                            BattleUIManager.Instance.OnSlotAbilityButtonClicked(slotIndex, 0);
                        }
                        else
                        {
                            BattleUIManager.Instance.OnSlotSigilClickedNonActivate(slotIndex, isPlayerSide, 0);
                        }
                    }
                });

                var hoverRelay = abilitySigilObj.AddComponent<AbilitySigilHoverRelay>();
                hoverRelay.ownerSlot = this;
                hoverRelay.skillIndex = 0;

                // Shape-matched painted additive crystal halo behind the gem
                var flashObj = new GameObject("SigilGlowHalo");
                flashObj.transform.SetParent(abilitySigilObj.transform, false);
                var fRect = flashObj.AddComponent<RectTransform>();
                fRect.anchorMin = Vector2.zero;
                fRect.anchorMax = Vector2.one;
                fRect.offsetMin = Vector2.zero;
                fRect.offsetMax = Vector2.zero;
                sigilFlashImage = flashObj.AddComponent<Image>();
                sigilFlashImage.sprite = LoadStatusVfxSpriteCached(ref s_skill1GemSprite, "StatusVFX/vfx_skill1_gem");
                sigilFlashImage.preserveAspect = true;
                sigilFlashImage.raycastTarget = false;
                var addMat1 = CardStatusParticleVFX.GetAdditiveUIMaterial();
                if (addMat1 != null) sigilFlashImage.material = addMat1;
                sigilFlashImage.enabled = false;

                // Main painted cut-crystal gem (Sapphire "1" or Amethyst "A")
                var gemObj = new GameObject("SigilGemIcon");
                gemObj.transform.SetParent(abilitySigilObj.transform, false);
                var swRect = gemObj.AddComponent<RectTransform>();
                swRect.anchorMin = Vector2.zero;
                swRect.anchorMax = Vector2.one;
                swRect.offsetMin = Vector2.zero;
                swRect.offsetMax = Vector2.zero;
                sigilSwordsImage = gemObj.AddComponent<Image>();
                sigilSwordsImage.sprite = LoadStatusVfxSpriteCached(ref s_skill1GemSprite, "StatusVFX/vfx_skill1_gem");
                sigilSwordsImage.preserveAspect = true;
                sigilSwordsImage.raycastTarget = false;

                // Painted octagonal dark-crystal Mana Cost Pip (zero programmatic circles!)
                var pipObj = new GameObject("SigilCostPip");
                pipObj.transform.SetParent(abilitySigilObj.transform, false);
                var pipRt = pipObj.AddComponent<RectTransform>();
                pipRt.anchorMin = new Vector2(0.5f, 0.5f);
                pipRt.anchorMax = new Vector2(0.5f, 0.5f);
                pipRt.anchoredPosition = new Vector2(15.5f, -14.5f);
                pipRt.sizeDelta = new Vector2(22f, 22f);
                sigilPipBgImage = pipObj.AddComponent<Image>();
                sigilPipBgImage.sprite = LoadStatusVfxSpriteCached(ref s_skillManaPipSprite, "StatusVFX/vfx_skill_mana_pip");
                sigilPipBgImage.preserveAspect = true;
                sigilPipBgImage.raycastTarget = false;

                sigilText = GameBootstrapper.CreateText(pipObj.transform, "SigilCostText", "1", 13,
                    Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(22f, 22f));
                sigilText.fontStyle = FontStyle.Bold;
                sigilText.raycastTarget = false;
                var sigilTxtOut = sigilText.gameObject.AddComponent<Outline>();
                sigilTxtOut.effectColor = new Color(0f, 0f, 0f, 0.95f);
                sigilTxtOut.effectDistance = new Vector2(1.1f, -1.1f);
                GameBootstrapper.AddTextShadow(sigilText);

                abilitySigilObj.SetActive(false);
            }

            if (abilitySigil2Obj == null)
            {
                EnsureFieldTokenCreated();
                Transform sigil2Parent = fieldCardToken != null ? fieldCardToken.transform : transform;
                abilitySigil2Obj = new GameObject($"AbilitySigil2Flash_{slotIndex}");
                abilitySigil2Obj.transform.SetParent(sigil2Parent, false);

                var sigil2Rect = abilitySigil2Obj.AddComponent<RectTransform>();
                sigil2Rect.anchorMin = new Vector2(0.5f, 0.5f);
                sigil2Rect.anchorMax = new Vector2(0.5f, 0.5f);
                sigil2Rect.sizeDelta = new Vector2(40f, 40f);
                sigil2Rect.anchoredPosition = new Vector2(24f, -66f);

                var hit2Img = abilitySigil2Obj.AddComponent<Image>();
                hit2Img.color = new Color(0f, 0f, 0f, 0f);
                hit2Img.raycastTarget = true;

                abilitySigil2Button = abilitySigil2Obj.AddComponent<Button>();
                abilitySigil2Button.transition = Selectable.Transition.None;
                abilitySigil2Button.onClick.AddListener(() =>
                {
                    if (BattleUIManager.Instance != null)
                    {
                        if (isPlayerSide && !BattleUIManager.Instance.IsSelectingAbilityTarget)
                        {
                            BattleUIManager.Instance.OnSlotAbilityButtonClicked(slotIndex, 1);
                        }
                        else
                        {
                            BattleUIManager.Instance.OnSlotSigilClickedNonActivate(slotIndex, isPlayerSide, 1);
                        }
                    }
                });

                var hoverRelay2 = abilitySigil2Obj.AddComponent<AbilitySigilHoverRelay>();
                hoverRelay2.ownerSlot = this;
                hoverRelay2.skillIndex = 1;

                // Shape-matched painted additive crystal halo behind Gem 2
                var flash2Obj = new GameObject("Sigil2GlowHalo");
                flash2Obj.transform.SetParent(abilitySigil2Obj.transform, false);
                var f2Rect = flash2Obj.AddComponent<RectTransform>();
                f2Rect.anchorMin = Vector2.zero;
                f2Rect.anchorMax = Vector2.one;
                f2Rect.offsetMin = Vector2.zero;
                f2Rect.offsetMax = Vector2.zero;
                sigil2FlashImage = flash2Obj.AddComponent<Image>();
                sigil2FlashImage.sprite = LoadStatusVfxSpriteCached(ref s_skill2GemSprite, "StatusVFX/vfx_skill2_gem");
                sigil2FlashImage.preserveAspect = true;
                sigil2FlashImage.raycastTarget = false;
                var addMat2 = CardStatusParticleVFX.GetAdditiveUIMaterial();
                if (addMat2 != null) sigil2FlashImage.material = addMat2;
                sigil2FlashImage.enabled = false;

                // Main painted cut-crystal gem (Ruby "2" or Amber-Gold "B")
                var gem2Obj = new GameObject("Sigil2GemIcon");
                gem2Obj.transform.SetParent(abilitySigil2Obj.transform, false);
                var sw2Rect = gem2Obj.AddComponent<RectTransform>();
                sw2Rect.anchorMin = Vector2.zero;
                sw2Rect.anchorMax = Vector2.one;
                sw2Rect.offsetMin = Vector2.zero;
                sw2Rect.offsetMax = Vector2.zero;
                sigil2SwordsImage = gem2Obj.AddComponent<Image>();
                sigil2SwordsImage.sprite = LoadStatusVfxSpriteCached(ref s_skill2GemSprite, "StatusVFX/vfx_skill2_gem");
                sigil2SwordsImage.preserveAspect = true;
                sigil2SwordsImage.raycastTarget = false;

                // Painted octagonal dark-crystal Mana Cost Pip
                var pip2Obj = new GameObject("Sigil2CostPip");
                pip2Obj.transform.SetParent(abilitySigil2Obj.transform, false);
                var pip2Rt = pip2Obj.AddComponent<RectTransform>();
                pip2Rt.anchorMin = new Vector2(0.5f, 0.5f);
                pip2Rt.anchorMax = new Vector2(0.5f, 0.5f);
                pip2Rt.anchoredPosition = new Vector2(15.5f, -14.5f);
                pip2Rt.sizeDelta = new Vector2(22f, 22f);
                sigil2PipBgImage = pip2Obj.AddComponent<Image>();
                sigil2PipBgImage.sprite = LoadStatusVfxSpriteCached(ref s_skillManaPipSprite, "StatusVFX/vfx_skill_mana_pip");
                sigil2PipBgImage.preserveAspect = true;
                sigil2PipBgImage.raycastTarget = false;

                sigil2Text = GameBootstrapper.CreateText(pip2Obj.transform, "Sigil2CostText", "2", 13,
                    Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(22f, 22f));
                sigil2Text.fontStyle = FontStyle.Bold;
                sigil2Text.raycastTarget = false;
                var sigil2TxtOut = sigil2Text.gameObject.AddComponent<Outline>();
                sigil2TxtOut.effectColor = new Color(0f, 0f, 0f, 0.95f);
                sigil2TxtOut.effectDistance = new Vector2(1.1f, -1.1f);
                GameBootstrapper.AddTextShadow(sigil2Text);

                abilitySigil2Obj.SetActive(false);
            }
        }

        private void UpdateAbilityAuraAndSigil(MonsterInstance instance, Color elemColor)
        {
            if (instance == null || !instance.IsAlive || !instance.HasActiveSkill)
            {
                isAbilityReady = false;
                isAbility2Ready = false;
                if (auraRoot != null) auraRoot.SetActive(false);
                if (abilitySigilObj != null) abilitySigilObj.SetActive(false);
                if (abilitySigil2Obj != null) abilitySigil2Obj.SetActive(false);
                if (skillCastBadgeObj != null && skillCastHighlightCoroutine == null) skillCastBadgeObj.SetActive(false);
                return;
            }

            EnsureAbilityAuraAndSigilCreated();

            // Guarantee strict back-to-front layering:
            // GroundContactShadow (0) -> EvoCrest -> Aura -> ArrivalWardBack -> FieldCardToken!
            // CRITICAL: Always place cardGroundShadowObj BEFORE fieldCardToken so it NEVER flashes black on top of the card for 1 frame!
            if (auraRoot != null && fieldCardToken != null)
            {
                int nextIdx = 0;
                if (cardGroundShadowObj != null && cardGroundShadowObj.transform.parent == transform)
                {
                    if (cardGroundShadowObj.transform.GetSiblingIndex() != nextIdx)
                        cardGroundShadowObj.transform.SetSiblingIndex(nextIdx);
                    nextIdx++;
                }
                if (evoCrestRoot != null && evoCrestRoot.transform.parent == transform)
                {
                    if (evoCrestRoot.transform.GetSiblingIndex() != nextIdx)
                        evoCrestRoot.transform.SetSiblingIndex(nextIdx);
                    nextIdx++;
                }
                if (auraRoot.transform.parent == transform)
                {
                    if (auraRoot.transform.GetSiblingIndex() != nextIdx)
                        auraRoot.transform.SetSiblingIndex(nextIdx);
                    nextIdx++;
                }
                if (arrivalWardBackRoot != null && arrivalWardBackRoot.transform.parent == transform)
                {
                    if (arrivalWardBackRoot.transform.GetSiblingIndex() != nextIdx)
                        arrivalWardBackRoot.transform.SetSiblingIndex(nextIdx);
                    nextIdx++;
                }
                if (fieldCardToken.transform.parent == transform && fieldCardToken.transform.GetSiblingIndex() != nextIdx)
                {
                    fieldCardToken.transform.SetSiblingIndex(nextIdx);
                }
            }
            if (fieldCardToken != null)
            {
                if (abilitySigilObj != null && abilitySigilObj.transform.parent != fieldCardToken.transform)
                    abilitySigilObj.transform.SetParent(fieldCardToken.transform, false);
                if (abilitySigil2Obj != null && abilitySigil2Obj.transform.parent != fieldCardToken.transform)
                    abilitySigil2Obj.transform.SetParent(fieldCardToken.transform, false);
            }
            if (abilitySigilObj != null) abilitySigilObj.transform.SetAsLastSibling();
            if (abilitySigil2Obj != null) abilitySigil2Obj.transform.SetAsLastSibling();
            if (skillCastBadgeObj != null && skillCastBadgeObj.activeSelf) skillCastBadgeObj.transform.SetAsLastSibling();
            if (targetReticleBadge != null && targetReticleBadge.activeSelf) targetReticleBadge.transform.SetAsLastSibling();

            activeAuraColor = elemColor;

            var gm = GameManager.Instance;
            if (gm == null || CombatSystem.Instance == null)
            {
                isAbilityReady = false;
                isAbility2Ready = false;
                if (auraRoot != null) auraRoot.SetActive(false);
                if (abilitySigilObj != null) abilitySigilObj.SetActive(false);
                if (abilitySigil2Obj != null) abilitySigil2Obj.SetActive(false);
                return;
            }

            bool hasTwoSkills = instance.ActiveSkillCount >= 2;

            bool isHiddenStance = instance.hasHiddenStance;
            bool enemyHasLockedHiddenStance = !isPlayerSide && isHiddenStance && (instance.hiddenStanceMode == 1 || instance.hiddenStanceMode == 2);

            // Position Skill 1 / Stance A Gem:
            // - Single Skill: 44x44 at (0, -66)
            // - Dual Skills (1 & 2): 40x40 at (-24, -66) & (+24, -66)
            // - Hidden Stance A / B (45-deg diamond crystals): larger 46x46 at (-25, -66) & (+25, -66) for vivid clarity!
            // - When Enemy has locked in a Hidden Stance, hide both A & B gems so the Watchful Violet Eye takes their place cleanly!
            float dualGemSize = isHiddenStance ? 40f : 40f;
            float dualGemOffsetX = isHiddenStance ? 22f : 24f;
            float gemY = isHiddenStance ? -65f : -66f;

            if (abilitySigilObj != null)
            {
                var rt1 = abilitySigilObj.GetComponent<RectTransform>();
                if (rt1 != null)
                {
                    rt1.sizeDelta = hasTwoSkills ? new Vector2(dualGemSize, dualGemSize) : new Vector2(44f, 44f);
                    rt1.anchoredPosition = hasTwoSkills ? new Vector2(-dualGemOffsetX, gemY) : new Vector2(0f, gemY);
                }
                abilitySigilObj.SetActive(!enemyHasLockedHiddenStance);
            }

            if (abilitySigil2Obj != null)
            {
                var rt2 = abilitySigil2Obj.GetComponent<RectTransform>();
                if (rt2 != null)
                {
                    rt2.sizeDelta = new Vector2(dualGemSize, dualGemSize);
                    rt2.anchoredPosition = new Vector2(dualGemOffsetX, gemY);
                }
                abilitySigil2Obj.SetActive(hasTwoSkills && !enemyHasLockedHiddenStance);
            }

            var ownerPlayer = isPlayerSide ? gm.humanPlayer : gm.aiPlayer;
            var opponentPlayer = isPlayerSide ? gm.aiPlayer : gm.humanPlayer;

            // Swap painted gem sprites cleanly between Skill 1/2 (Sapphire "1" / Ruby "2") and Hidden Stance A/B (Amethyst "A" / Amber "B")
            Color sig1Accent = isHiddenStance ? new Color(0.82f, 0.44f, 1.0f, 1f) : Skill1BlueColor;
            Color sig2Accent = isHiddenStance ? new Color(1.0f, 0.78f, 0.16f, 1f) : Skill2RedColor;

            var gem1Sprite = isHiddenStance
                ? LoadStatusVfxSpriteCached(ref s_stanceAGemSprite, "StatusVFX/vfx_stance_a_gem")
                : LoadStatusVfxSpriteCached(ref s_skill1GemSprite, "StatusVFX/vfx_skill1_gem");
            var gem2Sprite = isHiddenStance
                ? LoadStatusVfxSpriteCached(ref s_stanceBGemSprite, "StatusVFX/vfx_stance_b_gem")
                : LoadStatusVfxSpriteCached(ref s_skill2GemSprite, "StatusVFX/vfx_skill2_gem");

            if (sigilSwordsImage != null) { sigilSwordsImage.sprite = gem1Sprite; sigilSwordsImage.enabled = true; }
            if (sigilFlashImage != null) sigilFlashImage.sprite = gem1Sprite;
            if (sigil2SwordsImage != null) { sigil2SwordsImage.sprite = gem2Sprite; sigil2SwordsImage.enabled = true; }
            if (sigil2FlashImage != null) sigil2FlashImage.sprite = gem2Sprite;

            var state1 = CombatSystem.Instance.GetAbilityState(ownerPlayer, opponentPlayer, slotIndex, 0, out int cost1, out string _);
            bool hideEnemyStanceChoice = !isPlayerSide && isHiddenStance;
            if (hideEnemyStanceChoice && state1 == CombatSystem.AbilityReadyState.AlreadyUsed)
                state1 = CombatSystem.AbilityReadyState.NotYourTurn;
            isAbilityReady = !hideEnemyStanceChoice && (state1 == CombatSystem.AbilityReadyState.Ready);
            isSigil1ActiveStance = isHiddenStance && !hideEnemyStanceChoice && instance.hiddenStanceMode == 1;
            ApplySingleSigilVisualState(
                abilitySigilObj, sigilFlashImage, sigilSwordsImage, sigilPipBgImage, sigilText,
                state1, cost1, sig1Accent, isSigil1ActiveStance);

            // Update Skill 2 / Stance B Gem if monster has 2 active skills
            if (hasTwoSkills)
            {
                var state2 = CombatSystem.Instance.GetAbilityState(ownerPlayer, opponentPlayer, slotIndex, 1, out int cost2, out string _);
                if (hideEnemyStanceChoice && state2 == CombatSystem.AbilityReadyState.AlreadyUsed)
                    state2 = CombatSystem.AbilityReadyState.NotYourTurn;
                isAbility2Ready = !hideEnemyStanceChoice && (state2 == CombatSystem.AbilityReadyState.Ready);
                isSigil2ActiveStance = isHiddenStance && !hideEnemyStanceChoice && instance.hiddenStanceMode == 2;
                ApplySingleSigilVisualState(
                    abilitySigil2Obj, sigil2FlashImage, sigil2SwordsImage, sigil2PipBgImage, sigil2Text,
                    state2, cost2, sig2Accent, isSigil2ActiveStance);
            }
            else
            {
                isAbility2Ready = false;
                isSigil2ActiveStance = false;
            }

            // Retired legacy AbilityElementalAura behind-card glow: Skill 1/2 gems already indicate readiness,
            // keeping colored underglows exclusive to Evolving Monsters (#40)!
            if (auraRoot != null && auraRoot.activeSelf)
            {
                auraRoot.SetActive(false);
            }

            if (!hideEnemyStanceChoice)
            {
                UpdatePersistentSkillCastBadge();
            }
            else if (skillCastBadgeObj != null)
            {
                skillCastBadgeObj.SetActive(false);
            }
        }

        private void ApplySingleSigilVisualState(
            GameObject sigilObj, Image flashImg, Image gemImg, Image pipBgImg, Text costTxt,
            CombatSystem.AbilityReadyState state, int cost, Color sigilAccentColor, bool isActiveSelectedStance)
        {
            if (sigilObj == null) return;

            if (state == CombatSystem.AbilityReadyState.Ready)
            {
                if (costTxt != null)
                {
                    costTxt.text = cost.ToString();
                    costTxt.color = Color.white;
                }
                if (pipBgImg != null) pipBgImg.color = Color.white;
                if (gemImg != null) gemImg.color = Color.white;
                if (flashImg != null)
                {
                    flashImg.enabled = true;
                    flashImg.color = new Color(sigilAccentColor.r, sigilAccentColor.g, sigilAccentColor.b, 0.55f);
                }
            }
            else if (isActiveSelectedStance)
            {
                // Player's locked-in active Stance A or B stays vividly illuminated with glowing halo
                if (gemImg != null) gemImg.color = Color.white;
                if (flashImg != null)
                {
                    flashImg.enabled = true;
                    flashImg.color = new Color(sigilAccentColor.r, sigilAccentColor.g, sigilAccentColor.b, 0.72f);
                }
                if (pipBgImg != null) pipBgImg.color = new Color(0.75f, 1f, 0.85f, 1f);
                if (costTxt != null)
                {
                    costTxt.text = "✓";
                    costTxt.color = new Color(0.28f, 1.0f, 0.52f, 1f);
                }
            }
            else if (state == CombatSystem.AbilityReadyState.AlreadyUsed)
            {
                if (flashImg != null)
                {
                    flashImg.enabled = true;
                    flashImg.color = new Color(sigilAccentColor.r, sigilAccentColor.g, sigilAccentColor.b, 0.24f);
                }
                if (gemImg != null) gemImg.color = new Color(0.84f, 0.86f, 0.92f, 1.0f);
                if (pipBgImg != null) pipBgImg.color = new Color(0.75f, 0.98f, 0.84f, 1.0f);
                if (costTxt != null)
                {
                    costTxt.text = "✓";
                    costTxt.color = new Color(0.28f, 1.0f, 0.52f, 1f);
                }
            }
            else
            {
                string glyph;
                switch (state)
                {
                    case CombatSystem.AbilityReadyState.NotEnoughMana:
                    case CombatSystem.AbilityReadyState.NotEnoughPower:
                        glyph = cost.ToString();
                        break;
                    case CombatSystem.AbilityReadyState.NoValidTarget:
                        glyph = "🎯";
                        break;
                    case CombatSystem.AbilityReadyState.Silenced:
                        glyph = "🔒";
                        break;
                    case CombatSystem.AbilityReadyState.Frozen:
                        glyph = "❄";
                        break;
                    default:
                        glyph = cost.ToString();
                        break;
                }

                if (flashImg != null)
                {
                    flashImg.enabled = true;
                    flashImg.color = new Color(sigilAccentColor.r, sigilAccentColor.g, sigilAccentColor.b, 0.26f);
                }
                if (gemImg != null) gemImg.color = new Color(0.86f, 0.88f, 0.92f, 1.0f);
                if (pipBgImg != null) pipBgImg.color = new Color(0.90f, 0.92f, 0.96f, 1.0f);
                if (costTxt != null)
                {
                    costTxt.text = glyph;
                    costTxt.color = Color.white;
                }
            }
        }

        private void EnsureFieldTokenCreated()
        {
            if (fieldCardToken != null) return;

            // Astral Masters Style Full-Art Field Token (148x184) — transparent root so rounded card frame corners stay crisp
            fieldCardToken = GameBootstrapper.CreatePanel(transform, "FieldCardToken", Color.clear,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(148, 184));
            tokenCanvasGroup = fieldCardToken.AddComponent<CanvasGroup>();

            tokenOutline = fieldCardToken.AddComponent<Outline>();
            tokenOutline.effectColor = new Color(0.48f, 0.68f, 0.82f, 0.90f);
            tokenOutline.effectDistance = new Vector2(2f, 2f);
            tokenOutline.enabled = false;

            pulseEffect = fieldCardToken.AddComponent<CardPulseEffect>();

            // 1. Card Art Image Layer
            var artObj = new GameObject("MonsterArt");
            artObj.transform.SetParent(fieldCardToken.transform, false);
            var rectArt = artObj.AddComponent<RectTransform>();
            // Inset cleanly behind the slim 4.19%/3.39% rounded frame rails so sharp corners never poke outside
            rectArt.anchorMin = new Vector2(0.036f, 0.029f);
            rectArt.anchorMax = new Vector2(0.964f, 0.971f);
            rectArt.offsetMin = Vector2.zero;
            rectArt.offsetMax = Vector2.zero;
            tokenArtImage = artObj.AddComponent<Image>();
            tokenArtImage.color = new Color(0.08f, 0.10f, 0.16f, 0.96f);
            tokenArtImage.raycastTarget = false;
            Material roundClipMat = MonsterArtLoader.GetRoundedCardClipMaterial();
            if (roundClipMat != null) tokenArtImage.material = roundClipMat;
            standbyAnimator = artObj.AddComponent<MonsterStandbyAnimator>();

            // Central Monster Name Text (shown cleanly inside frame when no art image exists)
            tokenNameText = GameBootstrapper.CreateText(fieldCardToken.transform, "MonsterIdText", "", 12,
                Color.white, TextAnchor.MiddleCenter, new Vector2(0, 6), new Vector2(106, 62));
            tokenNameText.fontStyle = FontStyle.Bold;
            tokenNameText.resizeTextForBestFit = true;
            tokenNameText.resizeTextMinSize = 8;
            tokenNameText.resizeTextMaxSize = 12;
            tokenNameText.horizontalOverflow = HorizontalWrapMode.Wrap;
            tokenNameText.verticalOverflow = VerticalWrapMode.Truncate;
            tokenNameText.raycastTarget = false;
            GameBootstrapper.AddTextShadow(tokenNameText);

            // 2. Classic Hand-Crafted Frame Overlay
            var frameOverlayObj = new GameObject("FrameOverlay");
            frameOverlayObj.transform.SetParent(fieldCardToken.transform, false);
            var rectFrame = frameOverlayObj.AddComponent<RectTransform>();
            rectFrame.anchorMin = Vector2.zero;
            rectFrame.anchorMax = Vector2.one;
            rectFrame.sizeDelta = Vector2.zero;
            rectFrame.anchoredPosition = Vector2.zero;
            var frameImg = frameOverlayObj.AddComponent<Image>();
            tokenFrameImage = frameImg;
            Sprite frameSprite = MonsterArtLoader.GetCardFrameOverlaySprite();
            if (frameSprite != null)
            {
                frameImg.sprite = frameSprite;
                frameImg.color = Color.white;
                frameImg.preserveAspect = false;
            }
            if (roundClipMat != null) frameImg.material = roundClipMat;
            frameImg.raycastTarget = false;

            // 2.5. Top-Left Clan / Tribe Emblem Badge (mounted flush inside the new slim frame's circular Top-Left socket)
            var clanBadgeObj = new GameObject("ClanEmblemBadge");
            clanBadgeObj.transform.SetParent(fieldCardToken.transform, false);
            var rectClan = clanBadgeObj.AddComponent<RectTransform>();
            rectClan.anchorMin = new Vector2(0f, 1f);
            rectClan.anchorMax = new Vector2(0f, 1f);
            rectClan.sizeDelta = new Vector2(29.0f, 29.0f);
            rectClan.anchoredPosition = new Vector2(18.8f, -19.0f);
            tokenClanEmblemImage = clanBadgeObj.AddComponent<Image>();
            tokenClanEmblemImage.color = Color.white;
            tokenClanEmblemImage.preserveAspect = true;
            tokenClanEmblemImage.raycastTarget = false;
            clanBadgeObj.SetActive(false);

            // 3. Top-Center Summon Cost Number (Exact normalized socket center on all 11 NEW 1790x2240 element frames)
            tokenCostText = GameBootstrapper.CreateText(fieldCardToken.transform, "CostText", "", 16,
                new Color(0.95f, 0.97f, 1f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(34, 26));
            tokenCostText.rectTransform.anchorMin = new Vector2(0.500f, 0.929f);
            tokenCostText.rectTransform.anchorMax = new Vector2(0.500f, 0.929f);
            tokenCostText.rectTransform.anchoredPosition = Vector2.zero;
            CardNumeralStyler.StyleCardNumeral(tokenCostText, CardNumeralStyler.SlotKind.CostMedallion);

            // 4. Bottom-Left ATK Number (Exact measured circular socket center on NEW 1790x2240 frames: x=0.089, y=0.072)
            tokenAtkText = GameBootstrapper.CreateText(fieldCardToken.transform, "AtkText", "0", 17,
                Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(32, 24));
            tokenAtkText.rectTransform.anchorMin = new Vector2(0.089f, 0.072f);
            tokenAtkText.rectTransform.anchorMax = new Vector2(0.089f, 0.072f);
            tokenAtkText.rectTransform.anchoredPosition = Vector2.zero;
            CardNumeralStyler.StyleCardNumeral(tokenAtkText, CardNumeralStyler.SlotKind.StatSocket);

            // 5. Bottom-Right DEF Number (Exact measured circular socket center on NEW 1790x2240 frames: x=0.911, y=0.072)
            tokenDefText = GameBootstrapper.CreateText(fieldCardToken.transform, "DefText", "0", 17,
                Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(32, 24));
            tokenDefText.rectTransform.anchorMin = new Vector2(0.911f, 0.072f);
            tokenDefText.rectTransform.anchorMax = new Vector2(0.911f, 0.072f);
            tokenDefText.rectTransform.anchoredPosition = Vector2.zero;
            CardNumeralStyler.StyleCardNumeral(tokenDefText, CardNumeralStyler.SlotKind.StatSocket);

            // Ensure all child graphics inside fieldCardToken never block or split pointer raycasts on the slot
            foreach (var g in fieldCardToken.GetComponentsInChildren<Graphic>(true))
            {
                if (g != null) g.raycastTarget = false;
            }
        }

        public void SetStandbyPaused(bool paused)
        {
            if (standbyAnimator != null)
            {
                standbyAnimator.SetStandbyPaused(paused);
            }
        }

        /// <summary>
        /// Shakes and flashes only the live monster token artwork/frame (never tints the empty slot backdrop red),
        /// and cancels cleanly on monster death in ClearDisplay().
        /// </summary>
        public void PlayHitFlashAndShake(Color flashColor, float intensity = 10f)
        {
            if (hitFlashCoroutine != null)
            {
                StopCoroutine(hitFlashCoroutine);
                hitFlashCoroutine = null;
                ResetHitFlashVisuals();
            }

            if (fieldCardToken == null || !fieldCardToken.activeSelf || !gameObject.activeInHierarchy)
            {
                ResetHitFlashVisuals();
                return;
            }

            hitFlashCoroutine = StartCoroutine(HitFlashAndShakeRoutine(flashColor, intensity));
        }

        private System.Collections.IEnumerator HitFlashAndShakeRoutine(Color flashColor, float intensity)
        {
            float duration = 0.28f;
            float t = 0f;

            while (t < duration && fieldCardToken != null && fieldCardToken.activeSelf && currentMonsterInstance != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(1f - (t / duration));
                float offsetX = Mathf.Sin(t * 50f) * intensity * p;
                fieldCardToken.transform.localPosition = new Vector3(offsetX, 0f, 0f);

                if (tokenArtImage != null)
                {
                    tokenArtImage.color = Color.Lerp(Color.white, flashColor, p * 0.65f);
                }
                if (tokenFrameImage != null)
                {
                    tokenFrameImage.color = Color.Lerp(Color.white, flashColor, p * 0.70f);
                }
                yield return null;
            }

            ResetHitFlashVisuals();
            hitFlashCoroutine = null;
        }

        private void ResetHitFlashVisuals()
        {
            var slotBg = GetComponent<Image>();
            if (slotBg != null) slotBg.color = Color.clear;

            if (fieldCardToken != null)
            {
                fieldCardToken.transform.localPosition = Vector3.zero;
            }
            if (tokenArtImage != null)
            {
                tokenArtImage.color = (tokenArtImage.sprite != null)
                    ? Color.white
                    : (currentCardData != null ? MonsterArtLoader.GetEnvironmentAtmosphereColor(currentCardData.element) : Color.white);
            }
            if (tokenFrameImage != null)
            {
                tokenFrameImage.color = Color.white;
            }
        }

        private void EnsureEvoFlashOverlay()
        {
            if (evoFlashOverlay != null || fieldCardToken == null) return;
            Transform parent = tokenArtImage != null ? tokenArtImage.transform.parent : fieldCardToken.transform;
            var go = new GameObject("EvoFlashOverlay", typeof(RectTransform), typeof(Image));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            if (tokenArtImage != null)
            {
                var artRt = tokenArtImage.rectTransform;
                rt.anchorMin = artRt.anchorMin;
                rt.anchorMax = artRt.anchorMax;
                rt.anchoredPosition = artRt.anchoredPosition;
                rt.sizeDelta = artRt.sizeDelta;
                rt.SetSiblingIndex(tokenArtImage.transform.GetSiblingIndex() + 1);
            }
            else
            {
                rt.anchorMin = Vector2.zero;
                rt.anchorMax = Vector2.one;
                rt.offsetMin = Vector2.zero;
                rt.offsetMax = Vector2.zero;
            }

            evoFlashOverlay = go.GetComponent<Image>();
            evoFlashOverlay.raycastTarget = false;
            var burstSp = Resources.Load<Sprite>("UI/Marble/vfx_end_turn_sword_spark");
            if (burstSp != null)
            {
                evoFlashOverlay.sprite = burstSp;
                evoFlashOverlay.preserveAspect = true;
            }
            Material addMat = GetOrCreateSlotAdditiveMat();
            if (addMat != null) evoFlashOverlay.material = addMat;
            evoFlashOverlay.color = new Color(1f, 0.94f, 0.72f, 0f);
            go.SetActive(false);
        }

        private void StartEvolutionMorph(Sprite prevSprite, Sprite targetSprite, Color elemColor, int newStage)
        {
            if (!gameObject.activeInHierarchy || fieldCardToken == null || !fieldCardToken.activeSelf)
            {
                return;
            }

            if (evoMorphCoroutine != null)
            {
                StopCoroutine(evoMorphCoroutine);
                evoMorphCoroutine = null;
            }

            morphPendingTargetSprite = targetSprite;
            isMorphAnimating = true;

            // Fire additive battlefield shockwave & vortex synchronized to t=0.28s swap apex
            SpellVFXSystem.EnsureOnBattleCanvas()?.PlayEvolution(transform as RectTransform, elemColor, newStage);

            evoMorphCoroutine = StartCoroutine(EvolutionMorphRoutine(prevSprite, elemColor, newStage));
        }

        private System.Collections.IEnumerator EvolutionMorphRoutine(Sprite prevSprite, Color elemColor, int newStage)
        {
            EnsureEvoFlashOverlay();
            bool isApex = newStage >= 3;
            Color flashCol = isApex
                ? new Color(1.0f, 0.92f, 0.58f, 1f)
                : Color.Lerp(Color.white, elemColor, 0.25f);

            if (tokenArtImage != null && prevSprite != null)
            {
                tokenArtImage.sprite = prevSprite;
                tokenArtImage.color = Color.white;
            }

            if (evoFlashOverlay != null)
            {
                evoFlashOverlay.gameObject.SetActive(true);
                evoFlashOverlay.color = new Color(flashCol.r, flashCol.g, flashCol.b, 0f);
            }

            // Phase 1 (0.00-0.28s): Compress card inward with rapid trembling & rising blinding flash
            const float chargeDur = 0.28f;
            float t = 0f;
            while (t < chargeDur && fieldCardToken != null && fieldCardToken.activeSelf && currentMonsterInstance != null)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float p = Mathf.Clamp01(t / chargeDur);
                float easeIn = p * p;

                float scale = Mathf.Lerp(1.0f, isApex ? 0.78f : 0.84f, easeIn);
                fieldCardToken.transform.localScale = new Vector3(scale, scale, 1f);

                float vibAmp = easeIn * (isApex ? 5.5f : 3.5f);
                fieldCardToken.transform.localPosition = new Vector3(
                    Mathf.Sin(t * 78f) * vibAmp,
                    Mathf.Cos(t * 64f) * vibAmp * 0.6f,
                    0f);

                if (evoFlashOverlay != null)
                {
                    evoFlashOverlay.color = new Color(flashCol.r, flashCol.g, flashCol.b, Mathf.Pow(p, 1.4f) * 0.96f);
                }

                yield return null;
            }

            // Swap to Stage 2 / Stage 3 evolved artwork right at flash apex!
            if (tokenArtImage != null && morphPendingTargetSprite != null)
            {
                tokenArtImage.sprite = morphPendingTargetSprite;
                tokenArtImage.color = Color.white;
                tokenArtImage.preserveAspect = false;
                if (currentCardData != null)
                {
                    if (standbyAnimator == null)
                    {
                        standbyAnimator = tokenArtImage.gameObject.GetComponent<MonsterStandbyAnimator>();
                        if (standbyAnimator == null)
                            standbyAnimator = tokenArtImage.gameObject.AddComponent<MonsterStandbyAnimator>();
                    }
                    standbyAnimator.Configure(currentCardData, false);
                }
            }

            // Phase 2 (0.28-0.90s): Elastic overshoot pop + flash reveal fade
            float burstDur = isApex ? 0.65f : 0.52f;
            t = 0f;
            float peakScale = isApex ? 1.34f : 1.24f;
            while (t < burstDur && fieldCardToken != null && fieldCardToken.activeSelf && currentMonsterInstance != null)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float p = Mathf.Clamp01(t / burstDur);

                // Smooth damped elastic curve from peakScale down to 1.0
                float decay = Mathf.Exp(-5.2f * p);
                float scale = 1.0f + (peakScale - 1.0f) * decay * Mathf.Cos(p * Mathf.PI * 1.4f);
                fieldCardToken.transform.localScale = new Vector3(scale, scale, 1f);
                fieldCardToken.transform.localPosition = Vector3.zero;

                if (evoFlashOverlay != null)
                {
                    float flashAlpha = Mathf.Clamp01(1f - (p / 0.62f));
                    evoFlashOverlay.color = new Color(flashCol.r, flashCol.g, flashCol.b, flashAlpha * 0.98f);
                }

                yield return null;
            }

            if (fieldCardToken != null)
            {
                fieldCardToken.transform.localScale = Vector3.one;
                fieldCardToken.transform.localPosition = Vector3.zero;
            }
            if (evoFlashOverlay != null)
            {
                evoFlashOverlay.gameObject.SetActive(false);
            }
            isMorphAnimating = false;
            morphPendingTargetSprite = null;
            evoMorphCoroutine = null;
        }

        public void ClearDisplay()
        {
            if (hitFlashCoroutine != null)
            {
                StopCoroutine(hitFlashCoroutine);
                hitFlashCoroutine = null;
            }
            if (skillFeedbackCo != null)
            {
                StopCoroutine(skillFeedbackCo);
                skillFeedbackCo = null;
                if (fieldCardToken != null)
                {
                    fieldCardToken.transform.localScale = Vector3.one;
                    fieldCardToken.transform.localPosition = Vector3.zero;
                }
                if (tokenFrameImage != null) tokenFrameImage.color = Color.white;
            }
            if (evoMorphCoroutine != null)
            {
                StopCoroutine(evoMorphCoroutine);
                evoMorphCoroutine = null;
            }
            isMorphAnimating = false;
            morphPendingTargetSprite = null;
            lastMorphInstance = null;
            lastMorphStage = 0;
            if (evoFlashOverlay != null)
            {
                evoFlashOverlay.gameObject.SetActive(false);
            }
            if (fieldCardToken != null)
            {
                fieldCardToken.transform.localScale = Vector3.one;
            }
            if (skillCastHighlightCoroutine != null)
            {
                StopCoroutine(skillCastHighlightCoroutine);
                skillCastHighlightCoroutine = null;
            }
            isFlashingSkillCast = false;
            currentCardData = null;
            currentMonsterInstance = null;
            isHighlightedForSummon = false;
            isFlightHidden = false;
            if (tokenCanvasGroup != null) tokenCanvasGroup.alpha = 1f;
            isAbilityReady = false;
            isAbility2Ready = false;
            isSigilHovered = false;
            isSigil2Hovered = false;
            isTargetedForAbility = false;
            isTargetedForEmptySlot = false;
            isSelectedOnBoard = false;
            standbyAnimator?.ClearStandby();
            ResetHitFlashVisuals();
            if (auraRoot != null)
            {
                auraRoot.SetActive(false);
            }
            activeStatusOrbCount = 0;
            if (statusOrbsRoot != null)
            {
                statusOrbsRoot.SetActive(false);
            }
            HideAllGraphicStatusVfx();
            isMarchingActive = false;
            if (marchingStepsObj != null)
            {
                marchingStepsObj.SetActive(false);
            }
            if (traitBadgesRoot != null)
            {
                traitBadgesRoot.SetActive(false);
            }
            if (abilitySigilObj != null)
            {
                abilitySigilObj.SetActive(false);
            }
            if (abilitySigil2Obj != null)
            {
                abilitySigil2Obj.SetActive(false);
            }
            if (skillCastBadgeObj != null)
            {
                skillCastBadgeObj.SetActive(false);
            }
            if (targetReticleBadge != null)
            {
                targetReticleBadge.SetActive(false);
            }
            if (fieldCardToken != null)
            {
                fieldCardToken.SetActive(false);
            }
            if (summoningCircleImage != null)
            {
                summoningCircleImage.gameObject.SetActive(true);
                summoningCircleImage.color = new Color(0.88f, 0.92f, 0.98f, 0.50f);
            }
            if (innerRuneRingImage != null)
            {
                innerRuneRingImage.gameObject.SetActive(true);
            }
            if (slotAuraFlare != null)
            {
                slotAuraFlare.gameObject.SetActive(true);
                slotAuraFlare.color = new Color(0f, 0f, 0f, 0.14f);
            }
            if (slotFlareCore != null)
            {
                slotFlareCore.gameObject.SetActive(true);
            }
            if (slotNameText != null)
            {
                slotNameText.gameObject.SetActive(true);
            }
            var runeGlyph = transform.Find("RuneGlyph");
            if (runeGlyph != null) runeGlyph.gameObject.SetActive(true);
        }
    }

    public class AbilitySigilHoverRelay : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        public SlotView ownerSlot;
        [NonSerialized] public int skillIndex = 0;

        public void OnPointerEnter(PointerEventData eventData)
        {
            if (ownerSlot != null)
            {
                if (skillIndex == 1) ownerSlot.SetSigil2Hovered(true);
                else ownerSlot.SetSigilHovered(true);
            }
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            if (ownerSlot != null)
            {
                if (skillIndex == 1) ownerSlot.SetSigil2Hovered(false);
                else ownerSlot.SetSigilHovered(false);
            }
        }
    }
}
