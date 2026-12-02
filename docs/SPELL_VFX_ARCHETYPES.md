# Spell VFX — 12 Mechanic Families

The 300 spells in `cards_10000.json` are described by 46 `v2_ops_json` op kinds.
Instead of building 300 bespoke effects (cost, build size, visual noise), every spell maps
to one of **12 target-aware archetypes**, plus the per-card element colour and art.

| # | Archetype | Enum | Typical op kinds | Plays on |
|---|-----------|------|------------------|----------|
| 1 | Damage | `SpellVFXKind.Damage` | `dmg_single`, `cleave_enemy`, `dmg_random` | the struck enemy slot |
| 2 | Leader Strike | `SpellVFXKind.LeaderDamage` | `dmg_leader`, `burn_leader` | enemy commander panel |
| 3 | AoE Sweep | `SpellVFXKind.Aoe` | `aoe_enemy`, `aoe_all`, `aoe_ally` | every enemy slot in the row |
| 4 | Buff | `SpellVFXKind.Buff` | `buff_ally`, `buff_row`, `grant_keyword` | the buffed ally |
| 5 | Heal | `SpellVFXKind.Heal` | `heal_leader`, `heal_ally`, `heal_all` | the healed unit / leader |
| 6 | Draw | `SpellVFXKind.Draw` | `pure_draw`, `draw_filtered`, `copy_enemy_hand` | deck → player hand |
| 7 | Mana | `SpellVFXKind.Mana` | `temp_mana`, `gain_mana`, `ramp` | deck → aether crystal |
| 8 | Summon | `SpellVFXKind.Summon` | `spawn_tokens`, `revive_board`, `summon_random` | the empty slot that fills |
| 9 | Swap | `SpellVFXKind.Swap` | `swap_atk`, `swap_positions`, `steal_unit` | both affected slots |
| 10 | Counter | `SpellVFXKind.Counter` | `counter_spell`, `negate`, `reflect` | board centre seal |
| 11 | Execute | `SpellVFXKind.Execute` | `destroy_unit`, `execute_low_hp`, `sacrifice` | the destroyed unit |
| 12 | Utility | `SpellVFXKind.Utility` | `cleanse`, `silence`, `scry`, `shuffle` | board centre sweep |

## Layering

1. **Shared cast base** — caster flash + element colour + cast SFX. Always the same, so the
   player instantly recognises "a spell is being cast".
2. **Archetype layer** — the 12 effects above, positioned on the real target.
3. **Card accent** — element tint, damage/heal numbers, keyword text (`+3 ATK`, `EXECUTED`).

## Runtime API

```csharp
var ctx = new SpellVFXContext {
    caster = playerAvatarRect,
    target = targetSlotRect,
    deck   = playerDeckAnchor,
    hand   = playerHandRect,
    mana   = playerAetherTextRect,
    center = centerBoardRect,
    color  = elementColor,
    amount = "-9",
};
SpellVFXSystem.Instance.Play(SpellVFXKind.Damage, ctx);
```

All sprites are generated at runtime in `SpellVFXTextures` (glow, ring, star, shard, rune,
beam, slash, card, blade) and rendered through the additive `UI/SpellAdditive` shader.

## In-game gallery

Main menu → **SPELL VFX GALLERY**, battle top bar → **VFX**, or launch with
`MonsterCardGame.exe -vfxshot=N` (N = 0–11) to freeze one archetype for review.

Keys: `1–9 / 0 / - / =` select, `Space` play all, `Esc` exit.
