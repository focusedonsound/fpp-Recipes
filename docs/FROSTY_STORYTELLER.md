# Frosty the Storyteller (flagship gallery recipe)

Phase 1 of the "interactive prop" family. A show visitor presses a button on the
show website (via **fpp-CrowdPlay**), and **one prop breaks away from the running
show** to lip-sync a short pre-recorded story while the rest of the show keeps
playing. The background audio ducks under the narration and comes back up when
the story ends.

This is assembly on top of the primitives Recipes already has (the same
`[command -> wait -> command]` pattern as `button-snow-burst`, run in a worker
thread by `RecipeRunner`). **No new engine architecture.** Phase 2 (TTS, per-name
personalization, live amplitude-driven mouth animation) is deliberately deferred
and is NOT part of this.

## The two decoupled tracks (why this works)

An Effect sequence (`.eseq`) carries **pixels only - no audio**. That is not a
problem here, it is the design: the pixel takeover and the narration are two
separate tracks the recipe orchestrates.

| Track | Mechanism | Owns |
|-------|-----------|------|
| **Pixels** | FPP `Effect Start` / `Effect Stop` (an `.eseq` you export from xLights of just the prop's channels) | overriding the prop's body on top of the running sequence |
| **Audio**  | `fpp-AnnouncementAssistant` (AA) `Announcement Assistant - Play` | duck the show, play the narration over it, restore the show |

The recipe never touches raw Volume / Play-Media. AA already solves
"play a voice clip over running show audio with ducking," so we hand the audio to
AA and this recipe owns only the Effect + orchestration (start both, wait the
story length, stop the Effect; AA restores the audio by itself when its clip
ends).

## Choreography (the recipe's action list)

```
fpp_command  "Announcement Assistant - Play"  slot=0        hosts=""        # AA ducks + plays narration (box with the speakers)
fpp_command  "Effect Start"  Frosty_Story,0,true,false,false,Frosty  hosts=""   # pixel takeover of Frosty (prop's FPP box)
wait  30000                                                                  # = the narration length, in ms
fpp_command  "Effect Stop"   Frosty_Story                   hosts=""        # end the takeover
# no un-duck step: AA restores show audio on its own when the clip finishes
```

The audio and pixels **start together but are NOT frame-locked** - a long story
can drift. Keep stories short-ish and set the Wait to the narration length. This
is a known limitation to confirm on hardware.

## Owner-supplied inputs (we do not generate content)

1. **The Effect** - an `.eseq` holds **pixel/channel data only; the format has no
   audio track**, so you author it as a normal sequence and export the prop:
   - In xLights, build a **normal sequence** with your **narration audio as the
     sequence's audio track**, and animate the prop to lip-sync the words. The
     audio here is only your timing reference for the mouth - it does not travel
     with the effect.
   - Right-click the prop's model in the sequencer -> **Export Model** -> format
     **"FPP Effects (`.eseq`)"**. This writes an `.eseq` of just that model's
     channels.
   - Copy the `.eseq` into FPP under `/home/fpp/media/effects/`; it then shows up
     in the Effect Start action's `effect` picker (sourced from `api/effects`).
     Set the `Model` arg to the prop's model name so FPP places the channels.
   - **Constraint:** the Effect must cover the prop's **entire body for the whole
     story**, or the body reverts to the running show mid-story and looks
     disjointed. The recipe starts the Effect with `loop=true` and cuts it at the
     Wait time, so make the Effect at least as long as the narration.
2. **The narration** - because the `.eseq` has no sound, the **same narration
   audio file** is used again, separately, for playback: in AnnouncementAssistant,
   add a slot pointing at it (under `/home/fpp/media/music`), with its own duck %.
   Set the AA Play action's slot number (0-5) to match. Author the `.eseq` and the
   AA clip from the **exact same file** (no differently-trimmed leading silence)
   so the mouth and the words stay aligned.
3. **The story length** - set the `wait` action's `ms` to the narration length.

### Multiple characters (line-by-line hand-off)

An `.eseq` is a single **contiguous channel block = one model**, so a story that
passes between several talking props cannot be captured in one Export Model.
Handle it as **N eseqs bundled into one FPP Command Preset**:

1. In xLights, build the one sequence as normal, animating every character to its
   own lines against the shared narration track.
2. **Export Model once per talking prop** -> one `.eseq` each
   (`Story_Waddles.eseq` on model `Waddles`, `Story_Bruno.eseq` on `Bruno`, ...).
   Each eseq covers the **whole story** and loops; the running show fills each prop
   during the lines where it is idle, so the hand-off reads as one performance.
   (A **Model Group** export does not help - a group only yields a clean eseq if
   all its props are channel-adjacent, which is fragile; prefer per-model.)
3. On the box, build an **FPP Command Preset** (Content Setup -> Commands) holding
   one `Effect Start` per character.
4. In the recipe, replace the single `Effect Start` action with one
   **`Trigger Command Preset`** action naming that preset. FPP triggers the whole
   preset together, so the characters start more tightly in sync than N separate
   REST calls would, and the recipe stays to a single start action. Stop with an
   **`Effects Stop`** action (stops all running effects) instead of a per-effect
   `Effect Stop`.

Audio is unchanged: still **one narration file, fired once** through AA. The N
eseqs are pixels only. `Trigger Command Preset` is the command we corrected to the
real FPP 10.5 name (see "Related fix" below), so this path is already wired.

## Device targeting (the `hosts` / "Controller" split)

- The **audio** action (AA Play) runs on the box with the **speakers** - usually
  the master; leave its Controller blank.
- The **Effect** actions run on the box that **drives the prop's pixels**. For the
  primary all-FPP (Kulp) case the prop is on this same box, so leave Controller
  blank. If the prop is on a **different** FPP controller (a MultiSync remote),
  put that controller's name/IP in the Effect actions' Controller field.

`hosts` routing is implemented in `engine/rengine/fpp.py::run_command`: a non-blank
Controller forces `multisyncCommand=true` so FPP relays the command to that box.
(With multisync off, FPP silently ignores the host list and runs locally - that
was the gap this closes.)

## Supportability invariant (stated in the recipe's description too)

This feature works **if and only if the prop's pixels are driven by an FPP
instance.** Two supported configs, nothing else:

1. **All-FPP** - the prop is on any FPP box (master or a MultiSync remote).
2. **FPP + Falcon where FPP sends the pixel data** to the Falcon (Falcon as an
   E1.31/DDP receiver - FPP composites the override before output).

**Explicitly unsupported:** any controller playing its own sequence locally from
its own storage (Falcon standalone / player-from-SD). Nothing upstream can inject
an override there, so the recipe will silently do nothing. The recipe description
says so plainly so nobody wires a recipe that no-ops.

## CrowdPlay wiring (not this task's job, documented for reference)

This recipe's trigger is a per-recipe webhook at `/hook/<recipe-id>`. CrowdPlay
fires FPP Commands on the player; it reaches this hook either via an FPP
"URL"-type command or by being pointed directly at the hook URL. Phase 1 is
**one recipe per story** (each gets its own hook URL; CrowdPlay puts one button
per story). Webhook-payload-driven story selection is a Phase 2 nicety and is not
built.

## Verification log (FPP commands)

Pulled live from **Ellen** (`192.168.0.106`), FPP **10.5** (PocketBeagle), via
`GET /api/commands`, and POST-tested against `/api/command`:

- **`Effect Start`** - args `effect (api/effects), startChannel (int),
  loop (bool, default true), bg (bool), ifNotRunning (bool, optional),
  Model (api/models?simple=true)`. VERIFIED name + arg order (a POST with a bogus
  effect returned "Effect Started", confirming the shape).
- **`Effect Stop`** - args `effect (api/effects)`. VERIFIED.
  (`Effects Stop` with no args stops all running effects - handy for a panic/reset.)
- **`Announcement Assistant - Play`** - arg `slot (string, 0-5)`;
  **`Announcement Assistant - Stop`** - no args. VERIFIED from AA source
  (`commands/descriptions.json`, `commands/aa_cmd_play.sh`). AA registers these as
  native FPP commands when installed, so a plain `fpp_command` action calls them.
  NOT live-fired here because AA is not installed on Ellen.
- **Routing** - a POST with `multisyncCommand=true` + `multisyncHosts=<ip>` was
  accepted and relayed (API returned "Command Sent", vs. "Effects Stopped" for a
  local run). This confirms the `hosts` path at the API level.

### Still TODO (needs hardware I could not reach)

- [ ] **Two-box remote routing:** confirm `Effect Start` with a Controller set
      actually renders the Effect on a *remote* prop box (and whether it also runs
      locally on the sender). Needs a master + a MultiSync remote; only one box
      (Ellen) was reachable.
- [ ] **Live AA fire-test:** install AA on the speakers box, create a slot, and
      confirm `Announcement Assistant - Play slot=N` ducks + plays + restores over
      a running show.
- [ ] **Drift test:** run a ~30-60s story on real hardware and confirm the
      pixel/audio drift stays acceptable (it is not frame-locked).

## Related fix in this PR

While pulling the live command list, the plugin's beta `fpp_command_preset`
action was found to fire the command name `"Run FPP Command Preset"`, which does
not exist on FPP 10.5. The real command is **`Trigger Command Preset`** (arg
`name`). Fixed in a separate commit.
