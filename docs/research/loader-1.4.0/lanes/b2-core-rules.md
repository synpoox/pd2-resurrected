> Superseded 2026-12-03: see ../README.md "Current scope". Kept as a record.

# Lane B2: core-rules plugin on D2RLoader 1.4.0-beta

Status: complete (static audit plus existing target/control logs). Audit only, no fixes. Revision: pd2-resurrected `next` 562385d9, toolkit 1c5ae85.
Installs: "target" (loader 1.4.0-beta, D2R 3.4.95032), "baseline" (loader 1.3.1-beta, D2R 3.3.93847), control slot (loader 1.3.1 on D2R 3.4.95032).

## 1. Rule inventory

Counts (scripted, comments stripped):

| Item | Count |
|---|---|
| Source files | 126 |
| Rules | 63 (5 of them RULE_N) |
| Slots | 70 (SrvDo 17, CltDo 16, MissileSrvHit 10, SrvSt 10, MissileSrvDmg 5, MissileCltHit 5, MissileCltDo 3, CltSt 2, MissileSrvDo 2) |
| Routes (srvdofunc 190) | 53 |
| InstallInlineHook | 26 |
| HookBySignature | 30 |
| RedirectCall | 44 |
| PatchWrite* | 27 |
| PatchBytes | 40 |
| MutationService calls | 59 |
| ScanUnique | 83 |
| VirtualProtect (own relays only) | 8 |
| Distinct `rva::` names | 170: 68 addresses (67 also have a signature entry), 98 offsets/constants, 4 byte strings |
| Distinct `sig::` names | 86 |

Parts (plugin.cpp): skills, arena, items, mercs, cube, stacks, prices, almanac, shrines, loot, sockets, summons, mercai (uses list), bosses (uses list). Not parts: relay reserve, merc gear.

### 1.1 Rules in install order

| Order | Rule | File |
|---|---|---|
| -150 | TempBuff | `skill/temp_buff.cpp` |
| -140 | Router | `skill_functions.cpp` |
| -130 | StrikeForAll | `skill_functions.cpp` |
| -120 | ReviveAuraEvent | `skill/revive_events.cpp` |
| -110 | Smite | `skill/holy_sword_smite.cpp` |
| -100 | ReviveDo | `skill/revive_events.cpp` |
| -90 | AllyBuff | `skill/ally_buff.cpp` |
| -80 | FendSplash | `skill/fend_splash.cpp` |
| -70 | SummonThink | `skill/summon_think.cpp` |
| -60 | Frenzy | `skill/frenzy.cpp` |
| -50 | Sacrifice | `skill/sacrifice.cpp` |
| -40 | Redemption | `skill/redemption.cpp` |
| -30 | DragonTalonKick | `skill/dragon_talon_kick.cpp` |
| -20 | Unsummon | `skill/unsummon.cpp` |
| -10 | MindBlast | `skill/mind_blast.cpp` |
| 10 | MonsterCurse | `skill/monster_curse.cpp` |
| 20 | ToHit | `skill/to_hit.cpp` |
| 30 | Leech | `skill/leech.cpp` |
| 40 | BaalWaveDelay | `skill/baal_wave_delay.cpp` |
| 50 | GoldCap | `skill/gold_cap.cpp` |
| 60 | MonsterLifePerPlayer | `skill/monster_life_per_player.cpp` |
| 70 | SacrificeHitFlag | `skill/sacrifice_hit_flag.cpp` |
| 80 | PortalStateTime | `skill/portal_state_time.cpp` |
| 90 | Whirlwind | `skill/whirlwind.cpp` |
| 100 | SkeletonKey | `skill/skeleton_key.cpp` |
| 110 | WhirlwindStart | `skill/whirlwind.cpp` |
| 120 | GrimWardCorpse | `skill/grim_ward_corpse.cpp` |
| 130 | PortalRoomClasses | `skill/portal_room_classes.cpp` |
| 140 | InfernoStart | `skill/inferno_start.cpp` |
| 150 | AuraChargeRate | `skill/aura_charge_rate.cpp` |
| 160 | MeleeReach | `skill/melee_reach.cpp` |
| 170 | SkillSequences | `skill/skill_sequences.cpp` |
| 180 | PetLeash | `skill/pet_leash.cpp` |
| 190 | QuestDropGame | `skill/quest_drop_game.cpp` |
| 200 | RunningDefense | `skill/running_defense.cpp` |
| 210 | SacrificeMissile | `skill/sacrifice_missile.cpp` |
| 220 | ChillingArmor | `skill/chilling_armor.cpp` |
| 230 | PortalTravel | `skill/portal_travel.cpp` |
| 240 | Decoy | `skill/decoy.cpp` |
| 250 | HungerCorpse | `skill/hunger_corpse.cpp` |
| 260 | KickBase | `skill/kick_base.cpp` |
| 270 | MonsterManaSteal | `skill/monster_mana_steal.cpp` |
| 280 | SheetToHit | `skill/sheet_to_hit.cpp` |
| 290 | UnlimitedBooks | `skill/unlimited_books.cpp` |
| 300 | WeaponDurability | `skill/weapon_durability.cpp` |
| 310 | StashGoldCap | `skill/stash_gold_cap.cpp` |
| 320 | BusyModeGate | `skill/busy_mode_gate.cpp` |
| 330 | SpinOnHit | `skill/spin_splash.cpp` |
| 340 | HolySwordParry | `skill/holy_sword_parry.cpp` |
| 350 | HitWindow | `skill/busy_mode_gate.cpp` |
| 360 | BladeSentinelRules | `skill/blade_sentinel.cpp` |
| 370 | Raven | `skill/raven.cpp` |
| 380 | BloodGolem | `skill/blood_golem.cpp` |
| 390 | HolyBoltHeal | `missile/holy_bolt.cpp` |
| 400 | GustCooldown | `skill/gust_cooldown.cpp` |
| 410 | PowerStrike | `skill/power_strike.cpp` |
| 420 | Taunt | `skill/taunt.cpp` |
| 430 | SlowMissiles | `skill/slow_missiles.cpp` |
| 440 | Thorns | `skill/thorns.cpp` |
| 450 | HydraFireball | `missile/hydra_fireball.cpp` |
| 460 | VoidKnightMissile | `skill/void_knight_missile.cpp` |
| 470 | UberCloakRestriction | `skill/uber_cloak_restriction.cpp` |
| 480 | DodgeNoMode | `skill/dodge_no_mode.cpp` |

### 1.2 Touchpoints per file

Feature is the file's first comment; skill files with only their name show their slots instead. Resolution: signature = found by scan (or cache on a known image); fixed RVA = `d2r::rva::` value valid only on the known image.

ï»¿| File | Part | Area | Rules (order) | Slots / routes | Feature | Native hooks | Patches | Resolution | SDK services / listeners |
|---|---|---|---|---|---|---|---|---|---|
| `almanac.cpp` | almanac | stash/items QoL |  |  | The Horadric Almanac (IR5, #240), in core-rules since #945. PD2's unlimited Tome of Identi |  | PatchWrite 1 | fixed RVA |  |
| `boss_aura.cpp` | bosses | auras |  |  | Aura-enchanted bosses pick their aura as PD2 does (#1830). | call redirect 2 | PatchWrite 1 | signature + fixed RVA |  |
| `buy_stacks.cpp` | stacks | vendor |  |  | PD2's vendor buy merge (#1916). 1.13c's buy (D2Game +0xbe640) sends a bought scroll into a | call redirect 4 |  | signature |  |
| `cube_rules.cpp` | cube | corruption/cube |  |  | PD2's corruption in one press (ProjectDiablo.dll 0x366f40; docs/research/items/ir6-cube-ru | inline 1 |  | fixed RVA (4 addr) | DataTable;GameRule;Inventory;Item;Lifecycle;Thread / DataTablesLoadedListener |
| `cube_stacks.cpp` | stacks | corruption/cube |  |  | PD2's stack-aware cube matching (ProjectDiablo.dll 0x364e30, #315). PD2 matches each input | inline 1 | Mutation 4 | signature + fixed RVA (1 addr) | Inventory;Item;Lifecycle;Mutation;Thread / GameplayEventListener |
| `gold_pickup.cpp` | items | stash/items QoL |  |  | Gold picks itself up near the player, as in PD2 (#1863). | inline 1 |  | signature |  |
| `item/books.cpp` | items | procs/item effects |  |  | PD2's per-hand stat sum and the unlimited books' item spell entries. |  | Mutation 4 | none (callbacks only) | Mutation |
| `item/charms.cpp` | items | procs/item effects |  |  | Charm rows: a charm works only in the inventory's lower four rows (#358, #1358). |  |  | fixed RVA (3 addr) |  |
| `item/crushing_blow.cpp` | items | procs/item effects |  |  | Crushing blow, open wounds and deep wounds (IR3): PD2's hit events in place of D2R's. |  | Mutation 4 | none (callbacks only) | Mutation |
| `item/curses.cpp` | items | curses/states |  |  | Curses: curse resistance, max curses, Dark Pact and the boss curse (docs/research/items/ir |  |  | fixed RVA (3 addr) |  |
| `item/dye_tint.cpp` | items | item gen/affixes |  |  | Item dye tint: PD2's transform_dye recolours the item sprite (#1529). | sig ItemColor/HdItemDraw; call redirect 1 |  | signature + fixed RVA (1 addr) |  |
| `item/equip.cpp` | items | procs/item effects |  |  | Skill while equipped, phasing and zero-charge skills (docs/research/items/ir7-equipped-ite |  |  | signature + fixed RVA (2 addr) |  |
| `item/gem_lists.cpp` | items | item gen/affixes |  |  | Gem and rune magic lists (#2279): free the list InventoryRemove detaches, so D2Common's st | inline 1 |  | signature |  |
| `item/map_items.cpp` | items | item gen/affixes |  |  | Maps (cmap): never magic, stack by stats (#1415, #1326). | sig MagicAffixMaker |  | signature + fixed RVA (2 addr) |  |
| `item/ormus.cpp` | items | procs/item effects |  |  | Ormus' Robes: properties func 25, a random sorceress skill on cast (docs/research/items/p1 |  |  | fixed RVA (1 addr) |  |
| `item/patches.cpp` | items | procs/item effects |  |  | Byte patches and small hooks: telekinesis, shrine potions, freeze, chill, stun, curse leng | call redirect 2 | PatchBytes 7; Mutation 8 | signature | Mutation |
| `item/replenish.cpp` | items | procs/item effects |  |  | Replenish charges (IR5). |  |  | none (callbacks only) |  |
| `item/strikes.cpp` | items | procs/item effects |  |  | Critical and deadly strike, op bases and the life steal cap (IR3, docs/research/items/ir3- |  | PatchBytes 2 | fixed RVA (4 addr) | DataTable;Thread |
| `item/thunk_hooks.cpp` | items | procs/item effects |  |  | Hook helpers: swap a D2RLoader thunk slot, redirect a relay call. | call redirect 1 | PatchWrite 1; Mutation 4 | signature + fixed RVA | Mutation |
| `item_prices.cpp` | prices | vendor |  |  | PD2's vendor and gamble prices (#1539, #1625, docs/research/items/item-prices.md). D2R's p | sig ItemIsSellable/ItemPrice; call redirect 1 | PatchBytes 2 | signature | DataTable |
| `item_rules.cpp` | items | procs/item effects |  |  | PD2's item rules for Ormus' Robes (docs/research/items/p12-ormus-robes.md): | inline 8; sig PierceRoll/ClientPierceRoll/ItemsCanMerge/ItemMaker | PatchWrite 2 | signature | Lifecycle / DataTablesLoadedListener |
| `loot_rules.cpp` | loot | item gen/affixes |  |  | PD2's item generation and loot rules (IR8, #243): | inline 4; call redirect 1 | Mutation 18 | signature + fixed RVA (1 addr) | DataTable;Inventory;Item;Mutation;Thread |
| `merc_ai.cpp` | mercai | summons/companions |  |  | PD2's changes to the mercenary AI (#1803): monai row 61 Hireable, every hireling. ProjectD | sig MercThink; call redirect 1 | PatchBytes 1 | signature |  |
| `merc_rules.cpp` | mercs | summons/companions |  |  | PD2's hireling rules (UR3, #201): | inline 1; sig PetIcon | PatchWrite 1; Mutation 4 | signature | DataTable;Lifecycle;Mutation / DataTablesLoadedListener |
| `missile/amazon.cpp` | skills | damage |  |  | W6 Amazon group: Exploding Arrow's spread (shit 63) and Multiple Shot's pierce falloff (dm |  |  | none (callbacks only) |  |
| `missile/bounce.cpp` | skills | damage |  |  | Double Throw's bouncing missiles and Psychic Hammer's chain falloff (shit 66, dmg 21, dmg  |  |  | fixed RVA (2 addr) |  |
| `missile/client_hits.cpp` | skills | damage |  |  | Client hits around the hit point (W17) and the assassin charge-up finishers' client missil |  |  | fixed RVA (1 addr) |  |
| `missile/fragments.cpp` | skills | damage |  |  | Blade Fury's fragment (W32) and Blessed Hammer (W20). |  |  | fixed RVA (5 addr) |  |
| `missile/hit_effects.cpp` | skills | damage |  |  | State on hit (shit 61), bolt splash (shit 62) and the uber immolation arrow (shit 64). |  |  | fixed RVA (1 addr) |  |
| `missile/holy_bolt.cpp` | skills | damage | HolyBoltHeal (390) | MissileSrvHit 70 | Holy Bolt, Fist of the Heavens' bolts and Holy Nova: PD2's srvhit 7 heal, here shit 70 (#2 |  |  | signature + fixed RVA (1 addr) |  |
| `missile/hydra_fireball.cpp` | skills | damage | HydraFireball (450) |  | Sorceress Hydra fireball pierce: PD2's srvhit 1 kill rule, for the Hydra's fireball only ( |  | PatchWrite 1 | signature + fixed RVA (1 addr) |  |
| `missile/potions.cpp` | skills | damage |  |  | Throwing potions (shit 68, chit 72). |  |  | fixed RVA (2 addr) |  |
| `missile/return_missiles.cpp` | skills | damage |  |  | Split Throw's return missiles (shit 65, sdo 46, cdo 78). |  |  | fixed RVA (1 addr) |  |
| `missile/summons.cpp` | skills | summons/companions |  |  | Summon-on-hit missiles (shit 67) and Rathma's bone spear (dmg 18). |  |  | none (callbacks only) |  |
| `missile_functions.cpp` | skills | damage |  |  | Split Throw's return missiles: PD2 missile pSrvHitFunc 65 on the thrown rows, pSrvDoFunc 3 |  |  | none (callbacks only) |  |
| `plugin.cpp` | (plugin) | plugin |  |  | core-rules: PD2's engine rules (skill and hit functions, cube ops, item rules, server hook |  |  | none (callbacks only) | Lifecycle / DataTablesLoadedListener |
| `shrine_rules.cpp` | shrines | shrines |  |  | PD2's shrine rules in D2R (#1143, docs/research/w37-server-rules.md "Gem shrine"). D2R doe | inline 1 | PatchWrite 2 | signature + fixed RVA |  |
| `skill/ally_buff.cpp` | skills | auras | AllyBuff (-90) |  | (helpers) |  | PatchWrite 1 | signature + fixed RVA |  |
| `skill/aura_charge_rate.cpp` | skills | auras | AuraChargeRate (150) |  | An aura reaching a unit in state 18 (`skill_move`, Charge and Lucion Dash) does not refres | call redirect 1 |  | signature |  |
| `skill/baal_wave_delay.cpp` | skills | monsters/encounters | BaalWaveDelay (40) |  | Baal's throne: a wave comes 125 frames after Baal's taunt, as in PD2 (#2014). |  | PatchBytes 1 | signature |  |
| `skill/blade_sentinel.cpp` | skills | damage | BladeSentinelRules (360) |  | (helpers) |  | PatchWrite 1 | signature + fixed RVA |  |
| `skill/blood_golem.cpp` | skills | summons/companions | BloodGolem (380) |  | (helpers) | call redirect 1 |  | signature |  |
| `skill/blood_warp.cpp` | skills | damage |  | SrvSt 80, CltSt 63; route BloodWarp | (skill functions, see slots) |  |  | fixed RVA (1 addr) |  |
| `skill/busy_mode_gate.cpp` | skills | damage | BusyModeGate (320), HitWindow (350) |  | (helpers) | inline 1 | PatchWrite 3 | fixed RVA (4 addr) |  |
| `skill/charge.cpp` | skills | damage |  | SrvSt 72, SrvDo 180 | (skill functions, see slots) |  |  | fixed RVA (1 addr) |  |
| `skill/charge_up.cpp` | skills | damage |  | SrvDo 184, SrvDo 185, SrvDo 186, SrvDo 181, CltDo 127, CltDo 128; route TigerStrike, FistsOfFire, CobraStrike, ClawsOfThunder, BladesOfIce, RoyalStrike, RakanothStrike | (skill functions, see slots) |  |  | fixed RVA (3 addr) |  |
| `skill/chilling_armor.cpp` | skills | reflect | ChillingArmor (220) |  | Chilling Armor's bolt starts at the attacker, as in PD2 (#2017). |  | PatchBytes 1 | signature |  |
| `skill/death_nova.cpp` | skills | damage |  | CltDo 125; route DollMeteor, RathmaDeath, LucionDeath1, LucionDeath2, LucionDeath3, LucionDeath4 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/decoy.cpp` | skills | summons/companions | Decoy (240) |  | Decoy (Dopplezon, srvdo 49) on a controller and after a rejoin (#2068). |  | PatchWrite 1 | signature + fixed RVA (1 addr) |  |
| `skill/desecrate.cpp` | skills | damage |  | CltDo 121; route Desecrate | (skill functions, see slots) |  |  | fixed RVA (3 addr) |  |
| `skill/dodge_no_mode.cpp` | skills | damage | DodgeNoMode (480) |  | (helpers) | sig StartMode |  | signature |  |
| `skill/double_throw.cpp` | skills | damage |  | SrvDo 183, CltDo 116 | (skill functions, see slots) |  |  | fixed RVA (1 addr) |  |
| `skill/dragon_flight.cpp` | skills | damage |  | SrvDo 178 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/dragon_talon_kick.cpp` | skills | damage | DragonTalonKick (-30) |  | (helpers) | call redirect 1 | PatchBytes 1 | signature |  |
| `skill/fend_splash.cpp` | skills | damage | FendSplash (-80) |  | (helpers) |  | PatchWrite 1 | signature + fixed RVA (1 addr) |  |
| `skill/find_bash.cpp` | skills | damage |  | SrvSt 82, CltSt 62; route Bash, UberTalicBash | (skill functions, see slots) |  |  | fixed RVA (7 addr) |  |
| `skill/fire_claws.cpp` | skills | damage |  | SrvDo 175, CltDo 110 | (skill functions, see slots) |  |  | fixed RVA (1 addr) |  |
| `skill/frenzy.cpp` | skills | damage | Frenzy (-60) |  | (helpers) | call redirect 2 |  | signature |  |
| `skill/gold_cap.cpp` | skills | stat calc | GoldCap (50) |  | The inventory gold cap is a flat 5,000,000 at every level, as in PD2 (#2027). |  | PatchBytes 1 | signature |  |
| `skill/grim_ward_corpse.cpp` | skills | summons/companions | GrimWardCorpse (120) |  | Grim Ward takes corpses without the monstats2 `soft` flag too, as in PD2 (#2019). | call redirect 2 |  | signature |  |
| `skill/gust_cooldown.cpp` | skills | damage | GustCooldown (400) |  | Twister/Tornado shorten Gust's running cooldown by Param6 frames (#2222, PD2 srvdo 118). | sig GustSrvDo118/GustCltDo68/GustCltDo69 |  | signature |  |
| `skill/gust_hunger.cpp` | skills | damage |  | ; route Gust, Hunger | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/holy_light.cpp` | skills | damage |  | SrvDo 176 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/holy_sword_parry.cpp` | skills | damage | HolySwordParry (340) |  | (helpers) | sig AvoidRoll |  | signature + fixed RVA (5 addr) |  |
| `skill/holy_sword_smite.cpp` | skills | damage | Smite (-110) | SrvSt 73, SrvSt 75 | (skill functions, see slots) | inline 1 | PatchWrite 1 | fixed RVA (5 addr) |  |
| `skill/hunger_corpse.cpp` | skills | summons/companions | HungerCorpse (250) |  | Hunger and fenris rage take corpses without the monstats2 `soft` flag on the client too, a | call redirect 1 |  | signature |  |
| `skill/inferno.cpp` | skills | damage |  | SrvDo 182, CltDo 111 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/inferno_start.cpp` | skills | damage | InfernoStart (140) |  | Inferno and Arctic Blast fire their PD2 line again when the channel goes on (#2024). | call redirect 1 |  | signature |  |
| `skill/kick_base.cpp` | skills | damage | KickBase (260) |  | The kicks' base damage is PD2's (#2051): the unit's damage stats, not the skill's. | sig kick fill; call redirect 1 |  | signature + fixed RVA (1 addr) |  |
| `skill/leap.cpp` | skills | damage |  | SrvDo 172, CltDo 115 | (skill functions, see slots) |  |  | fixed RVA (7 addr) |  |
| `skill/leech.cpp` | skills | damage | Leech (30) |  | Life and mana leech take PD2's reductions (#2009). | sig HitEvents; call redirect 1 |  | signature |  |
| `skill/lucion_client.cpp` | skills | damage |  | CltDo 113, CltDo 114 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/lucion_kit.cpp` | skills | damage |  | ; route LucionNova, LucionDash, LucionPunish | (skill functions, see slots) |  |  | fixed RVA (1 addr) |  |
| `skill/melee_reach.cpp` | skills | damage | MeleeReach (160) |  | Melee reach (#1977): PD2 widens 1.13c's in-reach test by who owns the attacker. Decoded fr | sig UnitInReach; call redirect 1 |  | signature |  |
| `skill/melee_splash.cpp` | skills | damage |  | ; route ProcSplashDamage, GolemSplash, SkeletonSplash | (skill functions, see slots) |  |  | fixed RVA (2 addr) |  |
| `skill/mind_blast.cpp` | skills | damage | MindBlast (-10) |  | (helpers) | call redirect 2 | PatchBytes 2 | signature |  |
| `skill/monster_curse.cpp` | skills | curses/states | MonsterCurse (10) |  | Monster curse cast (#2003): PD2's srvdo 112 (ProjectDiablo.dll 0x103b02d0, PD2.gpr; 0x103b | call redirect 1 |  | signature |  |
| `skill/monster_kits.cpp` | skills | monsters/encounters |  | SrvDo 173, CltDo 126, SrvSt 83, SrvDo 177, SrvDo 179; route TorajanBossNest | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/monster_life_per_player.cpp` | skills | stat calc | MonsterLifePerPlayer (60) |  | Monster life per extra player: +70% each (70, 140 ... 490% for players 2-8), as in PD2 (#2 |  | PatchBytes 1 | signature |  |
| `skill/monster_mana_steal.cpp` | skills | stat calc | MonsterManaSteal (270) |  | A monster's mana steal and the Mana Burn boss mod take PD2's scales (#1995). | call redirect 2 | PatchBytes 1 | signature |  |
| `skill/novas.cpp` | skills | damage |  | CltDo 120, SrvDo 187; route Combustion, FingermageBossNova, RathmaTeethNova, RathmaOuterNova, RathmaPacman, LeoricSummonNova, ZharMiniBossCombustion | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/pet_leash.cpp` | skills | summons/companions | PetLeash (180) |  | PD2's pet leash before every think (#1989) and its mercenary follow rework (#1926). | call redirect 1 | PatchBytes 1 | signature |  |
| `skill/poison_dagger.cpp` | skills | burn/poison |  | CltDo 122; route PoisonDagger, PoisonDaggerSpiderBoss | (skill functions, see slots) |  |  | fixed RVA (1 addr) |  |
| `skill/portal_room_classes.cpp` | skills | maps/endgame | PortalRoomClasses (130) |  | Rooms: our map, uber and Zhar portals count as portals when their room is freed, as in PD2 |  | PatchBytes 3 | signature |  |
| `skill/portal_state_time.cpp` | skills | maps/endgame | PortalStateTime (80) |  | Portals: the just-portaled state (state 102) lasts 15 frames, as in PD2 (#2022). |  | PatchBytes 2 | signature |  |
| `skill/portal_travel.cpp` | skills | maps/endgame | PortalTravel (230) |  | Portals: the act-quest check of a portal's destination covers every portal class, and obje |  | PatchBytes 1 | signature |  |
| `skill/power_strike.cpp` | skills | damage | PowerStrike (410) |  | Power Strike family, srvst 10 (#2224): ProjectDiablo.dll 0x103b5dd0. |  | PatchWrite 1 | signature + fixed RVA |  |
| `skill/quest_drop_game.cpp` | skills | maps/endgame | QuestDropGame (190) |  | A quest drop stops for everyone once the quest is done in the game (#2023). | call redirect 3 |  | none (callbacks only) |  |
| `skill/raven.cpp` | skills | summons/companions | Raven (370) |  | (helpers) | call redirect 1 |  | signature |  |
| `skill/redemption.cpp` | skills | summons/companions | Redemption (-40) |  | (helpers) | call redirect 1 |  | none (callbacks only) |  |
| `skill/revive_events.cpp` | skills | summons/companions | ReviveAuraEvent (-120), ReviveDo (-100) |  | (helpers) |  | PatchWrite 2 | fixed RVA (4 addr) |  |
| `skill/royal_fire.cpp` | skills | damage |  | CltDo 123; route RadamentBossRoyalFire, LucionRoyalFire | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/running_defense.cpp` | skills | stat calc | RunningDefense (200) |  | A running player keeps their defense, as in PD2 (#2074). |  | PatchBytes 1 | signature |  |
| `skill/sacrifice.cpp` | skills | damage | Sacrifice (-50) |  | (helpers) | call redirect 2 | PatchBytes 1 | signature + fixed RVA (2 addr) |  |
| `skill/sacrifice_hit_flag.cpp` | skills | damage | SacrificeHitFlag (70) |  | Sacrifice's self-hit takes the caster's damage reduction, as in PD2 (#2018). |  | PatchBytes 1 | signature |  |
| `skill/sacrifice_missile.cpp` | skills | damage | SacrificeMissile (210) |  | Sacrifice's missile kills follow PD2's rule (#2043): a missile kill explodes only when the | sig MissileDamage/AreaApply |  | signature |  |
| `skill/sheet_to_hit.cpp` | skills | damage | SheetToHit (280) |  | The character sheet's chance to hit is PD2's (#2048), the same Pd2Chance the server roll u |  | PatchBytes 4 | signature |  |
| `skill/skeleton_key.cpp` | skills | stash/items QoL | SkeletonKey (100) |  | Skeleton Key Unlimited (#2030): PD2 sends 1.13c D2Game's key use (+0xd4140: the first type | sig KeyUse |  | signature |  |
| `skill/skill_sequences.cpp` | skills | damage | SkillSequences (170) |  | PD2's shorter player sequences: Jab 13/16/18 frames, Inferno 8, Arctic Blast 8, Blade Fury | sig SequenceLookup; call redirect 2 |  | signature |  |
| `skill/slow_missiles.cpp` | skills | monsters/encounters | SlowMissiles (430) |  | Slow Missiles skips prime evils (#2219). PD2 srvdo 6 (PD2.gpr 0x103ae7c0), callback 0x1036 | sig SlowMissilesApply |  | signature |  |
| `skill/slow_prime_evil.cpp` | skills | procs/item effects |  |  | Slow does not slow the prime evils, as in PD2 (#2004). |  |  | none (callbacks only) |  |
| `skill/spin_splash.cpp` | skills | damage | SpinOnHit (330) |  | (helpers) |  |  | signature + fixed RVA (1 addr) |  |
| `skill/splash_start.cpp` | skills | damage |  | SrvSt 78 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/split_throw.cpp` | skills | damage |  | SrvDo 189, CltDo 118; route MultipleShot, MultipleShotProc, TraitorBossStunSpear | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/stash_gold_cap.cpp` | skills | stash/items QoL | StashGoldCap (310) |  | Stash gold as in PD2 (#2118): the personal stash and the whole shared stash each hold up t |  | PatchBytes 3 | signature |  |
| `skill/static_field.cpp` | skills | damage |  | ; route StaticField, MercStaticField, StaticFieldProc | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/summon_think.cpp` | skills | summons/companions | SummonThink (-70) |  | (helpers) |  | Mutation 4 | signature + fixed RVA (4 addr) | Mutation |
| `skill/taunt.cpp` | skills | curses/states | Taunt (420) |  | Taunt affects every eligible unit around the caster (PD2 srvdo 71, #2221). |  | PatchWrite 1 | signature + fixed RVA |  |
| `skill/teleport.cpp` | skills | damage |  | ; route Teleport, Blink, LucionBlink, MonBloodwarp | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/temp_buff.cpp` | skills | curses/states | TempBuff (-150) | SrvSt 79 | (skill functions, see slots) |  |  | signature |  |
| `skill/thorns.cpp` | skills | reflect | Thorns (440) |  | PD2 event 6, ProjectDiablo.dll 0x10346140 (#2226), replacing D2R 93847's physical-only 0x5 | sig ThornsUnitEvent; call redirect 2 | PatchWrite 1 | signature |  |
| `skill/to_hit.cpp` | skills | damage | ToHit (20) |  | PD2's to-hit chance (#2010): ProjectDiablo.dll 0x10304e70 (installed; PD2.gpr 0x10304e60), |  | PatchBytes 1 | signature |  |
| `skill/uber_cloak_restriction.cpp` | skills | monsters/encounters | UberCloakRestriction (470) |  | (helpers) |  | Mutation 4 | signature | Mutation |
| `skill/uber_diab_run.cpp` | skills | monsters/encounters |  | SrvSt 71 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/unlimited_books.cpp` | skills | stash/items QoL | UnlimitedBooks (290) |  | Navigator/Almanac skill picker (#2124). D2R's item-skill resolvers reject the books' ubru  | sig UnlimitedBookClientSkill/UnlimitedBookServerSkill |  | signature |  |
| `skill/unsummon.cpp` | skills | summons/companions | Unsummon (-20) |  | (helpers) |  | PatchWrite 1 | signature + fixed RVA |  |
| `skill/vengeance.cpp` | skills | damage |  | SrvDo 174; route Joust | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/void_knight_missile.cpp` | skills | damage | VoidKnightMissile (460) |  | Void knights fire their own DoomKnightMissile variant (#2231). |  | PatchWrite 1 | signature + fixed RVA |  |
| `skill/walls.cpp` | skills | damage |  | CltDo 119; route Firestorm, DiabWall, UberDiabWall, FingermageBossDiabWall, KanemithFirestorm | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill/weapon_durability.cpp` | skills | damage | WeaponDurability (300) |  | Leap Attack and Blade Shield do not wear the weapon (#2155). | call redirect 1 | PatchBytes 2 | signature |  |
| `skill/whirlwind.cpp` | skills | damage | Whirlwind (90), WhirlwindStart (110) |  | Whirlwind hit rate (#2015): PD2 replaces 1.13c's hit timer (D2Game +0x26e40, called at +0x | inline 1; sig WhirlwindHitDelay | PatchWrite 1 | signature |  |
| `skill/wolves.cpp` | skills | summons/companions |  | SrvSt 77 | (skill functions, see slots) |  |  | none (callbacks only) |  |
| `skill_functions.cpp` | skills | damage | Router (-140), StrikeForAll (-130) | MissileSrvHit 65, MissileSrvDo 46, MissileCltDo 78, MissileSrvHit 66, MissileSrvDmg 21, MissileSrvHit 63, MissileSrvDmg 20, MissileSrvHit 61, MissileSrvHit 62, MissileSrvHit 64, MissileCltHit 66, MissileCltHit 71, MissileCltDo 79, MissileCltHit 67, MissileSrvDmg 22, MissileSrvDo 47, MissileCltDo 80, MissileSrvHit 69, MissileCltHit 68, MissileSrvDmg 19, MissileSrvHit 67, MissileSrvDmg 18, MissileSrvHit 68, MissileCltHit 72 | PD2 skill functions (skills.txt srvdofunc / cltdofunc / srvstfunc / cltstfunc) in D2R's fr |  | PatchWrite 2 | fixed RVA (1 addr) |  |
| `socket_rules.cpp` | sockets | item gen/affixes |  |  | Socketed gems and runes apply their gems.txt mods once (#450). | inline 1; sig SocketInsert; call redirect 1 |  | signature + fixed RVA (1 addr) | DataTable;Inventory;Item;Lifecycle;Network;Thread / GameplayEventListener |
| `stash_stacks.cpp` | stacks | stash/items QoL |  |  | PD2's stacks in the RotW stash tabs (Gems, Materials, Runes; #1537). A tab slot is one ite | sig StashTabDeposit |  | signature + fixed RVA (2 addr) |  |
| `summon_ai.cpp` | summons | summons/companions |  |  | PD2's changes to the ShadowMaster summon AI (#1790): monai row 106, used by the Valkyrie,  | inline 4 | Mutation 5 | signature | Mutation |

## 2. Touchpoints by engine area

How install works (fact):

- Every engine change goes through the loader's MutationService or the plugin-common helpers:
  - `PatchWriteU64` into the skill and missile function tables (empty slot required).
  - `RedirectCall`: an E8 call pointed at a VirtualAlloc relay.
  - `PatchBytes`.
  - `HookBySignature` / `InstallInlineHook`, which check the entry bytes first.
  - Thunk slot swaps.
- `VirtualProtect` is called only on the plugin's own relay pages (8 calls), never on the game image.
- Every engine part checks the image first (Â§3).
- (a) to (d) below: (a) does loader 1.4.0 change the area, (b) does a native 1.4.0 API cover it, (c) mandatory fix or optional modernization, (d) semantic equivalence and double-apply risk.

### 2.1 Skill and missile function tables, router (part `skills`)
70 slots, 53 routes, 63 rules. The skill table slots are fixed RVAs (`d2r::rva::*Table`).
- (a) Fact: on target the part is off because of the image guard (Â§3), so nothing is installed. No change to the tables is known. Hypothesis: same layout, since all 12 signature-found hook RVAs in core-rules/core-ui/core-maps match control.
- (b) No native API for skill function tables.
- (c) Mandatory: unblock the guard (B2-01). Then `core-rules installs failed` must show no "slot not empty": a 1.4.0 loader that fills a slot itself would be refused, not double-applied.
- (d) The empty-slot check rules out silent double-apply for slots. Rel32 rule CI-SDK-01: core-rules' RedirectCall source is inside the image, but the target is a VirtualAlloc relay. Â§7 of the index says such a target is "not a valid Rel32 target" for the loader's patch API. Fact: on control (1.3.1) the same redirects install 140/140. Untested on 1.4.0 (B2-08).

### 2.2 Crushing blow, open wounds, slow, item effects (`item/crushing_blow.cpp`, `skill/slow_prime_evil.cpp`)
They hide D2RCore's event-16, open-wounds and slow nodes from D2RCore's dispatch, through relays at two HitEvents call sites.
- (a) Yes: CI-LOG-01 (D2RCore lock) and CI-SDK-19/22 move crushing blow, open wounds and item effects into the loader's own dispatch. Our code reads D2RCore's node layout, and Q2 (which functions 1.4.0 replaces) is open.
- (b) Yes: `CrushingBlowEvent` (set amount or cancel per Origin), `ItemEffectEvent` (Skip for handlers 1-40), prime evil mark.
- (c) Mandatory review once the guard is open, because the hidden nodes may no longer exist in the same form. Moving to the CombatService is the clean fix.
- (d) Risk: if 1.4.0 dispatches through its own path and our hide misses it, crushing blow applies twice (D2R's and PD2's). Note that the CombatService runs on the host only.

### 2.3 Thorns and reflect (`skill/thorns.cpp`)
- (a) Yes: CI-LOG-05 "duplicate Thorns fixed", CI-SDK-22 reflected damage (handlers 6/10/11/12).
- (b) Yes: `ReflectedDamage` lets you set damage and flags before they apply.
- (c) Required check. Our entry hook on 0x44d570 (by signature) still finds its bytes on target, but the part is off. Modernization: move to ReflectedDamage.
- (d) Risk: the loader's thorns fix plus our replacement of handler 6 could double-apply, or cancel out.

### 2.4 Curses and timed states (`item/curses.cpp`, `skill/taunt.cpp`, `monster_curse`, `temp_buff`)
- (a) NewStateList 0x433d20 has a D2RCore entry (fact from the code comment). 1.4.0 adds TimedStateEvent.
- (b) Partly. TimedStateEvent runs after the resistance and immunity checks. PD2's curse resistance (stat 557) and max curses (421) need the call made without those checks (`ApplyUngated`), so the API covers only part of it.
- (c) Keep our hook (optional modernization only for the duration part).
- (d) Low double-apply risk. The 32-bit stat clamp (CI-LOG-05, Q9) could change curse resistance values only if they overflow.

### 2.5 Burn and poison (`skill/poison_dagger.cpp`)
- (a) Yes: CI-LOG-05 "poison/burn regen updated". Fact: the `PoisonApply` and `PoisonApplyHook` signatures are not found on target (cache RVAs 0x4518c0 and 0x4518c9). core-rules does not use them (grep: users are in core-events and `plugin/common/pd2_engine.h`, lane B1), so poison_dagger is affected only by the guard.
- (b) Yes: TimedStateEvent for poison (state 2) and burn (state 115), value = damage per frame.
- (c) Guard only for core-rules. Optional: move PD2 poison stacking to TimedStateEvent.
- (d) The changed native regen may alter poison damage totals next to PD2 rules (untested).

### 2.6 Stat calc (strikes op bases, `running_defense`, `sheet_to_hit`, `monster_life_per_player`, `monster_mana_steal`, `gold_cap`)
- (a) No known change, except the 32-bit clamp (CI-LOG-05).
- (b) StatService (CI-SDK-24, ABI 5) provides a rule per stat id with dependencies.
- (c) Optional modernization. It needs an ABI 5 build; the pin is ABI 4.
- (d) None today.

### 2.7 Auras (`boss_aura.cpp`, `ally_buff`, `aura_charge_rate`)
- (a) Yes. Fact: target log says "boss aura pick FAILED (umod 30 table entry is not a loader thunk)". The umod 30 entry is no longer a `ff 25` jmp into the loader, so 1.4.0 handles the boss aura pick elsewhere. This part has no image guard of its own (it uses signatures), so it is the one rule that actually ran on target.
- (b) Yes: Encounters `decideAura` (CI-SDK-24, CI-SDK-25), ABI 5 only.
- (c) Mandatory: move to decideAura (B2-02).
- (d) Fact from boss_aura.cpp: PD2 gives the second aura from its own list and forces Conviction for monster 704 and Fanaticism for Lord De Seis. Whether decideAura can return a second aura, and the level clamp(mlvl/7,1,13), must be checked. With `aura_enchanted_selection = "3.1"` the callback also runs (CI-SDK-25).

### 2.8 Monsters, encounters, prime evils (`slow_missiles`, `baal_wave_delay`, `uber_diab_run`, `uber_cloak_restriction`)
- (a) CI-LOG-05: only the last Uber Ancient drops loot (a loot rule, not ours). `uber_diab_run` (and decoy, whirlwind) use `PathSetTargetXY`, which is not found on target (cache RVA 0x342a50).
- (b) The prime evil mark replaces our own prime evil class lists (low value).
- (c) Mandatory for uber_diab_run (re-sign). The rest is optional.
- (d) None.

### 2.9 Summons and mercenaries (`summon_ai`, `merc_ai`, `merc_rules`, merc gear)
- (a) Fact: on target mercai is off because RecordOffsets has no signature (cache only). Merc gear installed (MercEquipServer 0x472c2d, MercEquipClient 0x159f0d). CI-LOG-04 adds "drop old merc equipment on hire".
- (b) No API for summon AI.
- (c) Mandatory: RecordOffsets needs a cache for the new image, or a signature (B2-04). Check the merc gear option against our merc gear code.
- (d) Possible double handling of a hired merc's old gear (ours plus the native option).

### 2.10 Items: loot, sockets, cube and corruption, prices, stacks, shrines, almanac
- (a) CI-LOG-05: item stat ranges, `item_percent_stat_fix`, Identify limit removed. CI-LOG-14: crash fixes for rare affixes.
- (b) No direct API, apart from the Identify limit (native) versus the unlimited books rule and the almanac.
- (c) Guard only. Corruption (cube_rules) uses 4 fixed addresses and an inline hook; check after the guard.
- (d) Unlimited books: the native change makes our patch redundant, not harmful (hypothesis).

### 2.11 Gold (`gold_pickup.cpp`, `stash_gold_cap.cpp`, `gold_cap`)
- (a) CI-LOG-04: native gold pickup range, and shared stash gold per tab (default 2.5M).
- (b) Yes, as options, not as an API.
- (c) Decide: keep our rules and leave the native options at default, or drop ours.
- (d) Risk: two caps or two ranges on the same value. Which one wins is untested (B2-06).

### 2.12 Maps and portals (`portal_room_classes`, `portal_state_time`, `portal_travel`, `quest_drop_game`)
- (a) No change known. CI-SDK-21 TownChanged is new.
- (b) TownChanged could replace town checks; not needed.
- (c) Guard only.
- (d) None.

### 2.13 Plugin-level (relay reserve, part table)
- (a) CI-LOG-13 (startup, separate crash reporter) and CI-LOG-14 (renderer pool 48 MiB).
- (b) None.
- (c) See B2-07.
- (d) Fact: `HoldRelayReserve` takes 16 x 64 KB above the image on load and frees them at DataTablesLoaded. The off-file cannot turn it off.

## 3. Image guard (ADR 0004) and signature scanner on 1.4.0

### Facts from the target log (core-rules.log of the run at 10:26, target mod's log folder)
- The guard reads the PE TimeDateStamp of the in-process image: "image 0x69a774a9 (expects 0x6ab3782c, MISMATCH...)".
- Bind: "engine addresses: 361/367 on image 0x69a774a9 (0 from the build cache)". Not resolved:
  - `DamageTypeStepSlot`, `RecordOffsets` (no signature, known builds only).
  - `PoisonApply`, `PoisonApplyHook`, `SpawnCheatKey`, `PathSetTargetXY` (signature not found).
- All parts without a `uses` list (skills, arena, items, mercs, cube, stacks, prices, almanac, shrines, loot, sockets, summons) log "off: game image differs from the one this plugin was built for".
- mercai is off (uses RecordOffsets). bosses ran and failed (Â§2.7). Merc gear and the relay reserve are not parts, and they installed.
- Control (Slot4, loader 1.3.1 on D2R 3.4.95032): image 0x6ab3782c, 367/367 from the cache, every part fully installed (skills 140/140, items 27/27, bosses 1/1, mercai 5/5 ...).
- aa-settings-host, the first PD2R plugin to load, logs the same four missing signatures. The misses therefore come from the image, not from core-rules.
- No file on disk carries 0x69a774a9:

| File | Target | Slot4 (control) | Baseline |
|---|---|---|---|
| D2RLoader.exe | 0x6b0f6e7a | 0x6ab3782c | 0x6ab3782c |
| D2R_loader.dll | 0x6ac7f135 | 0x6ac7f135 | 0x6a28b82d |
| D2RCore.dll | 0x6b0f6e5b | 0x6ab37824 | 0x6ab37824 |
| D2R.exe | 0x6ad81202 | 0x6ad81202 | 0x6a6b96a4 |

### Reading (hypotheses, for A2 and R)
- H1. The image the plugin sees is the loader's rebuilt or remapped game image. Its header stamp is set by 1.4.0, not by D2R.exe. Under 1.3.1 it equals D2RLoader.exe's stamp (0x6ab3782c); under 1.4.0 it is 0x69a774a9, which matches no file.
- H2. The code layout is unchanged apart from loader-owned regions: 361 signatures resolve, and the 12 hook RVAs we can compare are identical to control. The four misses are functions the 1.4.0 loader patched or replaced (Q2, CI-LOG-05 poison/burn). Proving this needs the 361 scanned RVAs compared with Cache6ab3782c (request R1).
- The scanner behaves as designed: fail-closed, no crash, a clear log line per miss. ADR 0004 holds, so the result is "everything off" and not wrong behaviour. Player impact is still total: no PD2 skill, item or loot rule is active.
- Fixed RVAs: core-rules reads 68 addresses through `d2r::rva::X`; 67 of them also have a signature entry. Under the guard these are safe only on a known image. A new cache for 0x69a774a9, built from a scan, keeps the same safety.

### What a fix needs (no fix done here)
1. Decide whether 0x69a774a9 is one stable stamp per loader build. If so, add `Cache69a774a9` (toolkit signatures.h) once R1 shows the layout matches.
2. Add the new stamp to `build_guard` ExpectedImage handling.
3. Re-sign PathSetTargetXY (core-rules) and the three B1 misses, and give RecordOffsets and DamageTypeStepSlot values for the new image.

Log lines to check after any change:
- "MISMATCH: engine parts off"
- "<part> off: game image differs..."
- "engine addresses: n/367"
- "skipped X: n matches"
- "slot not empty"
- "FAILED ("
- console `core-rules installs failed`

## 4. Compatibility table

| Area / part | Classification | Evidence | Confidence |
|---|---|---|---|
| Whole plugin (parts skills ... summons) | confirmed broken (off by guard) | target core-rules.log "off: game image differs" | high |
| bosses (boss aura pick) | confirmed broken | "umod 30 table entry is not a loader thunk" | high |
| mercai | confirmed broken (off) | RecordOffsets unresolved | high |
| merc gear | partially functional | installed at 0x472c2d / 0x159f0d; behaviour next to CI-LOG-04 untested | medium |
| relay reserve | at risk | held on target; startup crash in render context, link unproven | low |
| Skill/missile slots, router (once guard open) | no static incompatibility found (untested) | same hook RVAs as control; slot-empty check | medium |
| RedirectCall to VirtualAlloc relays | at risk | CI-SDK-01 / Â§7 Rel32 rule | medium |
| Crushing blow, open wounds, slow on prime evils | at risk (double-apply) | CI-LOG-01, CI-SDK-19/22, D2RCore node hiding | medium |
| Thorns | at risk (double-apply) | CI-LOG-05 duplicate Thorns fix, CI-SDK-22 handler 6 | medium |
| Curses | no static incompatibility found (untested) | NewStateList hook; TimedStateEvent covers only part | medium |
| decoy, whirlwind, uber_diab_run (PathSetTargetXY) | confirmed broken (signature missing) | PathSetTargetXY not found | high |
| Poison dagger | no static incompatibility found (untested) | guard only; native regen changed (CI-LOG-05) | medium |
| PoisonApply, SpawnCheatKey | not used by core-rules (B1 scope) | grep | high |
| Stat calc rules | no static incompatibility found (untested) | StatService optional | medium |
| Gold pickup, stash gold cap | at risk (conflict with native options) | CI-LOG-04 | medium |
| Unlimited books, almanac | superseded (partly) | CI-LOG-05 Identify limit removed | medium |
| Loot, sockets, cube/corruption, prices, stacks, shrines, maps | no static incompatibility found (untested) | guard only | medium |
| Build against pin 03a5af9 (ABI 4) | no static incompatibility found (untested) | loader accepts ABI 2-5 | medium |

## 5. Runtime requests for lane R
In order of value. None needs an out-of-town fight unless stated.
1. **R1 image and layout.** On target, dump the 361 scanned RVAs (the plugin-common sig_dump_test, or core-rules.log "found X at") and diff them with Cache6ab3782c. Read the image PE header stamp at 0x140000000 and compare it with D2RLoader.exe. Expect equal RVAs except the four misses.
2. **R2 crash bisect.** Two monitor reports at 17:25:57 and 17:26:20 UTC show "unexpected process exit", 0xCFFFFFFF, at "Initializing runtime render context". Start target with core-rules removed, then with only core-rules, to see whether the relay reserve or the plugin set is involved.
3. **R3 test build with the guard open** (orchestrator decision; a scratch build, not a fix). Run `core-rules installs failed` and expect 0 failures and no "slot not empty".
4. **R4 double-apply checks.** Crushing blow on a monster with a known life value (use `core-events life <pct> unit <id>`), and thorns damage, compared with control.
5. **R5 boss aura.** Spawn aura-enchanted bosses and check the second aura from PD2's list (out of town, owner's or PD2 Resurrected rules).
6. **R6 corruption.** `core-events corrupt` and the cube corruption recipe.
7. **R7 summons.** Valkyrie and Revive behaviour (summon think).
8. **R8 map event.** `core-events event <word>`.
9. **R9 gold.** Gold pickup range and stash gold per tab against the native options.

## 6. Findings
Fact and hypothesis are labelled. Change-index IDs are given where one applies; the image stamp change itself is not in the index yet.

**B2-01. Image guard turns the whole plugin off on 1.4.0.** Severity: critical. Confidence: high.
- Files: `plugin/core-rules/plugin.cpp` (Bind, InstallAll); toolkit `shared/plugin-common/src/build_guard.h`, `signatures.h`, `parts.cpp`.
- Fact: the in-process image stamp is 0x69a774a9, but the plugin expects 0x6ab3782c. Every unguarded part is off; 361/367 signatures were found with 0 from the cache.
- Root cause: the 1.4.0 loader presents a new game-image stamp (not indexed; related to Q2 and CI-LOG-13). Hypothesis H1/H2 in Â§3.
- Player impact: none of PD2R's skill, item, loot, cube, socket, price or shrine rules run. The game plays like vanilla plus the other plugins.
- Fix: after R1, add a cache and an expected stamp for 0x69a774a9.

**B2-02. Boss aura pick fails: umod 30 is no longer a loader thunk.** Severity: high. Confidence: high.
- Files: `plugin/core-rules/boss_aura.cpp`.
- Fact: "boss aura pick FAILED (umod 30 table entry is not a loader thunk)".
- Root cause: CI-SDK-24/25. 1.4.0 owns aura selection through Encounters decideAura.
- Player impact: aura-enchanted bosses get the loader's aura pick, not PD2's (no Conviction or Fanaticism special cases).
- Fix (mandatory): move to `decideAura`, which needs an ABI 5 build. Check the second-aura semantics and the level clamp.

**B2-03. PathSetTargetXY signature missing on the new image.** Severity: high. Confidence: high.
- Files: `skill/decoy.cpp`:73, `skill/whirlwind.cpp`:81/123/163, `skill/uber_diab_run.cpp`:51/53. The other three misses (PoisonApply, PoisonApplyHook, SpawnCheatKey) are used only outside core-rules (B1).
- Fact: not found on target (cache RVA 0x342a50); aa-settings-host shows the same four misses.
- Root cause: hypothesis: the loader patches or replaces that function (Q2).
- Player impact: those rules stay off even after B2-01 is fixed.
- Fix: re-sign PathSetTargetXY (or take its RVA from the new cache once R1 confirms it).

**B2-04. mercai is off: RecordOffsets is cache-only.** Severity: medium. Confidence: high.
- Files: `merc_ai.cpp`, `plugin.cpp` (MercAiUses).
- Fact: "off" because RecordOffsets is unresolved (it has no signature); the same holds for DamageTypeStepSlot.
- Root cause: the same as B2-01.
- Player impact: PD2 mercenary AI is missing.
- Fix: the new cache covers it. Optional: a signature for RecordOffsets.

**B2-05. Item event node hiding depends on D2RCore internals.** Severity: high once B2-01 is fixed. Confidence: medium.
- Files: `item/crushing_blow.cpp`, `skill/slow_prime_evil.cpp`, `skill/thorns.cpp`, `item/curses.cpp`.
- Fact: they hide or replace D2RCore dispatch nodes and handlers.
- Root cause: CI-LOG-01, CI-SDK-19/22, CI-LOG-05 (duplicate Thorns fix), Q2.
- Player impact (hypothesis): crushing blow or thorns applied twice or not at all.
- Fix: modernize to CrushingBlowEvent, ItemEffectEvent Skip and ReflectedDamage. Curses keep their hook. Verify with R4.

**B2-06. Native gold options overlap our gold rules.** Severity: low. Confidence: medium.
- Files: `gold_pickup.cpp`, `stash_gold_cap.cpp`.
- Root cause: CI-LOG-04.
- Player impact: two pickup ranges or caps; which one wins is unknown.
- Fix: decide on one owner; R9.

**B2-07. Startup crash at render context init; core-rules involvement unproven.** Severity: critical if linked. Confidence: low.
- Files: `plugin.cpp` (HoldRelayReserve).
- Fact: two exits with 0xCFFFFFFF at "Initializing runtime render context". The relay reserve held 16 blocks from 0x1464B0000, just above the image (size 0x3E30000).
- Root cause: unknown; candidates are CI-LOG-13 and CI-LOG-14 (renderer pool).
- Player impact: the game does not start.
- Fix: R2 bisect first.

**B2-08. Rel32 redirects to VirtualAlloc relays versus the 1.4.0 Rel32 rule.** Severity: medium. Confidence: medium.
- Files: 44 `RedirectCall` sites (see the CSV).
- Fact: the target is a relay outside the image. CI-SDK-01 / index Â§7 says the target must be inside the image.
- Hypothesis: the rule binds only the loader's own Rel32 patch API. If MutationService now enforces it, those redirects fail in R3.
- Fix: route through in-image code caves or the loader's API, if R3 shows failures.

**B2-09. Unlimited books / almanac partly superseded.** Severity: low. Confidence: medium.
- Fact: CI-LOG-05 removes the Identify limit.
- Player impact: none, the result is the same.
- Fix (optional): drop the patch after R3.

Open questions: Q2 (functions the loader replaces), Q9 (stat clamp), and whether 0x69a774a9 is stable for all 1.4.0 installs.

Evidence files beside this document: `b2-core-rules-files.csv`, `-rules.csv`, `-slots.csv`, `-routes.csv`, `-rvas.csv` (repo-relative paths only).
