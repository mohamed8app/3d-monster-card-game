import json, os, sys, tempfile, torch
sys.path.insert(0, r"d:\deck game\Arena_Lab_V2")

from engine.battle_engine import get_card_db
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.deck_builder_v3 import (
    DeckBuilderV3,
    append_deck_archive,
    compute_league_diversity_metrics,
    validate_deck_40,
)
from engine.deck_synergy_net import (
    NUM_SPECS,
    DeckSynergyNet,
    load_synergy_net_compat,
    resolve_model_context_indices,
)
from engine.roster_40 import ROSTER_40
from trainer.deck_league_v3 import DeckLeagueConfigV3, GenerationalDeckLeagueV3
from trainer.meta_breaker_league import MetaBreakerConfig
from trainer.open_meta_league import OPEN_META_SPECS

db = get_card_db()

# 1. Open Meta 20 SPEC Mapping & Conditioning Differentiation
open_ids = [resolve_model_context_indices(f"open_{i:02d}", "Free")[0] for i in range(1, 21)]
assert len(set(open_ids)) == 20, f"Duplicate open_XX spec IDs: {open_ids}"
assert min(open_ids) >= 46 and max(open_ids) < NUM_SPECS, f"Out-of-range IDs: {open_ids}"

catalog = CardCatalogEncoderV3(db)
net = DeckSynergyNet(catalog)
# Give distinct non-zero spec_emb rows & spec_gate weights to verify conditioning path actually differentiates open_01 vs open_02
with torch.no_grad():
    torch.manual_seed(42)
    net.spec_emb.weight.normal_(0, 0.5)
    for p in net.spec_gate.parameters():
        p.normal_(0, 0.5)
net.eval()
b_open = DeckBuilderV3(OPEN_META_SPECS[0], db=db, seed=101)
sample_cands = list(b_open.legal_pool[:10])
tot1, _, syn1 = net.score_candidates_for_deck(b_open.deck, sample_cands, db, model_id="open_01", category="Free")
tot2, _, syn2 = net.score_candidates_for_deck(b_open.deck, sample_cands, db, model_id="open_02", category="Free")
diff_max = float(abs(syn1 - syn2).max())
assert diff_max > 1e-6, f"Conditioning did not differentiate open_01 vs open_02: diff={diff_max}"
print(f"[PASS 1] Open Meta 20 SPEC mapping: 20 unique IDs ({min(open_ids)}..{max(open_ids)}) | Synergy conditioning max diff={diff_max:.6f}")

# 2. Legacy Checkpoint Migration (NUM_SPECS 46 -> 68)
with tempfile.TemporaryDirectory() as td:
    legacy_ckpt = os.path.join(td, "legacy_46.pt")
    sd_old = {k: v.clone() for k, v in net.state_dict().items()}
    old_rows = sd_old["spec_emb.weight"][:46].clone()
    sd_old["spec_emb.weight"] = old_rows
    torch.save({"state_dict": sd_old, "generation": 5, "explore_rate": 0.30}, legacy_ckpt)

    net2 = DeckSynergyNet(catalog)
    info = load_synergy_net_compat(net2, legacy_ckpt)
    assert info["loaded"] is True
    assert any("46->68" in m for m in info["migrated_keys"]), f"Migration not recorded: {info}"
    assert torch.equal(net2.spec_emb.weight[:46], old_rows), "Legacy rows 0..45 were altered!"
    print(f"[PASS 2] Legacy Checkpoint Migration OK: {info['migrated_keys']} (rows 0..45 bit-exact)")

# 3. Package Swaps + 3-level card_trial_count + Single-card Swaps preserved
b_core = DeckBuilderV3(ROSTER_40[0], db=db, seed=202)
pkg3 = b_core.propose_package_swap(pkg_size=3)
ok3, msg3 = validate_deck_40(pkg3, ROSTER_40[0], db)
assert ok3, f"Invalid package swap deck: {msg3}"
labeled = b_core._generate_diverse_candidates_labeled(num_candidates=10, struggling=False)
kinds = {k for k, _ in labeled}
assert "package_swap" in kinds and "single_guided" in kinds, f"Missing expected operators: {kinds}"
b_core._record_card_trials(pkg3, card_perf={pkg3[0]: {"played": 2, "games": 2}}, card_context={pkg3[1]: {"played": 1}})
cov = b_core.discovery_coverage_summary()
assert cov["seen_in_candidate_count"] > 0 and cov["entered_match_count"] >= 2 and cov["impacted_match_count"] >= 2
print(f"[PASS 3] Package Swaps + single_guided + 3-stage card_trial_count OK: {cov}")

# 4. Settling min_gen_to_settle=6 & Auto-Unsettle with Hysteresis
cfg_l = DeckLeagueConfigV3()
assert cfg_l.min_gen_to_settle == 6, f"Expected min_gen=6, got {cfg_l.min_gen_to_settle}"
# Mock minimal league object to test auto_unsettle_on_meta_shift directly
class _MockLeague:
    cfg = cfg_l
    builders = {
        "m_drop_floor": DeckBuilderV3(ROSTER_40[0], db=db, seed=1),
        "m_small_sample": DeckBuilderV3(ROSTER_40[1], db=db, seed=2),
        "m_healthy": DeckBuilderV3(ROSTER_40[2], db=db, seed=3),
    }
for mb in _MockLeague.builders.values():
    mb.settled = True
    mb.settled_wr_pct = 53.0
mock_rows = [
    {"model_id": "m_drop_floor", "mean_wr_pct": 43.0, "base_games_count": 24, "settled": True},
    {"model_id": "m_small_sample", "mean_wr_pct": 40.0, "base_games_count": 6, "settled": True},
    {"model_id": "m_healthy", "mean_wr_pct": 52.0, "base_games_count": 24, "settled": True},
]
unsettled = GenerationalDeckLeagueV3.auto_unsettle_on_meta_shift(_MockLeague(), mock_rows)
assert unsettled == ["m_drop_floor"], f"Unexpected auto_unsettle result: {unsettled}"
assert not _MockLeague.builders["m_drop_floor"].settled
assert _MockLeague.builders["m_small_sample"].settled
assert _MockLeague.builders["m_healthy"].settled
print(f"[PASS 4] min_gen_to_settle=6 & Auto-Unsettle Hysteresis OK: unsettled={unsettled}")

# 5. Meta-Breaker 10 Stage-1 Discovery vs Stage-2 Confirmation
mb_cfg = MetaBreakerConfig()
assert mb_cfg.screen_pairs_per_opponent == 1 and mb_cfg.pairs_per_opponent == 4 and mb_cfg.exploit_confirm_pairs == 6
print(f"[PASS 5] Meta-Breaker 10 Confirmation Config OK: screen={mb_cfg.screen_pairs_per_opponent}p, confirm={mb_cfg.pairs_per_opponent}p, exploit_confirm={mb_cfg.exploit_confirm_pairs}p")

# 6. Diversity Metrics & Historical Best-Deck Archive
decks_20 = {s.model_id: DeckBuilderV3(s, db=db, seed=1000 + i).deck for i, s in enumerate(OPEN_META_SPECS)}
div = compute_league_diversity_metrics(decks_20, db)
assert div["models_count"] == 20 and div["effective_distinct_archetypes"] >= 15 and div["unique_cards_used"] > 200
with tempfile.TemporaryDirectory() as td:
    arch_p = os.path.join(td, "deck_archive_history.json")
    append_deck_archive(arch_p, 1, decks_20, {"open_01": {"elo": 1020.0}})
    append_deck_archive(arch_p, 2, decks_20, {"open_01": {"elo": 1045.0}})
    hist = json.load(open(arch_p, "r", encoding="utf-8"))
    assert len(hist) == 2 and hist[0]["generation"] == 1 and hist[1]["generation"] == 2
print(f"[PASS 6] Diversity Metrics & Archive OK: avg_sim={div['avg_deck_similarity_pct']}%, unique_cards={div['unique_cards_used']}, distinct_archetypes={div['effective_distinct_archetypes']}/20")

print("=== ALL 6 DECK BUILDER UNIT TESTS PASSED 100% ===")
