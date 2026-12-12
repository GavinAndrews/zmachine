# Trinity — New Mexico Tower: the "spotted" turn budget

Derived from disassembly of TRINITY.DAT (`TRINITY.txt`) **and** direct inspection of
saved globals in `gameplay/trinity/*.sav` via `Quetzal.py`/`Header.py`. The save-file
readout confirmed the disassembly reading and pinned down exactly what killed several
real playthrough attempts.

## TL;DR

Standing at **Tower Landing (#247)** or **Tower Platform (#158)** silently spends a
shared, non-renewable turn budget (global **G9C**, starts at 4). **Every single turn
spent in either room decrements it by one — not just the arrival move itself.**
Lingering, examining something, or even a failed/misunderstood command while
standing there costs exactly as much as walking between them (confirmed empirically:
a stray unrecognized command issued while stationary at Landing cost a full unit).
**The instant it hits 0, that same turn** ends in
an unconditional, un-telegraphed death (the "surrounded by MPs... obliterated by a
multigigaton atomic blast" chain, `0x3B4E4` → `0x3B6E0` → `0x3B714` → `0x3B804` →
`0x28C40`) — there is no delay and no branch that escapes it. There is
**almost no reliable warning text** — see below. **It does not regenerate on its
own, but it can be refilled** via a roadrunner/dog side-puzzle at Outside
Blockhouse — confirmed working, see the dedicated section below — as long as
it's done before the dog leaves at story-clock tick 27.

**A full Shack→Base-of-Tower→Shack round trip via the ladder both ways is NOT
survivable** — it requires exactly 4 arrival-decrements (Platform, Landing,
Landing, Platform), and the 4th is always the fatal one, confirmed in actual
play (2026-07-26). The way down and out is: descend once (2 units spent),
do everything needed at Base of Tower (free, no G9C cost, take as long as you
want), then **leave via one of Base of Tower's desert exits instead of
climbing back up.** Full corrected navigation below.

This is a *different* mechanism from:
- the searchlight/dog encounter at the Blockhouse (`data/trinity_dog_puzzle.md`) —
  shares some of the same death routines by code reuse, but is a separate location/trigger.
- the "voices below... are you sure you want to go down there right now?" confirmation
  prompt at Tower Platform's DOWN exit (`0x26590`, gated on `OBJECT31 ATTRIBUTE24`) —
  cosmetic and unrelated to `G9C`; every save inspected had this flag's governing
  counter (`G90`) already at 0, meaning `G9C` was draining regardless of whether that
  prompt had ever appeared.
- the circuit-breaker/auto-sequencer endgame at Base of Tower (below) — a separate,
  later, location-independent hazard.

## The map

```
Shack (#507) --WEST--> Tower Platform (#158) --DOWN--> Tower Landing (#247) --DOWN--> Base of Tower (#146)
Shack (#507) <--IN/EAST-- Tower Platform (#158) <--UP-- Tower Landing (#247) <--UP-- Base of Tower (#146)
```

- Shack → Platform is **WEST** (simple unconditional exit, object property #57).
- Platform → Shack is **EAST or IN** — both listed identically as unconditional exits
  to object #507 in the property table (props #61 and #53). Prefer **IN**.
- All of Base of Tower's other compass exits lead out into the open desert (unconditional,
  no danger) — only the vertical UP/DOWN chain interacts with `G9C`.

## The mechanism (`0x1D6E0`)

`0x1D6E0` is the master per-tick handler for this whole endgame sequence (it also
manages the circuit-breaker check and the Blockhouse-area cleanup). The relevant block:

```
1D78D JE GAE 0xF7 0x9E [FALSE] 0x1D7B9   ; is the player at Landing(247) OR Platform(158)?
1D793   JL G99 0x1E [FALSE] 0x1D7B9        ;   and world-clock minutes < 30?
1D797   JZ G90 [FALSE] 0x1D7B9              ;   and G90 == 0?
1D79A     DEC G9C                            ;     drain the shared budget
1D79C     JZ G9C [FALSE] 0x1D7AB             ;     if it just hit 0...
1D79F       JZ L00 [TRUE] 0x1D7A6              ;       (quiet-flag check)
1D7A2         CALL 0x1E07C                       ;         optional flavor text
1D7A6         CALL 0x3B4E4                        ;         DEATH — unconditional
1D7AA     RTRUE
1D7AB     JZ L00 [TRUE] 0x1D7B9                 ;     else: quiet flag can suppress everything below
1D7AE     JE G9C 0x01 [FALSE] 0x1D7B9           ;     if G9C is now exactly 1...
1D7B2       STORE L01 0x01
1D7B5       CALL 0x1E0FC     ; ONLY explicit warning: "One of our eyes just caught
                              ; a movement on the tower. Can you confirm? Over." /
                              ; "Negative, [callsign]." — not guaranteed to print
                              ; (depends on the L00 quiet flag for that call)
```

Every save file inspected (see audit below) had `G90 == 0`, so in practice `G9C`
drains on *every* turn spent at #247/#158, regardless of whether the separate
"voices" scare has ever triggered. `0x1E928` (the earlier-suspected mechanism from
this investigation) also independently decrements `G9C` specifically at Platform
under a different condition (`OBJECT411 ATTRIBUTE24`) — a second, overlapping drain
path, not the primary one.

### No dependency on the dog recall (tick 27) or the auto-sequencer starting

`G90` **defaults to 0 at story start** (confirmed reading the raw game file before
any play) and was `0` in every one of the ~90 save files inspected across the whole
playthrough — so the `G90==0` condition in the block above is satisfied from turn
one, not something that needs to be "resolved" first. The only other gate is
`G99 < 30`. Neither condition references tick 27 (the Blockhouse "It's time, Wolf!"
dog recall, `0x1D390`) or the auto-sequencer countdown starting (~tick 28–29,
`0x1DD54`) — those are separate, parallel events driven by the same `G99` clock,
not preconditions for this mechanism. **You can re-ascend the tower at any point
while `G99 < 30`, whether the dog has left yet or not, whether the sequencer has
started talking on the radio or not — the only thing that matters is whether `G9C`
still has budget left.** (`0x1D6E0` does contain a one-time cleanup block —
clearing the dog's attributes and Landing/Platform/Shack's tension flags together —
that fires the moment `G90` first hits 0 via decrement, suggesting the dog and
tower share a tension counter by design, but since every save already shows it at
0, that cleanup has effectively already happened, or never needed arming, well
before any point you'd actually be climbing.)

### CONFIRMED BY LIVE TEST: a separate, unconditional ambush guards the opening minutes — wait it out before ever touching the ladder

Drove the actual interpreter headlessly (`Infocomm.py --ui plain --commands`) against
a fresh restore of `save_260719_04.sav` (Shack, `G9C=4`, `G99=58`/4:58:45am — the
exact save this doc recommends as the "full budget" starting point) rather than just
tracing statically, using the `#globals` debug command to read live globals mid-run.

**Climbing immediately (`w`, `d`) kills you on the very first-ever arrival at Tower
Landing**, before `G9C` even has a chance to matter:

> *"Hold it!" ... You hear boots stomping up the ladder. Before you can move, an MP
> is shoving a barrel into the small of your back ... obliterated by a multigigaton
> atomic blast.*

This is **not** the `G9C`-exhaustion death — it's a completely different chain
(`0x1E928` → `0x3B464` → `0x3B714`), gated only on `JE GAE 0xF7` (is the player at
Landing, full stop — no `G9C` or `G99` check on this specific branch at all). It's
tied to a scripted radio-conversation cutscene that plays out over the first several
turns after entering the New Mexico/Shack scene ("Towerside breaker closed. Check." /
"Pittsburg's on the line, Lieutenant." / "Give him to me, Joe." / a jeep engine
fading into the distance / "everything is quiet") — climbing while that cutscene is
still active is an instant ambush.

**Confirmed fix: `wait` at the Shack (about 8 turns) until the cutscene fully plays
out and the last line — "Then everything is quiet." — prints, *before* going `w`
into the tower.** Doing exactly that (8 `wait`s, then `w`, `d`) reached Tower Landing
safely with `G9C` still intact. This means the previously-"confirmed-fatal" round
trip test described above and in the doc's own history was almost certainly walking
into *this* ambush, not (or not only) a `G9C` miscalculation — the recommended
starting save is a minefield if you climb straight off it.

### The `G99 < 30` gate is real but not a usable escape hatch — the clock hard-caps at 29

Natural follow-up question: if `G9C` drain requires `G99 < 30`, can you just wait at
the Shack until `G99` reaches 30, then climb for free? Tested directly: from
`save_260719_04.sav` (`G99=58`), plain `wait` commands drove `G99` down through the
hour rollover and up again — `3` after 10 waits, `11` after 20, `18` after 30, `24`
after 40, `29` after 50 — **then it stopped advancing entirely.** 20 more `wait`s,
and separately 20 `look`s instead (70 total idle turns), left it sitting at exactly
`29` both times. The clock will not passively cross 30 by waiting or examining
things — something else (almost certainly tied to the auto-sequencer/detonation
sequence, itself a separate unavoidable hazard per the section below) has to
actually happen first. **Don't rely on "wait for the safe window" as a plan** — it
isn't reachable by idling, only (maybe) by progressing the endgame you're trying to
survive long enough to reach the tower for in the first place.

## The circuit breaker (separate, later hazard)

Also gated in `0x1D6E0`, checked before the `G9C` block: if the circuit breaker
(object #212) is **open** (`ATTRIBUTE19` set) when this per-tick check runs, it is
**unconditionally fatal**, every time, via the same `0x3B4E4` chain. The breaker's
own command handler (`0x39210`) shows **closing** it is the fix (clears the fault,
scores a point); opening it alone does nothing but arm the fault.

**Confirmed in play: `open breaker` immediately followed by `close breaker` is safe
and scores the point**, as long as it's done *early* (before `G99 > 28`, checked in
`0x1DD54`/`0x1DE0B`) — closing it clears the fault before the per-tick check catches
it open. The actual danger is **leaving it open across a check**, or triggering the
fault at all once `G99 > 28`, when even a caught-open breaker routes to the
unrecoverable "scrub" text instead of the repairable one. Practical rule: if you
open it, close it again right away, and don't cut it close to the `G99>28` mark.

## Save-file audit (confirmed via direct global inspection)

Read `G41`/`G43`/`G99` (clock), `G90`, `G9C`, and `GAE` out of every `.sav` in
`gameplay/trinity/` using the project's own `Quetzal`/`Header` classes. Findings:

- **Game default at story start: `G9C = 4`, `G90 = 0`.**
- `save_260717_01.sav` (the earliest dated save available) already shows `G9C = 2` —
  budget was already half-spent before the tower was ever reached (likely from turns
  near the Blockhouse, which shares scene infrastructure with this routine).
- `save_260718_01.sav`, saved right after the *first ever* Landing arrival, shows
  `G9C = 1` — the first visit (arrive at Platform, arrive at Landing, one `look`)
  spent the remaining budget down to its last unit.
- **Every dated save from `save_260718_01.sav` through `save_260725_01.sav` — all 13
  of them — sits at `G9C = 1`.** From any of these, a single `u` into Landing is
  mathematically guaranteed to exhaust the budget and trigger `0x3B4E4` immediately.
  This is exactly what happened in `transcript_260719_01.txt`, `_02`, `_06`, and
  `_720_01` (all restored from `save_260718_07.sav`, `G9C=1`), and in
  `transcript_260725_01.txt`'s tower attempt.
- **Saves that still have a full/higher budget, all at the New Mexico dawn chapter
  (`G41` = 4 or 5), sitting at the Shack:**

  | Save | `G99` (clock) | `G9C` | Location |
  |---|---|---|---|
  | `wt31.sav` | 4:58:45am | **4** | Shack |
  | `wt71.sav` | 4:58:45am | **4** | Shack |
  | `j.sav` | 4:58:45am | **4** | Shack |
  | `wt19.sav` | 5:00:30am | **4** | Shack |
  | `wt32.sav` | 5:00:30am | **4** | Shack |
  | `save_260719_04.sav` | 4:58:45am | **4** | Shack |
  | `wt41.sav` | 5:00:00am | 3 | Tower Platform (one visit already spent) |

  `save_260719_04.sav` is the best pick to restore from — it's a dated save (fits
  the existing save-naming convention) with the full budget, sitting right at the
  Shack at the start of the New Mexico dawn scene.

## CORRECTED: you cannot climb back up — exit via the desert instead

**Confirmed wrong in play (2026-07-26, `transcript_260726_01.txt`):** the
"recommended navigation" previously written here claimed a full round trip
(Shack→Platform→Landing→Base→Landing→Platform→Shack) was safe, treating the
arrival that drops `G9C` to 0 as merely "the last safe arrival, do NOT linger."
That directly contradicts the disassembly quoted above: `JZ G9C [FALSE] 0x1D7AB`
— when the decrement lands on exactly 0, **both branches of the following code
(quiet flag set or not) fall through into `CALL 0x3B4E4`, the death handler,
on that same turn.** There is no window to react; it happens the instant you
arrive. Restoring `save_260719_04.sav` (G9C=4) and doing `w, d, d, [stuff], u, u`
died on the second `u` both times it was tried — exactly the turn G9C hits 0.

A round trip through Landing/Platform costs exactly 4 arrival-decrements
(Platform, Landing, Landing, Platform) and **the 4th is unconditionally fatal.**
There is no way to complete a full round trip via the ladder once you've gone
down — full stop.

**The actual way out: leave Base of Tower through the desert, not back up the
ladder.** Base of Tower (#146) has 8 compass exits (N/NE/E/SE/S/SW/W/NW, per
`trinity_transitions.tsv`) into the open New Mexico desert, all unconditional
and unrelated to `G9C` — the drain routine (`0x1D6E0`) only fires when `GAE` is
247 (Landing) or 158 (Platform); being anywhere else, including Base of Tower
itself, never touches it, no matter how many turns you spend there.

```
restore save_260719_04.sav      ; at the Shack, G9C=4, breaker untouched
wait  (x8, or examine things)   ; let the radio-conversation cutscene finish —
                                 ; see below, skipping this risks an unrelated
                                 ; instant death on your very first Landing arrival
w                                ; -> Tower Platform          (G9C 4->3)
d                                ; -> Tower Landing            (G9C 3->2)
d                                ; -> Base of Tower            (safe, no cost)
  ...do everything needed here (ruby into boot, padlock/box, breaker open/close
     — see below; take as many turns as you need, it's free)...
<any compass direction>         ; -> out into the desert      (safe, no cost,
                                                                 leaves G9C at 2)
```

Do **not** go `u` from Base of Tower more than once in the same visit — the
second `u` (Landing→Platform) is the one that always kills you once budget is
gone. If you only need one `u` (to pick something up at Landing, say) that's
fine — it costs 1 unit and is otherwise ordinary — just don't chain a second
`u` after it.

Breaker discipline while at Base of Tower: `open breaker` then `close breaker`
right away is safe and scores a point, as long as it's done early (`G99 <= 28`).
Don't leave it open across other turns, and don't cut it close to `G99 > 28`.

## The Shack's east door (#70) is a one-shot, permanent seal

The Shack has a second exit besides the tower (`w`): an "open white door" in the
east wall, leading back the way you originally arrived (the Islet ferry
transition). **The very first time you try `e`/`in`/`out` from inside the Shack
while that door is still open, routine `0x26444`→`0x26460` prints "Bang! The
door slams shut at your approach." and unconditionally `CLEAR_ATTR`s the door's
open flag (object #70, ATTRIBUTE19).** Checked every reference to that attribute
in the whole disassembly — it is only ever cleared, never set again anywhere.
**This is permanent and irreversible**, and it fires whether or not you actually
meant to leave; there's no "cautious" way to test the door first.

Practical consequence: if you need an item from outside the Shack (e.g. the
**screwdriver**, needed to open the access panel on the enclosure — `unscrew/open
panel with screwdriver` while `GDD`==screwdriver #517 scores 3 points, per
routine `0x365A0`/`0x36512`-`0x3653D`) you must **already be holding it before
you first walk into the Shack**, not fetch it afterward. The screwdriver itself
comes from the Assembly Room (part of the same New Mexico desert zone, reached
via a Front Deck building — `move paper` on a workbench, worth 1 point) — get it
during earlier desert/Blockhouse exploration, then do the Islet `enter door`
into the Shack while already carrying it. Once you've triggered the slam (or
gone `w` into the tower), that route is gone for the rest of that save line.

**This seal is scoped to the Islet-side door only — it does not touch the
ladder.** Traced the actual trigger: it's the door object's own per-turn hook
(`0x2DFC8`, prop #50 on object #70), which fires whenever `GAE==Shack`, the
door is still open (`ATTRIBUTE19` set), and the entered verb isn't on an
exempted "harmless" list (`SCAN_TABLE` against `GCB`) — not specifically
`e`/`in`/`out`/`w`, but *any* first real action taken in the Shack while the
door is open. Once it's fired once (from any cause), `ATTRIBUTE19` is cleared
and the mechanism is permanently inert — nothing else it touches is disabled.
**Platform↔Shack (`in`/`east` from Platform, `w` from Shack) is a completely
separate, plain, unconditional exit — it is never sealed, at any point, by
anything.** So if you've already descended without fetching the screwdriver
first, the Shack is still reachable: climb from Base of Tower up to Platform
(2 units of `G9C` — one each for the Landing and Platform arrivals; see the
mechanism section above for why lingering there costs just as much as moving),
then walk into the Shack for free. If the door's still open at that point and
the panel action happens not to be on the exempt list, your first action there
may get preempted by the slam text instead of actually running — but the trap
can only fire once, so repeating the same command the next turn should then
go through normally.

## CONFIRMED: the G9C reset is real and reachable — you must not be in the room when it fires

There **is** a place in the code that restores the budget: `0x1C8F5: STORE G9C
0x02`, inside the *roadrunner's* own per-turn AI routine (`0x1C5BC`). This
routine is a genuine per-turn daemon — confirmed by live-firing it via plain
`wait` commands (not just verb-targeted actions), which reproduced the same
roadrunner/dog reaction text seen elsewhere. It's gated on `JZ G90 [FALSE]
RFALSE` (only fires while `G90==0`, true from story start) and also sets
`STORE G90 0x03` on success — a 3-turn grace window where the tower's G9C
drain is skipped entirely, even at Landing/Platform.

**Two dead ends exist in the routine, and both were real** — but they only
apply on one specific branch, and that branch is avoidable:

- **Dead end #1 — roadrunner loose in the room with the dog** (`0x1C633`):
  if the dog shares the roadrunner's immediate parent (both loose in the same
  room) and the player is colocated too, control falls into an early `RTRUE`
  via `0x1CBB0`/`0x1CA8C` (reaction flavor-text) before ever reaching the
  reset.
- **Dead end #2 — roadrunner inside the birdcage, player present**
  (`0x1C72C`/`0x1C76E`): with the player standing right there, the birdcage's
  permanent "container" flag (ATTRIBUTE39) routes into the same kind of early
  `RTRUE` (either "flutters anxiously" or "hops out of the cage"), regardless
  of whether the cage is open or closed.

**The missing piece: both dead ends live on the branch taken when
`JIN(roadrunner, GAE)` is true — i.e. when the roadrunner is in the *player's
current room*.** Trace the fork at `0x1C5F0` again: if that check is *false*
(roadrunner not colocated with the player), control instead goes to `0x1C623`,
which calls the generic scope/visibility helper `0x10160` on the roadrunner
and **jumps straight to `0x1C8A3` — skipping both dead ends entirely — if the
roadrunner isn't visible/reachable from wherever the player currently is.**
Every previous test kept the player standing at Outside Blockhouse while
fiddling with the roadrunner/cage, which guarantees the dead-end branch every
single time. The fix is simply to not be there.

**Confirmed empirically, live, against `save_260726_09.sav`** (`G9C=1`,
roadrunner in the *open* birdcage at Outside Blockhouse, dog present,
`G90=0` — the exact configuration dead end #2 was previously confirmed
against): moved the player one room away (`n`, to the Desert) and let a single
turn pass. **`G9C` was already `2` on the very next globals check — no death,
no MP-capture text, game continued completely normally** (confirmed by the
ordinary quit-confirmation prompt at the end of the session, not a
death/restart screen). The roadrunner ("prances to your side... scratches
impatiently on the ground") continued reacting normally afterward with no ill
effect.

**Confirmed recipe:**
1. Get the roadrunner into the **open** birdcage at **Outside Blockhouse**,
   with the dog still there (its default position — `Parent #174`).
2. **Leave the room** — any exit works, one turn is enough. Do *not* linger or
   interact with the roadrunner/cage while still standing there.
3. `G9C` resets to 2, and `G90` arms a 3-turn grace window on top of that.

**The location is hardcoded, not "open cage anywhere"**: `OBJECT174` (Outside
Blockhouse) appears as a literal constant in three of the four gate checks —
`0x1C8B9` (dog must be *at* #174), `0x1C8CA` (the birdcage itself must be *at*
#174), and the `0x1C8C2` direct-roadrunner-in-room alternative. Carrying the
open cage with the roadrunner inside to any other room fails `0x1C8CA`
immediately and falls through to `0x1C8FC` (no reset), regardless of the cage
being open. It has to be this one specific room.

**No player-facing feedback at all.** The reset block itself (`0x1C8D2`–
`0x1C8FB`) contains zero `PRINT`/`PRINT_RET` instructions — just attribute
clears/sets, a silent `INSERT_OBJ` teleport, and three global stores. Confirmed
in the live test: the only text that turn was ordinary room description plus
unrelated roadrunner flavor lines from a different routine. There is no
in-game hint, message, or sound cue that tells you it fired — the only way to
know is inspecting `G9C` directly.

Note the tick-27 dog departure (`data/trinity_dog_puzzle.md`) still closes this
off permanently once `G99 > 27` — `0x1C8B9`'s `JIN(dog, OutsideBlockhouse)`
precondition can never be true again after the dog is `REMOVE_OBJ`'d — so this
has to be done before then.

**Earlier "unreachable" saves, now explained**: `save_260726_04.sav` (roadrunner
following the player at Base of Tower, cage closed and carried) and
`save_260726_07`/`_08.sav` (roadrunner loose in the room with the player and
the dog) all failed for the mundane reason that the player was present in a
way that either broke the reset's own preconditions or triggered a dead end —
not because the mechanism is inherently dead.

**Gameplay-design sanity check:** this is an odd mechanic to have been the
"intended" fix for a punishing, silent turn budget — it requires a specific
side-interaction at an entirely different location (the Blockhouse, not the
tower), physically hinges on the player *not* being present to watch it
happen, and gives no feedback whatsoever when it works. That combination reads
more like an incidental engine side-effect of the roadrunner/dog AI sharing a
global with the tower (see the reset payload's own text above — it reads as
"the roadrunner/dog standoff resolved" logic that happens to also touch `G9C`)
than a deliberately signposted puzzle solution. Treat it as a discovered
exploit, not confirmation that this was the designed answer to the tower.

## Related: a separate, unavoidable auto-sequencer detonation exists

Distinct from `G9C` entirely: turning on/tuning the walkie-talkie radio starts
a real, scripted Trinity-detonation countdown ("Zero minus one minute...
Sequencer will assume control") that is **turn-based and not outrunnable by
simply moving** — confirmed in `transcript_260718_01.txt`, where two different
escape routes both ended in "tower disappears in a flash... annihilates much of
the state of New Mexico" at the same countdown tick regardless of direction
travelled. Full detail on the clock thresholds driving this in
`data/trinity_world_clock.md`. Exact safe location (if any — possibly the
"Underground" room via the Ossuary door) not yet confirmed. Don't start that
radio countdown until this is worked out.

## SOLVED (2026-12-12): the crumbs are the timer — without them the reset is one turn too early

Live-tested headlessly (`--ui plain --commands`, 6–8 seeds, identical results).

**Why the plain "open cage at the Blockhouse, then go to the tower" plan always dies.**
Restoring `save_260726_09.sav` (roadrunner in the open cage at Outside Blockhouse)
and walking `n, ne, e` (the shortest route, 3 moves) to Base of Tower: the reset fires
on the very turn you leave (`G9C=2`, `G90=3`, already counted down to 2 by the end of
that turn), the dark window runs out as you arrive at Base ("The searchlight sweeps
back onto the tower."), then `u` (G9C 2→1) and `u` (1→0) kill you at the Platform.
The 3-turn window ends while you're still walking.

**What `G90` really is: the searchlight-diversion window.** After the reset, `0x1D6E0`
counts `G90` down: at 2 it prints *"The harsh light illuminating the tower sweeps away
suddenly."*, and at 0 it prints *"The searchlight sweeps back onto the tower."* (only
shown if you're at Base/Landing/Platform/Shack). It also removes the birdcage if it's
at the Blockhouse, so don't leave the cage there. While `G90≠0` the tower drain is
skipped. The designers expected you to be **at the tower already** when the dog
commotion happens.

**The delay mechanism is the bag of crumbs (#402).** In `0x1C5BC`, `L02` is set when the
bag is in the same place as the roadrunner and `G07` (crumbs left, starts at 5) is
non-zero. While `L02` is set the reset is held back (`0x1C8A3`→`0x1CD1C`: `G77` counts
down the pecking at each handful). The reset only fires when the crumbs run out
(`G07==0`, `G77==0`), so the roadrunner finishes eating, goes for the dog, and the light
swings away, whether or not you're in the room.

**Confirmed recipe** (from `save_260726_04.sav`, 2 crumbs left, `G99=5`):
```
take bag
sw, sw, sw, sw                 ; -> Outside Blockhouse, roadrunner following (cage not needed)
drop bag
wait                           ; until "The bird spies the paper bag and begins to peck..."
                               ;   (leaving before it starts pecking = no timer, no reset)
n, ne, e                       ; -> Base of Tower
wait ...                       ; until "The harsh light illuminating the tower sweeps away suddenly."
u                              ; IMMEDIATELY (Landing: free, light sweeps back this turn)
u                              ; Platform: G9C 2->1
in                             ; Shack: safe. Arrived alive with G9C=1.
```
With 2 crumbs the light swung away exactly as I reached Base (5 turns after the pecking
started). More crumbs means a longer wait at Base, which is safe. Constraints: the dog
must still be at the Blockhouse when the reset fires (`G99 ≤ 27`), and the Shack is a
**one-way trip** (`G9C=1` afterwards; going back down kills you), so every other New
Mexico task must be done first. Every save after the very early ones has `G07=0` (the
crumbs were dropped and eaten at North of Reservoir in `transcript_260718_01.txt`
line 435, `drop all`), so the run has to be replayed from a save that still has crumbs.
`save_260718_02.sav` (Base of Tower, 71 pts, `G99=4`, full bag held) is the best one.
