# Character Animation Engine — Technical Comparison

Read 2026-12-27 via web index (GitHub/docs pages, not live-browser verified). Asset facts are from the mission.

## Summary

**Do not adopt any of the five as the engine.** None animates the existing assets into true skeletal/facial/locomotion animation, because the assets are 34+ single static poses with no layered parts, rig, or intermediate frames — every skeletal system below needs exactly those missing inputs. The winning move is to **borrow their architecture** (PixiJS atlas/anchors, Godot AnimationTree + Rive layers/Any-State, Spine/IceBones tracks + attachment timelines, Creature blend factor) and implement a small deterministic evaluator shared by Python (Pillow→FFmpeg) and plain Canvas2D. One character at video resolution needs no GPU; PixiJS/Rive/Creature/Godot all add a GPU/engine/editor dependency for capability the assets cannot use yet. IceBones is the closest conceptual fit (free editor, Spine-like JSON, region attachments) but is immature (created 2026-04-05, 17 commits, 2 stars) and lacks blending/IK/mesh — treat as reference, not dependency.

What the current assets *can* do well: pose acting (gesture/expression cuts), bust talking (mouth swap in the one registered pose), blinking (that pose), fake locomotion (translate + bob/tilt/squash + pose alternation), procedural idle life (breathing/sway), and crossfade/squash transitions. What they cannot do in *any* repo: bend limbs, turn the head smoothly, combine an expression with a different gesture pose, lip-sync in arbitrary poses, or a real walk cycle. Those need new art (layered parts or frame sequences), not a new runtime.

## Findings

### 1. Repository comparison

| Criterion | PixiJS | Godot demo-projects (+engine) | Creature_WebGL | IceBones | Rive runtime |
|---|---|---|---|---|---|
| 1 Sprite/atlas | **Best.** Spritesheet JSON: `frames` rects + `animations` name→frame list; `AnimatedSprite` (loop, `animationSpeed`, per-frame `time`, `gotoAndStop`, onComplete/onLoop), anchors incl. per-frame `updateAnchor` to pin a foot [1][2] | Strong. `AnimatedSprite2D`+`SpriteFrames`, frames as `AtlasTexture` regions; `Sprite2D` h/v-frames [3] | Weak: single texture per character, mesh UVs; skin swap demos, no general atlas system | Weak: region attachments only; textures supplied separately by name (`setRegionTextures`), no atlas packing documented [4] | Weak for sprites: vector-first; raster images as layers/meshes, no spritesheet workflow |
| 2 Skeletal/bones | **None in core.** Scene-graph `Container` hierarchy only; skeletal via external Spine plugin (pixi-spine, v7-era; v8 separate) [5] | **Full:** `Skeleton2D`/`Bone2D` hierarchy, rest pose, `Polygon2D` weighted mesh deformation, rigid cutout sprites as bone children, IK modifications (experimental) [6] | **Full:** mesh skinning/FFD, FK/IK/physics "bone motors", procedural walk generator in editor; CreaturePack format drops bone info, keeps deformed points [7][8] | Basic: bone hierarchy (parents first), slots in draw order, skins; **region attachments only — mesh, IK, blend modes skipped on import** [4][9] | **Full:** bones transform layers, deform vector paths, deform raster images via weighted mesh; IK/distance/transform constraints, joysticks [10] |
| 3 Facial expression | DIY: swap texture / overlay sprite | DIY but well-supported: discrete texture/visibility tracks in AnimationPlayer, mix AnimatedSprite face with cutout body [6] | Attachment/skin swap if rigged in editor | `AttachmentTimeline` slot swap (discrete) [9] | Timeline keyframing + additive blend states, explicitly suited to face rigs [11] |
| 4 Mouth/talking | DIY texture swap per frame | DIY discrete track / code | DIY attachment swap | DIY attachment timeline | DIY: state/layer driven by number input; no lip-sync built in |
| 5 Walking/locomotion | DIY: frame cycle + code movement | Demos: platformer, kinematic character, Skeleton2D demo, hierarchical FSM demo [12]; BlendSpace1D idle↔walk↔run by speed [13] | Editor auto walk-cycle motors (needs rig) [7] | DIY keyframed bone timelines | DIY timelines + 1D blend state by speed value [11] |
| 6 State machines | **None** — write your own | **Best-in-class:** `AnimationNodeStateMachine`, conditions, advance/switch modes, nested blend trees [13] | None — code calls setActive/blendTo | None — `AnimationState` is Spine-style track player, not a graph [4] | **Best-in-class:** states, conditional transitions, Entry/Any State/Exit, parallel **layers** (body + blink), data binding [14] |
| 7 Blending/transitions | DIY alpha crossfade of two sprites | Blend2/3, BlendSpace1D/2D, OneShot, crossfade [13] | 2-clip blend factor 0–1 + auto-blend transitions [8] | **No mix/crossfade documented**: multi-track layering + queue (`setAnimation`/`addAnimation`), linear interpolation only; TrackEntry = animation/time/loop/next [4] | Transition duration blending, 1D + additive blend states [11][14] |
| 8 Performance/rendering | WebGL/WebGPU batched sprites, fastest 2D web renderer; experimental Canvas2D fallback since v8.16 [15]. Overkill for 1 character; GPU assumed | Full engine; web export slower than native (repo README); Movie Maker offline rendering exists but needs display/Xvfb in practice [16] | WebGL/WASM mesh deform; demos claim 30–200 characters at 60fps — irrelevant scale here, and WebGL required [17] | Lightest: zero-dep TS core, PixiJS 8 renderer; core usable headless/custom renderer [4] | C++ runtime, GPU renderer (Metal/Vulkan/D3D/OpenGL); web = WASM 222–648KB compressed, Canvas2D or WebGL2 packages [18]. Heavy for one sprite character; no Python path |
| 9 License / maintenance / authoring | MIT; 49,357 stars, very active. No editor needed: TexturePacker/ShoeBox or hand/programmatic atlas JSON [1] | Demos MIT, 10,039 stars, active; engine MIT. Authoring = free Godot editor (but adopting = new engine + GDScript + export pipeline) | Runtime Apache-2.0 (or Creature license for owners); 188 stars, **last updated Feb 2022** [19]. Authoring = **paid proprietary Creature editor** (Basic ~$50 one-time; trial export-disabled) [7][17] | README says MIT but **no LICENSE file in root listing** — verify before use; created 2026-04-05, 17 commits, 2 stars, no releases. Authoring = its own free web editor; exports Spine 4.2-superset JSON [9][20] | Runtime MIT, 1,305 stars / 4,410 commits, active. Authoring = **proprietary Rive Editor/CLI**; `.riv` is binary runtime format, free exports carry splash screen, paid plans remove it [21] |

Key reading: facial/mouth/locomotion are **not features any repo provides** — they are all "swap an attachment / key a timeline / blend states" once art is rigged or sequenced. The differentiators are state machines + blending (Godot, Rive), atlas/sprite playback (PixiJS), mesh deformation (Creature, Godot, Rive), and authoring lock-in (Creature, Rive paid/proprietary; Godot free but a whole engine; IceBones free but unproven).

### 2. Architecture / implementation references per repo

- **PixiJS** — borrow: atlas JSON (`frames` + named `animations`), anchor/pivot discipline (feet anchor for locomotion, per-frame anchor), `gotoAndStop` pose-as-frame, ticker delta-time. Ignore: renderer. [1][2]
- **Godot** — borrow: AnimationPlayer (clips/tracks, discrete vs continuous) vs AnimationTree (state machine + BlendSpace1D speed parameter + OneShot gesture) separation; cutout lesson that face can be a traditional sprite mixed with body [6][13]. Reference demos: `2d/skeleton`, `2d/platformer`, hierarchical FSM [12].
- **Creature** — borrow: two-clip blend factor + auto-blend transition concept; procedural motors idea (breathing/sway as "motors" over a pose). Ignore: format/runtime (stale, WebGL, paid editor, mesh needs a rig; single-image mesh warp of a chibi pose would smear occluded limbs and break line art). [7][8]
- **IceBones** — borrow: data model if/when layered parts exist: bones (parent-first), slots = draw order, skins = attachment maps, timelines rotate/translate/scale/color/attachment, `update(dt)→apply→updateWorldTransform` loop, zero-dep core vs renderer split [4][9]. This is the right *shape* for a future rig format — implement the subset yourself in Python+JS rather than depend on a 17-commit repo; re-evaluate if it matures and adds mix/IK/mesh + a LICENSE file.
- **Rive** — borrow: layered state machines (base / gesture / face / mouth / blink as parallel layers, lower layer wins on conflict), Any State for interrupts (point, thumbs-up from anywhere), Exit Time, additive/1D blends, data-binding-style inputs (`speed`, `talking`, `emotion` as numbers/bools/triggers) [11][14]. Ignore: `.riv`/editor (binary, splash/paid, redraw-and-rig art, no Python offline renderer).

### 3. Asset compatibility analysis

Assets: (a) chibi 24 single poses + 6 expressions; (b) bust 10 poses + mouth closed/half/wide/O + blink, all in **one identical pose**. No layers, rig, or in-betweens.

**Works as-is (any renderer, incl. current Canvas/Pillow):**
- Pose acting: cut between gestures/expressions on dialogue beats; hold with procedural life (breath bob ±few px, scaleY squash anchored at feet, tiny rotation sway, occasional idle-pose change). This is PixiJS `gotoAndStop` / Godot discrete track / IceBones attachment timeline in spirit.
- Bust talking **in the registered pose only**: mouth swap driven by audio amplitude (RMS + hysteresis + hold, mapping level→closed/half/wide, O for rounded vowels if phoneme data exists) — amplitude gating is standard for stylized avatars; true viseme lip-sync needs timed phonemes *and* a shape per viseme, and 4 shapes support only a coarse subset [22]. Blink swap on a seeded timer in that pose.
- Fake locomotion: translate across frame + step bob (sine, 2 bobs/stride), forward tilt, squash on landing; alternate walking-pose ↔ standing/side pose at step cadence for a crude 2-pose cycle; running pose + faster bob/lean + speed lines. Side/back views for direction changes (cut, don't morph).
- Transitions: 80–150ms alpha crossfade only between similar poses (ghosting/double-limbs otherwise); for gesture changes prefer hard cut + 100ms squash-pop — reads as intentional 2D acting.

**Needs new assets (no repo fixes this):**
- Expression × gesture combinations (expressions are full poses): requires face-region overlay extraction with registration (test: are heads pixel-aligned across poses? if yes, crop-patch overlay works cheaply; if no, needs layered redraw).
- Talking/blinking in the other 9 bust poses or any chibi pose: mouth/eye overlays per pose, or layered head.
- Real walk/run cycles, limb gestures, head turns: frame sequences (4–8 frames) *or* layered parts (head/torso/upper+lower arms/legs, with overlap at joints) + rig.
- Smooth expression morphs: in-between drawings or a rigged face.

**Dead ends for these assets:** Creature mesh-warping single poses (paid editor, stale WebGL runtime, deformation artifacts, no Python path); Rive re-rig (redraw in proprietary editor, `.riv` binary, splash/paid, WASM-only playback vs FFmpeg pipeline); Godot adoption (excellent animation system, but replaces Python/Canvas stack, GDScript authoring, Movie Maker/Xvfb offline rendering friction [16]); PixiJS adoption (solves a GPU batching problem you don't have; still no state machine/rig); IceBones as dependency today (immature, no blending, PixiJS renderer, license file missing).

### 4. Recommended architecture (reusable engine, stack preserved)

One **declarative character spec + deterministic evaluator**, two thin renderers:

```
character.json        atlas.png(s)
  poses: name -> {rect, anchor(feet), view, tags}
  overlays: mouth/blink/expression patches {rect, attach pose(s), offset}
  clips: name -> [{pose, dur}] or procedural params
  layers: base | gesture | face | mouth | blink   (Rive-style, priority order)
  states/transitions: conditions on inputs {speed, talking, emotion, trigger}
        |
  evaluate(t, inputs, seed) -> draw list [{image rect, x,y,scale,rot,alpha}]  (pure, fixed-step)
        |                                   |
  Canvas2D renderer (playground)     Python/Pillow renderer -> raw frames -> FFmpeg
```

- **Evaluator is the engine**; renderers only blit rects with transforms. Same spec + same `t` ⇒ identical frame in browser and video (golden-frame tests). Seeded RNG for blink/idle so renders are reproducible.
- **Layers, not one state machine:** base (idle/walk/run/sit/present, BlendSpace-style `speed` parameter), gesture one-shot (Any-State interrupt, exit-time return), face (expression), mouth (amplitude/viseme input), blink (timer). Later layers override earlier only for what they draw — Spine/IceBones track semantics.
- **Procedural "motors"** (Creature idea, trivial math): breathing, sway, step-bob, squash — parameters per state, applied as transform on the pose layer.
- **Timeline/cue script** for video: JSON cues `{t, set:{pose/emotion/talking}, trigger:point}`; playground sets the same inputs live. Engine is reusable across characters by swapping `character.json` + atlas.
- **Future-proof rig slot:** reserve spec sections `bones/slots/skins/timelines` (IceBones/Spine-shaped, region attachments, linear keys + your own mix) — evaluator gains a bone-transform pass when layered art exists; pose mode remains. Do not build this until layered assets are commissioned.
- No GPU, no new dependency: Canvas2D `drawImage` + Pillow `paste/transform` handle a handful of layers at 1080p easily; FFmpeg pipe unchanged.

### 5. Minimal implementation roadmap

1. **Atlas + manifest:** pack poses, record rect + feet anchor + view/tags; register bust mouth/blink overlays; test head-alignment across chibi poses for expression-patch feasibility.
2. **Evaluator v1 (JS + Python port, shared tests):** pose layer + procedural motors + crossfade/cut transitions + draw-list output; Canvas renderer; Pillow renderer to FFmpeg. Golden frames compared.
3. **State/layer system:** base/gesture/face/mouth/blink layers, inputs, Any-State gestures, exit times; cue-script playback for video, buttons/keys in playground.
4. **Talking:** amplitude analysis offline in Python (per-frame RMS → mouth shape, hysteresis) baked into cue track; WebAudio AnalyserNode equivalent live. Optional phoneme→4-shape mapping if TTS timings available [22].
5. **Fake locomotion:** walk/run states (translate+bob+tilt+pose alternation), direction views, sit/stand transitions.
6. **Only if new art is funded:** commission layered parts (or 6-frame walk cycle + mouth set per bust pose); add bones/slots/timelines evaluator pass; re-evaluate IceBones editor as authoring tool then.

## Could not verify

- IceBones license: README states MIT, root listing shows no LICENSE file [20]; also whether npm packages `@icebones/*` are actually published, and editor quality — not tested.
- Exact last-commit dates for PixiJS/Godot/Rive (activity inferred from stars/commits/releases on repo pages); Creature "updated Feb 6, 2022" from search index [19].
- Creature/Rive current pricing from secondary sources only [7][21]; not needed for the recommendation.
- Whether chibi heads are pixel-registered across poses (determines expression-patch trick) — needs the actual sprite sheet.
- No repo was run; performance claims are vendors'/docs', and none matter at one-character scale.

## Sources

[1] https://pixijs.com/7.x/guides/components/sprite-sheets
[2] https://pixijs.download/v5.4.0-rc.1/docs/PIXI.AnimatedSprite.html (API shape; current docs equivalent)
[3] https://spriteworkbench.com/guides/godot-atlastexture/
[4] https://github.com/jwp72/icebones/blob/main/docs/runtime-guide.md
[5] https://github.com/pixijs-userland/spine
[6] https://docs.godotengine.org/en/4.2/tutorials/animation/2d_skeletons.html
[7] https://github.com/pixhaus-app/pixhaus/blob/HEAD/docs/planning/skeletal-animation/Creature.md and https://www.thegeeksclub.com/platforms/creature/
[8] https://www.kestrelmoon.com/creaturedocs/Game_Engine_Runtimes_And_Integration/Phaser_Runtimes%20.html
[9] https://github.com/jwp72/icebones/blob/main/docs/json-format.md
[10] https://rive.app/docs/editor/manipulating-shapes/bones and https://rive.app/docs/editor/manipulating-shapes/manipulating-shapes
[11] https://rive.app/docs/editor/state-machine/states
[12] https://godotengine.github.io/godot-demo-projects/
[13] https://docs.godotengine.org/en/latest/tutorials/animation/animation_tree.html
[14] https://rive.app/docs/editor/state-machine/state-machine
[15] https://pixijs.com/blog/8.16.0 and https://github.com/pixijs/pixijs
[16] https://docs.godotengine.org/en/4.7/tutorials/animation/creating_movies.html
[17] https://github.com/kestrelm/Creature_WebGL
[18] https://charmotion.app/guides/rive-vs-lottie-performance
[19] https://github.com/yumuming?direction=desc&language=javascript&sort=updated&tab=stars (index snippet: Creature_WebGL updated Feb 6, 2022)
[20] https://github.com/jwp72/icebones
[21] https://github.com/rive-app/rive-runtime and https://charmotion.app/guides/what-is-rive
[22] https://charmotion.app/guides/lip-sync-vs-amplitude-talking-avatar
Also: https://github.com/godotengine/godot-demo-projects
