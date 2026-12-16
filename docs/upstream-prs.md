# Pull requests for upstream (traumzip/Ounce2NX)

This fork has grown large: about 170 commits over upstream's v0.1.5, most of them made while
getting Zelda: Ocarina of Time to run. This page splits what could go back into small pull
requests, the way upstream's maintainer asked for them (issue #39, 2026-12-16):

- One fix or one switch per PR, each making sense on its own.
- Runtime fixes, switches and the Zelda profile are all welcome, each in its own PR. A runtime
  change must help every game and make none of the others worse.
- Each PR targets the latest release at the time it is opened (now v0.1.5).
- Each PR is tested on a console with Pokopia or Mario Tennis Fever, and says what it fixes and
  how it was tested.

The fork's commits mix several changes each, so a PR is a new branch from the release with the
one change ported onto it, not a cherry-pick. Nothing here includes game data.

## How a PR is made

1. Branch `pr/<name>` from the latest release tag.
2. Port the one change, with its host test from `tests/` when it has one.
3. Build the runtime, pack Pokopia or Mario Tennis Fever with it, and play a stretch on the
   console: boot, menus, a match or a walk, then the log. Compare with the release's runtime.
4. Open the PR with: what it fixes (the log line or symptom), what it changes, how it was tested
   (game, console, docked or battery, minutes, what was compared).

## The queue

Status: **ready** (branch made, waiting for a console test), **tested** (PR can be opened),
**open** (PR link), **later** (not ported yet), **no** (stays in the fork).

### Runtime fixes, on for every game

| # | PR | What it fixes | From | Status |
|---|---|---|---|---|
| 1 | Misaligned atomics | A game's atomic on an address that is not aligned faults on the Switch 1; the runtime emulates it (`src/runtime/misalign.c`, `tests/misalign_aarch64.c`). | EVT52-56 | open: [#90](https://github.com/traumzip/Ounce2NX/pull/90) |
| 2 | PACGA rewrite | `pacga` is not on the Switch 1's CPU; the rewrite gives the same result (`tests/rewrite_pacga_aarch64.c`). | early | open: [#91](https://github.com/traumzip/Ounce2NX/pull/91) |
| 3 | CASP register pairs | The CASP rewrite for every register pair (`tests/rewrite_casp_aarch64.c`, `tests/test_casp_registers.py`). Check against upstream's own CASP rewrite first. | early | not needed: v0.1.5's CASP rewrite passes both of the fork's CASP tests |
| 4 | Pinned threads | A thread the kernel pins (svc 0x36) may call almost no SVC; the runtime's wait moves outside the exception (`tests/status_locks.c`). Stops "Undefined System Call" kills. | EVT43-44, EVT169 | not needed: v0.1.5 has its own fix (`pinfault.c`); the status lines' locks it showed are open as [#87](https://github.com/traumzip/Ounce2NX/pull/87) |
| 5 | Leave the runtime's own memory out | Lazy memory leaves the runtime's own use out of the used and total memory the game is told (from WhiteCoreWebUI's fork). Games that check their budget at boot see only their own. Ask WhiteCoreWebUI whether they want to send it. | EVT199 | later |
| 6 | Copy engine ordering | Copy-engine work is ordered against the 3D work around it, so a copy cannot land under a draw that reads it. | EVT125, EVT141 | open: [#86](https://github.com/traumzip/Ounce2NX/pull/86), with `gpu_copy_sync` |
| 7 | Conditional rendering on the GPU | NVN conditional rendering is done on the GPU instead of the CPU. | EVT126, EVT137-138 | open: [#92](https://github.com/traumzip/Ounce2NX/pull/92), with `gpu_cond_wait` |
| 8 | Command memory from the game's request | deko3d queue command memory is sized from what the game asks for, and a queue's ring spills when its GPU is held. | EVT112, EVT116, EVT132-133, EVT149 | open: [#88](https://github.com/traumzip/Ounce2NX/pull/88) (channel ring, queue memory), [#89](https://github.com/traumzip/Ounce2NX/pull/89) (ring spill) |

### Switches, off unless a profile sets them

Each is documented in `docs/engine-switches.md`, with host tests in `tests/test_config_switches.py`.

| # | PR | Switch | From | Status |
|---|---|---|---|---|
| 9 | Handheld settings when docked | `game_mode = handheld` | EVT166 | open: [#78](https://github.com/traumzip/Ounce2NX/pull/78) |
| 10 | Priority after a graphics wait | `caller_priority` | EVT168 | open: [#79](https://github.com/traumzip/Ounce2NX/pull/79) |
| 11 | Convert textures at their bind | `tex_bind_convert` (found by WhiteCoreWebUI) | EVT178 | open: [#81](https://github.com/traumzip/Ounce2NX/pull/81) |
| 12 | Copy and compute waits | `gpu_compute_wait`; `gpu_cond_wait` goes with #7 and `gpu_copy_sync` with #6, which they need | EVT135-141 | `gpu_compute_wait` [#82](https://github.com/traumzip/Ounce2NX/pull/82), `gpu_copy_sync` [#86](https://github.com/traumzip/Ounce2NX/pull/86), `gpu_cond_wait` [#92](https://github.com/traumzip/Ounce2NX/pull/92) |
| 13 | Mesh draw cuts | `gpu_mesh_task_args`, `gpu_mesh_indexed`, `gpu_mesh_cull`, `gpu_mesh_batch` (one PR each; check which games use mesh shaders) | EVT130-177 | later |
| 14 | Pass timing | `gpu_draw_timing`, `gpu_queue_times` (one PR each) | EVT118, EVT168 | open: [#83](https://github.com/traumzip/Ounce2NX/pull/83), [#84](https://github.com/traumzip/Ounce2NX/pull/84) |

### Overlaps with upstream: talk first

| PR | Why not as it is |
|---|---|
| LZ4 memory packing (`memory_pack*`, `memory_oom_wait`) | Upstream's RAM compression does the same job; the merge keeps one or the other per run. Measure both on one game before proposing anything. |
| RomFS image (`tools/host/o2n_romfs_image.c`) | Upstream 0.1.5 packs many-file games into a few big files too. |
| Raw-address table for shaders (`xlate-host.json`, `o2nGlobal*`) | Upstream has its own raw window; only Zelda uses the table. |

### The Zelda profile

`games/oot-test`, as one PR once the runtime parts it needs are in: profile.ini, romfs.ini,
patches, notes. Its PROGRESS.md and pictures stay in the fork.

## What stays in the fork

The Zelda research tools and diagnostics (stall reports, pass mosaic, NaN hunt, shader bisect,
probes), and everything under `docs/zelda-evt/`.
