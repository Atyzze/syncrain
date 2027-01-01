# Handoff: the state of syncrain at build 52

What is true now, for a context that has just opened this tree. Where this page and the code
disagree, the code is right; fix the page in the same build. Each fact has one home; this page
points to it.

## Read first

This page, `docs/agent/NEXT_BUILD.md`, `docs/agent/WORKING_WITH_THE_OPERATOR.md`,
`docs/agent/ENVIRONMENT.md`, `docs/ROADMAP.md`; the rest when needed.

## Start here

1. Clone `main` from github.com/Atyzze/syncrain. Attach the repository with push access before
   pushing (`docs/agent/ENVIRONMENT.md`).
2. `tools/prepare_environment.sh --verify`, then `python3 tools/test_suite.py --lane all`. Between
   releases three checks fail by one (`docs/agent/NEXT_BUILD.md`).
3. `git log` on `main` since the last `syncrain build` commit: the operator edits there too.
4. Read what the operator sent last, and answer it in one plain sentence first.

## What is true now

* **What syncrain is**: syncrain backdrop, the rain for the whole session: the desktop wallpaper,
  the login screen and the lock screen (both optional), the web page and videos (the operator's
  name, 2026-10-15). NixOS is the base: its module gives the wallpaper, login screen and lock screen (build 32), and
  the flake's template a whole Plasma 6 desktop with all of it (`nixosModules.backdrop`, build 33);
  `install.sh` covers Arch, Debian, Fedora and openSUSE
  (each installed for real in a root of its own, `docs/agent/ENVIRONMENT.md`).
* **The operator's machine**: CachyOS, KDE Plasma 6 on Wayland, two screens, RTX 5090; its numbers
  in `docs/agent/TARGET_ENVIRONMENT.md`. It runs build 51 since 2026-12-22, with build 52's `Pam.qml` by hand since 2027-01-01.
* **How it works**: three hosts (native C on Wayland, GTK elsewhere and for `--screenshot`,
  `--record` and `--video`, the page in browsers), seven passes, the settings file, the login and
  lock screens, video: `docs/ARCHITECTURE.md`. Every option and how to use it: `docs/OPERATIONS.md`.
* **The default** is `config.json` at the top (the operator's of 2026-10-21, build 48), shipped in
  every release and read by `./install.sh` by default (written with the defaults when missing). The
  `syncrain` preset is made from it (`tools/build_assets.py --themes-only`, which also copies it to
  `syncrain/data/config.json`); the app's other defaults equal it and the page untouched saves it
  (`tests/unit/test_the_options.py`, the browser lane). To change a default: edit config.json,
  rebuild the themes, re-take the stream. Presets: syncrain, nixos, matrix.
* **The login and lock screens stay optional**: only `--login-screen` and `--lock-screen` touch
  them, and `-off` puts back what was there. `tests/unit/test_the_login_screen_is_optional.py` and
  `tests/unit/test_the_lock_screen_is_optional.py` hold every build to it. The lock screen is tested
  in a real headless KWin, and in use on the operator's desktop since build 26 (their request of
  2026-10-15 10:45 came from using it). Build 34 made it answer PAM after every screen went and
  one came back (kscreenlocker 6.7 frees the QML engine at zero views), keep a pending password from
  a second factor, take an empty answer to a visible prompt and ignore clicks while hidden. Both
  boxes say Caps Lock while it is on (the login box since build 50), tested with a real key press
  in a headless KWin (the lockscreen lane). **It depends on Plasma's locker, and a Plasma update can break it**: what it
  uses, the versions tried and what to do: `docs/ARCHITECTURE.md`, "What the lock screen needs from
  Plasma".
* **Boot stays plain text** (the operator, 2026-10-15): never the bootloader, the initramfs or a
  boot splash.
* **Stream**: `f951d3c9` since build 51 (the glow in ten bits, the snow added flake by flake); `4c2aeb91` in 50 (the operator's `smoothstep` in `hsv2rgb`, `composite.frag`); `dc1b15b8` in 49 (a trail's symbol stays as the head left it, `state.frag`); `b8c95b5e` in 48 (the operator's config.json of 2026-10-21); `c5c869a0` in 47 (the default from config.json); `0aa22037` 44 to 46 (the id names what the code computes, not its text; the
  same frame as 35 to 43 at a scale of 1); `1ad0a2dd` 35 to 43 (the new default, `composite.frag`
  to the spec, stricter colours and periods); `822ea58a` 29 to 34 (sentences' gaps and trails in `state.frag`); `85ace386` in
  28; `a9c058f3` 24 to 27; `f98ef1ca` in 23; `25b02556` in 22; `def5684f` 15 to 21; `c18f8be2` in 12
  to 14; `48e6bf9c` 3 to 11.
* **GitHub**: `main` holds builds 7 to 52, a commit `syncrain build <N>` each, a few
  documents-only commits between them, and before 52 its lock screen's fix (pull request 2).

## Done last

The review of build 33 (84 numbered items, in the operator's review document) was fixed in builds
34 to 41, one area a build, the most critical first (`docs/HISTORY.md`, "The review of build 33").
Since then the open items of `docs/ROADMAP.md` that can be done here, one area a build:

* **42** the lock screen: the rain rests at 10 fps after five minutes without input, the keyboard
  layout is named, Plasma's unseen lock wallpaper is a plain colour.
* **43** the login screen: KDE's wallet opens after greetd's text login too (force_run), and with
  SELinux the login screen's files are labeled and its refusals named by --diagnose.
* **44** the stream id: what the code computes (the grid, the clock, the looks and symbols) with the
  data files, so a comment no longer changes it; --scale below 1 keeps the screen's grid (L20, L11).
* **45** an SVG as the desktop's logo; background, mask, scale and layer in the settings
  file (a relative picture beside the file; the login screen's copy leaves them out and carries a
  file logo inside); a SeekHead in the page's WebM.
* **46** the lock screen's frame is the native wallpaper's to the pixel (the 2% was two Mesa
  versions in the lane); the GTK host at a fractional scale draws the screen's own pixels; the page
  keeps a logo given as a picture file's path.
* **47** the operator's reports of 2026-10-20: the lock screen's rest is a setting, off by default
  (`lock_rest`); a video has no loop crossfade (its first seconds were blurred), `--loop` gone;
  config.json is the default settings file and the source of the default preset (a stream change).
* **48** the operator's report of 2026-10-25 (120 to 401 MiB in 2 days): NVIDIA's 615 driver keeps
  about 16 bytes per sync object its `eglSwapBuffers` makes, freed only by `eglTerminate`; the
  native wallpaper makes OpenGL anew when the heap has grown 32 MiB (`render_renew`). Their
  config.json uploaded on 2026-10-21 is the default (a stream change).
* **49** the operator's request of 2026-10-30: a lit cell's symbol belongs to the drop whose head
  passed it last, scrambles only while that head is on it, then stays as the head left it and fades
  (the timed re-roll behind the head is gone; a stream change).
* **50** the operator's request of 2026-11-10: the login box says Caps Lock, as the lock screen's
  did; their colour line of 2026-11-05 released (a stream change); no fixed consolidation builds.
* **51** the glow round the symbols smooth, no longer pixelated (ten bits a colour; a stream change);
  the grid drawn cell by cell and the snow flake by flake (their request of 2026-12-22 for gains of
  25% and above: about 60% less drawing in software, 12% fewer watts on their card). Tried there.
* **52** the operator's report of 2027-01-01: with Plasma 6.8.4 the lock screen took no password any
  more after a wrong one and a quick right one. Tried there ("tested, repeated, works fine now").

## Waits on the operator

* Anyone booting Debian, Fedora or openSUSE with the login or lock screen (only the roots so far;
  Fedora's SELinux is untried).
* A video's watts against the live rain's, measured there.
* Caps Lock on their login and lock screens (build 50), and their colours with it.
* How fast the login screen comes up (`--diagnose`); the memory record after a day on build 48 or 49:
  the "OpenGL made anew" lines, what each gave back, and that nothing flashed on screen (KWin and
  NVIDIA, which the lanes do not have).
* The time of the next glow flare-up: two hours of frames show none (`docs/HISTORY.md`, build 12).

How to work with them: `docs/agent/WORKING_WITH_THE_OPERATOR.md`.
