# The next build is 53

The first line is parsed: `# The next build is <N>`, exactly one above `BUILD_NUMBER`.

## Build 53

* Read what the operator sent last, and what they changed on `main` since build 52 (`git log`);
  answer in one plain sentence first.
* **Plasma is a dependency of the lock screen** (the operator, 2027-01-01): before anything else on
  it, see which Plasma they run and which were tried (`docs/ARCHITECTURE.md`, "What the lock screen
  needs from Plasma"). The lanes' pin is 6.7.5: moving it to 6.8 is the roadmap's first open item,
  and every move of `flake.lock` afterwards is a new Plasma to try by that list.
* Build 52 on their desktop: a wrong password and a quick right one unlock. Its review's rarer
  findings are the roadmap's next open items.
* Build 51 is on their desktop and measured (`docs/agent/TARGET_ENVIRONMENT.md`). If they ask for
  fewer watts again: fewer frames or `pause_under`, not faster drawing; and their idle desktop's
  memory clock, which no build of ours moves.
* Build 50 on their desktop: "Caps Lock is on" in the login box and the lock screen's box, on
  every screen, gone again with the key; the rain's colours as their line draws them.
* Build 48's renewal on their desktop: the record (`syncrain --diagnose`) should show "OpenGL made
  anew" about every six hours of drawing, each "after renewal" line back near the first heap,
  resident memory near its start, no flash. If renewals stopped by themselves (three that left the
  heap as high), the growth is not the driver's sync objects; look again at what grows. Left from
  the review: a screen that first draws resets the baseline.
* What the roadmap still has needs the operator's machine (booting NixOS and the other
  distributions, watts, Safari); ask them for what they see, or take what they ask next.
* No boot splash: never touch the bootloader, initramfs or Plymouth.

**Known blockers**: watts, NVIDIA's driver and Plasma's shell exist only on the operator's machine;
a real greetd and PAM only there too (the lanes speak to a stand-in). The page's Save inside the
claude.ai viewer needs the `downloads` capability on the artifact (publish with it).

**Acceptance**: what the operator asked works on the lanes that can show it; every lane passes.

## How to make a build

1. Make the change. Comments say why, not when; tests assert behaviour. To edit `index.html`,
   `python3 tools/build_web.py --strip` first (its data out of the way), then fill it again.
2. The stream (a shader, a preset, the atlas, a logo, or what `syncrain/stream.py` computes: the
   grid, the clock, the looks, the symbol tables) changes only on purpose: `python3
   tools/stream_freeze.py --write`, and the notes say machines stop matching.
3. Notes in `docs/build_notes/BUILD<N>_NOTES.md`: `# Build <N>: <what>`, a `**Type: ...**` line,
   the changes, what the operator does, and
   `## Verification` with the bare token GATE_RESULT.
4. Update `docs/ROADMAP.md`, `docs/agent/HANDOFF.md`, `docs/WHERE_WE_ARE.md`, and this page for
   the number after. Keep them short.
5. Release, detached (about ten minutes):
   `setsid nohup python3 tools/package_release.py --output <dir> > ../release.log 2>&1 < /dev/null &`
6. A failing gate puts `BUILD_NUMBER` back: fix the cause, run it again. Never edit the number.
7. Have an agent that did not write it review any change that runs on the operator's desktop;
   an everyday fault it finds goes first, anything rarer into the message and the next build.
8. Send no archive: the operator installs from git, the tool's own stays in `<dir>`. Republish the
   live page from `python3 tools/build_web.py --artifact <file>` (the page without its document), with
   the `downloads` capability.
9. Commit the tree as `syncrain build <N>` on `main` and push. A change as big as build 8 waits for
   the operator's trial first.

Three checks fail by one between releases (this page, `docs/WHERE_WE_ARE.md` and the handoff name
the build being made); they pass inside the gate.

## What not to do

* Ask GTK for an OpenGL version.
* Claim watts from the sandbox (no graphics card there).
* Change the stream in a build about something else.
* Hand over a patch or an archive, or push to the operator's own copy.
* Use long dashes.
* Touch how the machine logs in without `--login-screen`.
