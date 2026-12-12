# Trinity — Blockhouse: Guard Dog & Escape Route Analysis

Derived from disassembly of TRINITY.DAT (TRINITY.txt).

## TL;DR — this whole encounter is a death trap, not a puzzle to solve

**Every escalation path in this location — waking the dog, breaking the searchlight (dog present *or* already gone), and simply being caught standing at the Blockhouse when the world clock hits tick 27 — funnels into the same "surrounded by MPs" sequence, and that sequence is an unconditional kill**, not a capture/chase scare. Traced the chain all the way through:

```
0x3B6E0 ("surrounded by a dozen MPs") → 0x3B714 ("dragged off to meet... the Lieutenant...
  obliterated by a multigigaton atomic blast, along with much of the state of New Mexico")
  → 0x3B804 → 0x28C40 (Trinity's death handler — moves player to object #439 "The River")
```

`0x3B6E0` has no branch that avoids this — every caller of it (`0x1D4B8`, `0x21894`, `0x21F14`, `0x26914`, `0x26DA4`, `0x271D4`, `0x3B4E4`) reaches it unconditionally once invoked. So the only real "solution" here is **avoidance**: don't wake the dog, don't throw anything at the searchlight, and don't be standing in room #174 specifically when G99 reaches 27. See "Waking the Dog," "Breaking the Searchlight," and "Scripted Dog Recall" below for the corrected per-path detail (earlier drafts of this file incorrectly treated several of these as safe or as mere capture/chase).

**Also: no score is attached to any of the dog/searchlight/recall escalation paths.** Trinity's score global is **G9A**, incremented only via the shared helper `0x146DC` ("`[Your score just went up by N points...]`"), called from exactly 28 addresses game-wide. None of them fall inside the dog handler (`0x214B0`–`0x21930`), the Blockhouse room handler (`0x26DA4`–`0x26EDx`), the searchlight/MP-capture/death chain (`0x3B224`–`0x3B824`), or the scripted recall (`0x1D390`–`0x1D590`). Waking the dog, breaking the light, and the recall event are all either flavor or death — zero points either way. There **is** a genuine 3-point roadrunner puzzle elsewhere (the steel-key trick, see below) — just not tied to any of these death-trap paths.

## Does subduing the dog open the route around the blockhouse?

**No — not causally.** The `SOUTHWEST` exit from Outside Blockhouse (#174) that lets you go around the building is gated purely by the global game clock, **G99**:

```
26EC9 JG G99 0x1B [FALSE] 0x26ED7      ; if G99 > 27, exit succeeds (goes to room 529)
26ED7 PRINT "Another look at the shepherd encourages you not to go that way."
26EFF RFALSE
```

Nothing about the dog's attributes, sleep state, or attention is ever tested here — only `G99 > 0x1B (27)`. The flavor text blames the shepherd, but mechanically the block is a clock check.

Separately, at the *exact* moment **G99 == 0x1B (27)**, a scripted event fires (routine `0x1D390`, guarded by `JE G99 0x18 0x1B 0x1C`) that narrates a flare/signal going up and has the dog's handler call it away — `"...{It's }time{, }Wolf!~ calls a voice"` — followed by `REMOVE_OBJ OBJECT391`: the dog is unconditionally deleted from the room, regardless of anything the player has done to it.

So the dog leaving and the SW route opening are **both side effects of the same clock tick (27)**, not one causing the other. Any attempt to "subdue" the dog directly (petting past the wake-check, feeding it, sicing the roadrunner on it, attacking it) either has no lasting effect or actively risks the same guard/searchlight capture sequence as accidentally waking it — none of it changes whether SW is open. If it looked like subduing the dog opened the path, that's because both events lined up at the same in-game time.

**But this only applies to the movement gate, not to the whole location.** The three "Blockhouse" objects aren't uniformly related to each other:

| Pair | Related? |
|---|---|
| Dog (#391) ↔ Blockhouse (#73) | **No.** The blockhouse's own handler (`0x3B224`) only does generic "no windows/doors visible" and enter/climb checks — it never references the dog. It's just the building the dog happens to be chained to. |
| Dog (#391) ↔ Searchlight (#570) | **Yes, and both routes end the same way.** Waking the dog triggers the searchlight/MP-capture/death chain, and — as detailed below — the searchlight's own "break it" interaction checks the dog's presence but only to pick the flavor text; either way it ends in the identical death sequence. |
| Dog (#391) ↔ SW exit | **No** (see above) — purely the G99 clock. |

## Object References

| Object | Description | Notes |
|--------|-------------|-------|
| #391   | German shepherd | vocab: dog, watchdog, shepherd, mutt, pooch, canine, animal, hellhound, alexis, wolf; Attributes 16, 26, 46, 47 |
| #174   | Outside Blockhouse | the room; New Mexico Trinity-test-site prologue area |
| #73    | blockhouse | dog is chained to this ("a chain of the type used to moor ocean liners") |
| #570   | searchlight | same room; sweeps the road when the dog wakes |
| #376   | roadrunner | wandering companion/animal; Parent = 0 until lured out with the bag of crumbs |
| #402   | bag of crumbs | lures/feeds the roadrunner |
| #10    | your hand | bare-hand attack text |
| #35    | your foot | kick attack text |

Objects #391, #73, and #570 are all siblings under parent #174 (`Next` chain: 570 → 73 → 391).

## Blockhouse (#174) Room Exits

| Direction (prop) | Destination | Gate |
|---|---|---|
| NORTH (63) | Object 497 | unconditional |
| NE (62) | Object 544 | unconditional |
| EAST (61) | Object 132 | unconditional |
| SE (60) | Object 132 | unconditional |
| SOUTH (59) | Object 529 | unconditional |
| WEST (57) | Object 529 | unconditional |
| **NW (56)** | **Object 497** (same as N) | unconditional — `0x26EB4`: "You skirt around the [blockhouse]." Always works, dog or no dog. |
| **SW (58)** | **Object 529** (same as S/W) | **PER routine `0x26EC8`: `G99 > 0x1B (27)` only.** Below that, blocked with "Another look at the shepherd encourages you not to go that way." |

So there are *two* "go around the blockhouse" directions: **NW always works** (flavored as skirting around it), while **SW only opens once the story clock passes tick 27** — the same tick where the dog is scripted to leave.

Room properties #33 and #28 both store `0x0187` (391 decimal — the dog's object number) as a generic "guard present" pointer; both are zeroed (`PUT_PROP OBJECT174 PROPERTY33/28 0x00`) in the same routine that removes the dog, right before `REMOVE_OBJ OBJECT391`.

## Dog's Handler (prop #50, routine `0x214B0`)

Called on essentially any verb aimed at the dog.

### 1. Name-calling gag
If the parsed noun matched a synonym of "hellhound"/"alexis"/"wolf", or the word "hell" was used, it jumps straight to `0x17BDC` (a canned rebuke) and returns — bypasses all normal handling.

```
CALL_VS 0x11294 ("hellhound","alexis",WOLF) -> -(SP)
JZ (SP)+ [FALSE] 0x214C9
CALL_2S 0x112FC ("hell") -> -(SP)
JZ (SP)+ [TRUE] 0x214CF
CALL_1S 0x17BDC -> -(SP)
RET 0x02
```

### 2. First-contact flag
`SET_ATTR OBJECT391 ATTRIBUTE24` — marks the dog as "dealt with" once any interaction happens.

### 3. Long description (gated by global **G5F**)
If G5F is unset, prints the full flavor text and returns:

> "You're looking at a hundred and ten pounds of hard, flea-bitten muscle, leashed to the blockhouse [#73] with a chain of the type used to moor ocean liners. Good thing it's sleeping."

### 4. Verb dispatch (global **G8B** = current verb, **G6D** = direct object)

| Verb code(s) | Behavior |
|---------------|----------|
| `0x51` | "The sleeping animal exhibits no interest." (generic inert response, e.g. ASK/TELL) |
| `0x4D`, `0x54` | `INSERT_OBJ G6D → OBJECT174`: "You deposit [item] under the sleeping dog's nose." (feed/give/put) |
| `0x92`, `0xBC` | `INSERT_OBJ G6D → room`: "…falls short of its target by several feet." (throw — always a comic miss) |
| unmatched | falls through to the same long description as step 3 |

### 5. Wake-check tables
`SCAN_TABLE` against global table **G9F** (16 entries), then a second inline set of verb codes (`0xC0/0xAD/0xA7`, `0x66/0x74/0x7F`, `0x7B/0x7E`) — these catch touch/pet/stroke-type verbs.

- If ATTRIBUTE23 already set on the dog (reuses the same "awake/running" bit the Kensington Gardens lemmings group uses) → `0x21794`: "curls its lip and rumbles… But you didn't wake it up… this time." (near-miss, stays asleep)
- If not set → `0x217E8`, the real wake sequence (see below).

### 6. Attack verbs (`0x65`, `0x31`, `0x32`, `0x1A`, `0x64`)
Always harmless, regardless of weapon:

> "Boldly, fearlessly, you march up to the dozing shepherd and draw back [your hand (#10) / your foot (#35), kick / held weapon] to deal the sleeping monster a mighty blow… But the dog snorts a bit in its sleep, and you bravely scurry backwards several dozen yards."

Weak held weapons (checked via `GET_PROP GDD PROPERTY47 < 3`) get an extra snarky aside: "(or as mighty a blow as you can expect from [weapon])". **GDD** holds the attack instrument (bare hand/foot/held item).

### 7. Smell/bathe verbs
- `0x55` → "…slobbers gently in its sleep."
- `0xAB` → "…could use a bath. Any volunteers?"

Both harmless.

### 8. Unconditional wake (`0x95`)
One verb code calls `0x217E8` directly with no sleep check at all — this action wakes the dog no matter what.

### 9. Fallback
`SCAN_TABLE` against global table **GCB** (79 entries): if matched, "A second look at the sleeping brute" + paddr text (global **G63**); otherwise falls through to the default library response.

## Waking the Dog (`0x217E8` → `0x21894`) — always fatal

```
PRINT "[dog] lifts a heavy eyelid"
... (flavor via 0x217DC / 0x22040)
PRINT "It peers at you for a moment, yawns and drifts back to sleep. ...
       A set of long, white fangs snaps together, an inch shy of your
       left leg. Looks as if sleepytime is over."
CALL_1S 0x21894
```

`0x21894` unconditionally escalates into the base's guard/searchlight/death chain — there is no branch out of it:

| Routine | Effect |
|---------|--------|
| `0x3B438` | "…a commotion worthy of an American Kennel Club convention." |
| `0x3B464` | "Hold it!" — you raise your hands |
| `0x3B49C` | A guard's silhouette in the searchlight glare: "You… you some kinda spy or somethin'?" |
| `0x3B6E0` | "Within moments you're surrounded by a dozen MPs, armed and trigger-happy." |
| `0x3B714` | "They... drag you off to meet... the Lieutenant, who'll deal with you... right after a very important test is concluded. But the Lieutenant never appears. Minutes later, he's obliterated by a multigigaton atomic blast, along with..." |
| `0x3B804` | "...much of the state of New Mexico." → `CALL 0x28C40` |
| `0x28C40` | Trinity's death handler — moves the player to object #439, "The River" |

So `0x21894` isn't a capture/chase scare, it's the game's death sequence. These same routines are also invoked from the **room's own per-turn handler** (`0x26DA4`, object #174 prop #50) and the **searchlight's own handler** (`0x3B290`, object #570 prop #50) — confirming the dog, the searchlight, and the guard patrol are one integrated (and uniformly lethal) stealth encounter, not independent events.

## Breaking the Searchlight (Object #570, routine `0x3B290`)

The searchlight has its own independent interaction set, separate from the dog's:

| Verb code(s) | Behavior |
|---|---|
| `0x3E` | "[Searchlight]'s powerful beam slices over your head, towards a point on the northeast [horizon]." (ambient, examine-adjacent) |
| `0x3F`, `0x42` | "The glare makes your eyes hurt." (look at/into it) |
| `0x92` (THROW ... AT), `0xBC` (THROW ... OVER) | see below |
| other | `SCAN_TABLE` against **GCB**; if matched → "[it]'s out of your reach."; otherwise default library response |

### Where you have to be

Object #570's `Parent` is #174 (Outside Blockhouse), and routine `0x3B290` never tests `GAE` (current room) anywhere in it. There's no separate "hidden vantage point" or alternate room this works from — by ordinary object scoping, the searchlight simply isn't referenceable at all unless you're standing in room #174 itself. Same room the dog and blockhouse are in; no special positioning beyond that.

### `AT` vs `OVER` — this is the part I missed the first time

Both throw-type verbs (`0x92`/`0xBC`) reach the same entry gate (global **G5F** must be nonzero, same flag that gates the dog's long description, or you just get "out of your reach"), and both print the same "You pitch [item] {over/at} " flavor line — **but only `0x92` (AT) ever reaches the weight check that can actually break the light**:

```
JE G8B 0x92 0xBC [FALSE] → out of reach     ; must be a throw at all
...
JE G6D <protected-object list> [TRUE] → "…falls short and…" (see below — always a miss)
JE G8B 0xBC [FALSE] 0x3B343                 ; if verb is OVER (0xBC):
  → "…It disappears behind the blockhouse." — clean miss, weight never even checked
                                              ; only verb AT (0x92) falls through to:
GET_PROP G6D PROPERTY48 -> value
JG value 0x02 [FALSE] → "It skitters off the rim and slides harmlessly" (too light)
                       → "The powerful beam of [searchlight] flickers and dies" (breaks it)
```

So `THROW <object> OVER SEARCHLIGHT` can **never** break it, no matter how heavy the object — it just sails behind the blockhouse. You specifically need `THROW <object> AT SEARCHLIGHT`, and that object needs `PROPERTY48 > 2`.

### Objects that always miss, regardless of weight

Before the weight check even runs, a hardcoded list of object numbers is checked (`JE G6D 0x39 0x8E 0x14 [TRUE]`, `JE G6D 0x08 0x0192 0x01B4 [TRUE]`, `JE G6D 0x0178 0x1B [FALSE] → else falls into the same miss text`) — objects #8 (slip of cardboard), #20 (burial shroud), #57, #142, #376 (the roadrunner), #27 (the lemming), #402 (bag of crumbs), #436 all "fall short" unconditionally. This reads as a shared "protected/plot-critical or living object" safety list reused elsewhere in the game, not something scene-specific — but it does mean you can't solve this by throwing your companion animals (or the crumbs meant to feed them) at the light even if they're otherwise heavy enough.

### Candidate objects (checked against PROPERTY48)

Only weight (`PROPERTY48 > 2`) is tested — no other property matters. Checked a few obvious candidates in the disassembly:

| Object | PROPERTY48 | Heavy enough? | Actually reachable at the Blockhouse? |
|---|---|---|---|
| Walkie-talkie (#60) | `5` | Yes | **Yes** — starts in "Underground" (#87), same zone (Parent #88) as the Blockhouse; also the object the "'Damn!' curses..." line specifically calls out |
| Lantern (#357) | `4` | Yes | **Likely** — sits in a different "Underground" chamber (#131), also Parent #88, same connected zone as #87 and Cliff Edge (#43) |
| Axe (#83, "silver axe") | `7` | Yes | **No** — Parent #408, tied to a different chapter's puzzle entirely |
| Umbrella (#549, "parrot's umbrella") | `7` | Yes | **No** — belongs to the old woman NPC (#567) in an unrelated location/reality |
| Steak knife (#393) | `2` | **No** (exactly at the threshold, fails) | n/a |

### What happens to the thrown object

This is asymmetric, and it matters: whether you keep the object depends on whether you succeeded.

```
THROW X OVER searchlight (miss, verb 0xBC)          → CALL 0x110CC → REMOVE_OBJ(X)   ; gone for good
THROW X AT searchlight, too light (≤2)               → CALL 0x110CC → REMOVE_OBJ(X)   ; gone for good
THROW X AT searchlight, heavy enough (>2) — breaks it → no REMOVE_OBJ / no relocation call at all
```

`0x110CC` is the routine that actually deletes the object (`REMOVE_OBJ`, defaulting its argument to `G6D` when called with none). Both failure paths (the clean "OVER" miss, and the "too light" bounce) call it — the object is genuinely destroyed/lost, consistent with the flavor text ("disappears behind the blockhouse," "slides off the rim"). The **success** path — breaking the light with `AT` and a heavy-enough object — never calls it and never repositions the object either. Since nothing changes its parent, it simply stays wherever it was (i.e. still in your inventory). **Fail, and you permanently lose the item. Succeed, and you keep it.**

### Breaking the light is never safe — the dog only picks the flavor text before the same death

Assuming `AT` + a heavy-enough object gets past both checks, what happens after the light dies depends on whether the dog is still there — but **both branches end in the identical MP-capture/death chain** (`0x3B464` → `0x3B49C` → `0x3B6E0` → `0x3B714` → `0x3B804` → `0x28C40`, see "Waking the Dog" above). Traced both:

```
→ "The powerful beam of [searchlight] flickers and dies"
→ CALL 0x393C4                              ; (a shared "did anyone notice" check)
→ sometimes: "'Damn!' curses [a voice on] the walkie-talkie."
→ JIN OBJECT391 OBJECT174 [FALSE] 0x3B3F3   ; is the dog still here?
```

- **Dog still present** → "As your eyes adjust to the gloom, you hear a deep, menacing growl. You turn and find yourself one inch away from the longest set of choppers you've ever seen." → `CALL 0x21894` → death.
- **Dog already gone** → jumps to `0x3B3F3` → `CALL 0x1D4B8` — the same "hinge squeaks..." routine used in the scripted recall event (see below). This routine prints its flavor text (with or without "It's time, Wolf!", depending on the same `JIN OBJECT391 OBJECT174` check, purely cosmetic at this point) and then **unconditionally** falls through to `CALL 0x3B464 → 0x3B49C → 0x3B6E0` — the identical death chain, just preceded by "stumble down the road, away from the crunch of footsteps" instead of a growl.

An earlier pass at this file read the "dog already gone" branch as safe because it looked like a different, harmless routine (`0x1D4B8`) — but `0x1D4B8` itself terminates in `0x3B6E0`, so there is **no scenario in the disassembly where breaking the searchlight survives.** It doesn't matter whether the dog is there, gone, or the object is heavy enough — reaching the "beam flickers and dies" success text is itself already committed to the kill.

## The Roadrunner Side-Encounter (Object #376)

Object #376 is a wandering "roadrunner" companion animal (Parent = 0 until it's lured out — vocab: bird, roadrunner), fed/lured with the bag of crumbs (#402). Its own per-turn handler (prop #50, `0x20BFC`) drives a large shared movement/behavior routine at `0x1C5BC` — this routine runs every turn the roadrunner is active (gated on global **G5D** being zero) and handles it wandering between rooms.

When the roadrunner's current room contains the sleeping dog (`JIN OBJECT391 <roadrunner's room>`), a special vignette triggers instead of ordinary wandering text — this is **not player-commanded**, it fires automatically as part of the roadrunner's AI:

1. `0x1CA8C` — the roadrunner "notices the German shepherd," perches on its head, and starts pecking at sand fleas behind its ears. Sets ATTRIBUTE11 on the dog (marks "roadrunner currently harassing it") and ATTRIBUTE3 (first-encounter flag).
2. `0x1CBB0` — next turn, the dog "lifts an eyelid and peeks up at the bird." Its expression "hardens from sleepy distraction to annoyance... and then to outrage!" It snaps at the roadrunner, which "digs in and holds on for dear life" — then **"the dog sees you"** and calls `0x21894`, the *same* fatal death sequence as the player directly waking it.
3. Alternatively (`0x1C633`, checked first each turn), the roadrunner can lose interest on its own: "it abandons the dog, trots back to your side" (`0x1CCA8`) — a safe resolution, but one the player doesn't control turn-to-turn.

**This is a coin-flip between harmless and fatal, not a subduing tool.** Letting the roadrunner wander near the dog can just as easily *kill the player* as end harmlessly. It has no code path that changes the SW exit's `G99` gate or removes the dog early — the dog's departure is handled entirely by the scripted event below, independent of the roadrunner. Practical implication: don't lure the roadrunner (#376) anywhere near the Blockhouse while the dog is still there.

### The same routine (`0x1C5BC`) also resets the tower's G9C budget — CONFIRMED WORKING

Further down this exact roadrunner-behaviour routine (past the dog-pecking
vignette, at `0x1C8DA`-`0x1C8F5`), gated on the roadrunner's `GET_PARENT` being
either the Blockhouse (#174) directly, or an open birdcage (#13) that is itself
in the Blockhouse, with the dog also at #174 and global **G90** currently 0: it
does `STORE G90 0x03` and `STORE G9C 0x02` — resetting the New Mexico tower's
turn budget (see `data/trinity_tower_puzzle.md`) back to 2, plus a 3-turn grace
window where that budget doesn't drain at all.

This was initially hard to trigger because the *same* routine has two internal
dead ends (`0x1C633`, `0x1C72C`/`0x1C76E`) that fire first whenever the player
is standing in the same room as the roadrunner — matching point 3 above (the
"loses interest, trots back to your side" resolution) and the birdcage's own
permanent container flag respectively. **The missing piece: those dead ends
only exist on the branch taken when the roadrunner shares the player's current
room.** If the player is elsewhere, the routine instead calls a generic
visibility check and — if the roadrunner isn't reachable from where the player
is standing — jumps straight past both dead ends into the reset logic.

**Confirmed recipe, live-tested**: get the roadrunner into the *open* birdcage
at Outside Blockhouse (dog still in its default spot), then simply leave the
room — one turn away is enough. `G9C` refilled from 1 to 2 with no death and
no player-facing feedback at all (the reset block itself has no `PRINT`
anywhere in it). Has to happen before `G99 > 27`, since the dog's scripted
departure at tick 27 (below) permanently breaks the `JIN(dog,
OutsideBlockhouse)` precondition this reset also requires. Full trace,
recipe, and location-hardcoding caveats in `data/trinity_tower_puzzle.md`.

### A genuine scoring puzzle involving the roadrunner — 3 points, unrelated to the dog

Separate from all of the above: routine `0x21298` (reachable from the
roadrunner's action handler via both GIVE and SHOW) scores **3 points** for
giving/showing the **steel key** (object #135) to the roadrunner while both of
you are at **"Behind the Shed"** (object #437, same New Mexico desert zone).
The roadrunner sneaks off ("a gray torpedo scoots under the jeeps... busy
technicians fail to notice the fearless creature plucking the key from its
[hiding spot]"), then returns and drops the key at your feet, triggering the
score helper (`0x146DC`), gated on a first-time-only flag. This has nothing to
do with the dog/searchlight/Blockhouse-room escalation paths below (still
confirmed scoreless) — it's a different roadrunner interaction at a different
room entirely, easy to conflate with the G9C-reset trick above since both
involve manipulating the same wandering NPC.

## Scripted Dog Recall ("It's time, Wolf!") — kills you if you're standing at the Blockhouse

Routine `0x1D390`, run once per relevant clock tick:

```
JE G99 0x1D [FALSE] ...          ; separate flare branch (tick 29)
...
JE G99 0x18 0x1B 0x1C [FALSE] RFALSE   ; ticks 24, 27, 28 — flare/signal sequence
JE G99 0x1B [FALSE] ...                ; specifically tick 27:
  JE GAE 0x01B5 0xAE [FALSE] ...       ;   if player is at room 437 or Blockhouse (174)...
    CALL 0x1D55C / 0x1DAB4              ;   ...print the flare going up
    JE GAE 0xAE [FALSE] ...
      CALL 0x1D4B8   ; at Blockhouse specifically — see below
      -- else --
      "The GIs hurry out of their jeeps and take cover..." (at room 437 — flavor only, no death call)
PUT_PROP OBJECT174 PROPERTY33 0x00
PUT_PROP OBJECT174 PROPERTY28 0x00
REMOVE_OBJ OBJECT391                    ; dog leaves the world, unconditionally, regardless of player location
```

**Corrected finding: `0x1D4B8` is not harmless flavor text — it's the same death routine documented above.** Its body:

```
PRINT "A hinge squeaks on the far side of the [blockhouse]"
JIN OBJECT391 OBJECT174 [FALSE] 0x1D4F2
  PRINT ". 'It's time, Wolf!' calls a voice"      ; only if the dog is still physically present
PRINT ". You stumble down the road, away from the crunch of footsteps."
CALL 0x3B464 → 0x3B49C → 0x3B6E0                   ; unconditional — runs regardless of the JIN result above
```

So the `JIN` check only picks which flavor sentence prints ("It's time, Wolf!" vs. not) — it has **no bearing on survival**. What actually gates survival is *where the player is standing* when G99 hits 27, checked earlier in `0x1D390`:

- **Player at room #437** → "The GIs hurry out of their jeeps and take cover in some [building] nearby." — flavor only, `0x1D4B8` (and its death chain) is **never called**. Safe.
- **Player at the Blockhouse (#174) itself** → `CALL 0x1D4B8` → unconditional `0x3B464 → 0x3B49C → 0x3B6E0 → 0x3B714 → 0x3B804 → 0x28C40` (death handler, "The River"). **Fatal**, independent of anything the player did to the dog or searchlight.
- **Player anywhere else** → neither branch runs; the dog is still removed from the world offscreen, no death risk, no flavor text at all.

The dog's departure itself (`REMOVE_OBJ OBJECT391`) is unconditional and location-independent — it happens at tick 27 no matter where the player is. Only the eyewitness version of that event, specifically from inside room #174, is booby-trapped. This is presumably tied to the historical Trinity test's real timeline (dawn shift-change / imminent detonation), not to anything the player did — but the practical takeaway is: **don't be at the Blockhouse when the clock reaches 27.**

## Summary

Object #391 is a chained, sleeping guard dog outside the Blockhouse (#174). The blockhouse (#73) itself is passive scenery — its handler never references the dog. The searchlight (#570), however, is a genuine second half of the same encounter: most direct dog interactions (examining, feeding, throwing things, insults, smelling, attacking) are safe or comedic no-ops, but a subset of touch/pet-type verbs risk waking it (ATTRIBUTE23 check), one verb code (`0x95`) wakes it unconditionally, and a wandering roadrunner companion (#376) can independently trigger the same escalation just by lingering near it.

**Every one of those escalation paths is fatal, not a capture/chase encounter.** Waking the dog, breaking the searchlight (whether the dog is present or already gone), and simply standing in room #174 when the world clock (G99) hits tick 27 all converge on the identical `0x3B464 → 0x3B49C → 0x3B6E0 → 0x3B714 → 0x3B804 → 0x28C40` chain — Trinity's actual death handler ("dragged off to meet... the Lieutenant... obliterated by a multigigaton atomic blast," then moved to object #439, "The River"). There is no branch in any of these routines that leads back to safety once triggered. No score is attached to any outcome here either — Trinity's score-increment helper (`0x146DC`, global **G9A**) is never called from anywhere in the dog/searchlight/blockhouse/recall code.

Two genuinely useful, non-fatal things *do* live nearby, both confirmed working: the **steel-key roadrunner puzzle** (3 points, at "Behind the Shed" — see above) and the **G9C tower-budget reset** (get the roadrunner into an open birdcage here, dog still present, then leave the room — see above and `data/trinity_tower_puzzle.md`). Both require the player to *not* be triggering any of the escalation paths above while doing them.

**Mobility around the building is the one thing genuinely decoupled from all of this.** The NW exit around the blockhouse is always open and always safe; the SW exit opens once the world clock (G99) passes tick 27 — the same tick at which the dog is unconditionally scripted to be called away and removed from the game (`REMOVE_OBJ OBJECT391`, location-independent). The dog's departure and the SW route opening are parallel effects of the same clock, not cause-and-effect. But that same clock tick is also the trigger for the one location-dependent death in this encounter: if the player happens to be standing in room #174 itself (not room #437, not elsewhere) at the moment G99 reaches 27, the "It's time, Wolf!" narration routine (`0x1D4B8`) unconditionally kills the player regardless of the dog or searchlight state.

**Practical guidance:** treat the Blockhouse as a look-don't-touch location. Don't interact with the dog beyond safe verbs (examine, smell), don't lure the roadrunner nearby, don't throw anything at the searchlight, and don't be at room #174 specifically when the story clock approaches tick 27 — move on before then, or be at a different room, and let the recall event happen offscreen.
