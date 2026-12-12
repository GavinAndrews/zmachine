# Trinity: the New Mexico tower and the searchlight

How the tower climb at the end of the New Mexico chapter works, and how to get back up
into the Shack. Based on the `TRINITY.txt` disassembly, globals read from the saves in
`gameplay/trinity/`, and live headless runs (`Infocomm.py --ui plain --commands`,
several seeds). Only things confirmed by play are stated as fact.

Global names follow the disassembly labels (`G9C` = global 0x9C). The interpreter's
`#globals` command prints them in decimal: G9C = `G156`, G90 = `G144`, G99 = `G153`,
GAE (the player's room) = `G174`, G07 = `G07`.

## The rooms

```
Shack (#507) --W--> Tower Platform (#158) --D--> Tower Landing (#247) --D--> Base of Tower (#146)
             <-IN--                       <--U--                     <--U--
```

Base of Tower has eight exits into the desert. Outside Blockhouse (#174) is three moves
from Base of Tower: `n, ne, e` from the Blockhouse, or `sw` four times the other way.

## Mechanism 1: the searchlight budget (G9C)

The searchlight lights the tower. Every turn you end on the Landing or the Platform while
the light is on it (`G90 == 0`), `G9C` drops by 1 (routine `0x1D6E0`). **When it reaches
0 you are spotted and die on that turn** ("Headlights... seventeen jeeps... surrounded by
a dozen MPs"). There's no warning beyond an occasional radio line when it reaches 1.

- `G9C` starts at 4. Climbing down from the Shack to Base of Tower costs 2.
- **A round trip is therefore always fatal:** Platform, Landing, Landing, Platform is four
  turns, and the fourth one kills you. Base of Tower and the Shack cost nothing.
- Every dated save from `save_260718_01.sav` onwards has `G9C = 1`, which is why every
  climb from them died.

## Mechanism 2: the dog diverts the searchlight (the reset)

The only thing that refills the budget is in the roadrunner's per-turn routine
(`0x1C5BC`, `0x1C8A3`–`0x1C8FB`). It fires when all of these are true:

- `G90 == 0`
- the dog (#391) is still at Outside Blockhouse, which is only until clock tick 27
- the roadrunner (#376) is at Outside Blockhouse, either loose or in the open birdcage
- **you are not there:** if you can see the roadrunner, a different branch runs
- **the roadrunner isn't eating crumbs** (see Mechanism 3)

It sets `G9C = 2` and `G90 = 3`. `G90` is the diversion window, counted down each turn by
`0x1D6E0`. While it's non-zero the tower costs nothing, and you see:

- at `G90 = 2`: **"The harsh light illuminating the tower sweeps away suddenly."**
- at `G90 = 0`: **"The searchlight sweeps back onto the tower."**

These messages only show if you're at Base, Landing, Platform or Shack. When the window
closes, the birdcage is removed if it's at the Blockhouse, so don't leave it there.

**Why "open the cage at the Blockhouse and walk to the tower" fails (tested):** the reset
fires the turn you leave. The window has closed by the time you've walked the 3 moves to
Base, and the two climbs then cost 2→1→0. You die on the Platform, one turn short.

## Mechanism 3: the crumbs are the timer

While the bag of crumbs (#402) is in the same place as the roadrunner and crumbs remain
(`G07`), the roadrunner eats instead (`G77` counts each mouthful). The reset waits until
the crumbs are gone. Dropping the bag at the Blockhouse therefore delays the diversion
long enough for you to reach the tower first. The roadrunner also eats the crumbs instead
of pestering the dog while you're there.

Ways to lose the crumbs:
- **Carrying the bag into the reservoir** (the windmill fall) soaks it and sets `G07 = 0`.
- **Dropping the bag anywhere the roadrunner can reach it.** It follows you and eats them
  within a few turns. That's what happened in `transcript_260718_01.txt` line 435
  (`drop all` at North of Reservoir), so no later save has crumbs.
- To keep them through the windmill, put the bag in the birdcage, close the cage, and
  leave it on the bank.

## The solution

1. Do everything else in New Mexico first. The Shack is a one-way trip, because coming
   back down costs more than the budget.
2. Arrive at Outside Blockhouse with the bag of crumbs **in your hand**, not in the cage,
   and the roadrunner following. Then `drop bag`.
3. `wait` until "The bird spies the paper bag and begins to peck at the crumbs". If you
   leave before that, no timer starts.
4. `n`, `ne`, `e` to Base of Tower.
5. Climb **only once you've seen "sweeps away suddenly"**. In the tested route it appears
   as you make the first `u`, so `u`, `u`, `in`. You reach the Shack with `G9C = 2`.

The full tested route is in `gameplay/trinity/route_260718_02_to_end.txt`, starting from
**`save_260718_02.sav`** (Base of Tower, 71 points, tick 4, full bag). It reaches the Shack
at tick 27 and finishes the game with 100 points. Edit two lines: `set walkie to NN`
(the number on the jeep's dial) and `cut XX wire with knife` (see the ending below).
Both are random each game.

The whole game, from the first command to the win, is in
`gameplay/trinity/route_start_to_end.txt`: 567 commands, without the dead ends and
abandoned restores. It's the 2026-12-12 winning game (`save_261212_08.sav`, 100/100), built
from the transcripts by the save-graph script. It holds that game's random values, the dial
on line 473 (`set walkie to 67`) and the wire on line 566 (`cut blue wire with knife`).
In any other game, change those two lines. A replay on seed 1 reached the Shack in time.
With the values unchanged it died on 91 points: the dial there read 71, and the legend
gave blue as the ground line.

## The ending (tested, 100/100)

1. **At Base of Tower, before the crumbs trick:** `turn walkie on` (tuned to the jeep's
   dial), `open circuit breaker`, then `close circuit breaker` on the next turn (+1). While
   it's open the radio crew names the faulty line: *"Ask the kid if he reconnected the
   **informer** line..."*. It's one of positive, ground, informer or detonator, chosen at
   random (global `GE0`, set in `0x1DF34`). **If the walkie is off you hear nothing,
   `GE0` stays 0, and the ending can't be won.** None of the saves made before
   2026-12-12 has it set.
2. **In the Shack:** `turn on bulb` (the enclosure is dark otherwise; no lantern needed),
   `unscrew panel with screwdriver` (+3), `take cardboard`, `read diagram`. The legend maps
   the lines to wire colours, e.g. `"RD=DET BL=INF ST=POS WH=GND"`. It's random per game
   (`G52`).
3. **Wait for "Zero minus one minute"** (tick 29), then `cut <colour> wire with knife` for
   the named line (+5, the ending; routine `0x3683C`). Cutting before tick 29, or cutting
   the wrong wire, ends in the explosion.


## Other hazards nearby

- **The clock:** `G99` is minutes past 5am. The device goes off at the end of tick 29
  (just before 5:30am; the real test was at 5:29:45), wherever you are. The dog is recalled after
  tick 27, after which the reset can't happen.
- **Waking the dog kills you.** Ways it wakes: the roadrunner perching on its head while
  you're standing there, or `open cage` at the Blockhouse with the roadrunner in it while
  you're present. Breaking the searchlight (`throw ... at searchlight`) also always kills
  you. Details are in `data/trinity_dog_puzzle.md`.
- **Circuit breaker** (in the box at Base of Tower): leaving it open is fatal on the next
  turn. Open it and close it again on the very next turn; it's required for the ending
  (see below).
- **The Shack's white east door** slams shut ("Bang!") the first time you try to leave by
  it, and never reopens. That only cuts off the Islet route. Coming back in from the
  Platform (`in`) always works.
- **Freshly arrived in the Shack:** climbing down before the radio exchange finishes
  ("Then everything is quiet.", about 8 turns) gets you caught at the Landing.
