# Architecture

How a frame is made and put on screen. Options and recipes: `docs/OPERATIONS.md`.

## The promise

A frame is a pure function of the UTC clock and a channel name: nothing stored, nothing loops.
Machines with synced clocks and the same stream id draw the same frame.

## Clock and channel (`syncrain/engine.py`)

* Time: whole seconds since 2024-01-01 UTC (32 bits) plus the fraction, on a millisecond grid.
* Channel: the FNV-1a hash of its name.
* All randomness is integer hashing (`lowbias32`), bit-exact on every GPU.
* Anything periodic runs whole cycles per hour, so nothing jumps when the hour restarts.

## Seven passes (`syncrain/data/shaders/`)

1. **state**: 64 columns of cells; each column gets one spawn chance a second, and every drop's
   speed, trail and glyphs come from hashes of (channel, column, second).
2. **field**: a 5x5 blur of the state, for glow.
3. **glyphs**: the characters at a quarter of the resolution, the bloom source (ten bits a colour,
   as the blurs: the bloom is multiplied after).
4. **blur**, horizontal.
5. **blur**, vertical.
6. **composite**: background, glyphs, bloom, logo.
7. **snow**: each flake's light added to the frame.

Passes 3 and 6 draw the grid as its cells (`cells.vert`), so what a cell's pixels share (its symbol's
slot and colours, its column's hue, the clock's angles) is worked out at its corners. Pass 7 draws a
square around each flake (`flakes.vert`; the squares to look in: `engine.flake_grid`), so a pixel away
from every flake does nothing for the snow. Both hand every value from corner to pixel flat, or the
hosts would round it differently. `renderer.VERTEX` says what each pass is drawn as.

Data: `syncrain/data/themes.json` (the presets), `syncrain/data/glyphs.png` (489 shipped glyphs: code,
katakana, hiragana, kanji, Cyrillic, Greek, Arabic, French, 125 Egyptian hieroglyphs) and the NixOS
logo (CC BY 4.0), made by `tools/build_assets.py`; syncrain's logo by `tools/build_logo.py`. The
logo turns, drifts and cycles colour, against burn-in; nothing flashes.

## Symbols (`syncrain/glyphs.py`)

* Sets of characters, each with a weight or a share: the preset's, or a symbols file's
  (`~/.config/syncrain/glyphs.json`). A drop's symbol: a set by its share, then one of its
  characters, all alike (`pickGlyph` in `state.frag`).
* A wallpaper's atlas holds only the glyphs its sets use: shipped ones copied from `glyphs.png`,
  others drawn from this machine's fonts (fontconfig) and cached in `~/.cache/syncrain/`.
* The drops are the channel's on every machine; which symbol they show is the sets'.

## Three hosts

* **Native wallpaper** (`syncrain/native/`, C), on Wayland. `syncrain` (Python) prepares the scene
  (shaders, textures, fixed uniforms, the KWin script, the fallback command) in a memfd and
  `execve`s the program: same pid, no Python or GTK left. One EGL context for every screen,
  layer-shell surfaces, frames paced like GTK's (presentation feedback and frame callbacks). What a
  frame computes on the processor is ported from Python bit for bit (`tests/native/`). A failure
  before the first frame hands over to the GTK host, and so does a scene the program cannot read
  (another build's: the GTK host's command is in its environment too, `SYNCRAIN_FALLBACK_*`, which an
  earlier program passes by); a lost compositor, or 5 s of frames that cannot be shown, exits with
  status 1 so the service restarts it (slowing to one try in two minutes, 30 in ten minutes at most).
* **GTK host** (`syncrain/app.py`, `syncrain/renderer.py`): X11, windows, `--screenshot`,
  `--record`, `--video`, and the fallback. A GLArea per viewport, OpenGL through libepoxy (`syncrain/gl.py`),
  `GSK_RENDERER=gl` and `GDK_DISABLE=dmabuf`.
* **Web page** (`index.html`, at the top): WebGL2, one self-contained file; `tools/build_web.py`
  fills its data blocks (shaders, presets, images, the build) in place, and writes the live page's
  copy (`--artifact`). Its settings panel edits one settings object, drawn live, and saves it as
  the settings file the desktop reads (below). It builds the atlas as `glyphs.resolve` does (only
  the glyphs used, the words' first), copying shipped glyphs from `glyphs.png` and drawing others
  with the browser's fonts.

The lanes compare them: native and GTK host to the pixel (at whole-number scales; at 125% or 150%
GTK draws more pixels and scales them down), the page within texture filtering.

## The look (`syncrain/engine.py`, `compose`)

* A look is a preset (themes.json's `themes`: syncrain, the default, nixos, matrix) with the settings over it: the rain's
  gradient (dark, middle, bright, leading) and glow, the background gradient and vignette, the logo
  and its size and colour cycle, the rain's colour cycle and flavours, the hidden words. Every host
  draws from the composed look (the page's `composeLook` does the same).
* **Flavours** (`rain.glsl`, `flavourTurns`): each of the 64 columns turns the gradient round the
  hue wheel by k/N of a turn, k by the channel's hash or, as a wave, in order across the stream; the
  glow beside a column follows it. **Cycle** turns every flavour together (`uRainHueCph`). One
  flavour skips the turn, so a preset with one (nixos) draws the picture it always drew.
* **The logo** (`syncrain/logo.py`): syncrain's own (drawn in `logo-syncrain.svg`, its texture made
  by `tools/build_logo.py`), the NixOS snowflake, or a picture made into the same kind
  of texture (a square, the picture in its middle two thirds, its own average colour under its
  see-through pixels). The page makes it and keeps it in the settings file as a PNG, used as it is.
  One colour over it (`uLogoTint`) keeps its shape and replaces its colours, and its glow's.

## The settings file (`syncrain/app.py`, `CONFIG_KEYS`)

* `syncrain-config-1`: the picture options by name (`bg_gain` for `--bg-gain`), `null` for the
  preset's, and `glyphs`, a symbols file's sets; build 21's `theme` and `rainbow` still read. Read before the command line, as if its options were
  typed first, so they are checked the same way and the command line goes over them.
* `config.json` at the repository's top is the default settings file: `tools/build_assets.py` makes
  the `syncrain` preset from it (a null keeps the preset's value) and copies it to
  `syncrain/data/config.json` (`--write-config`); the app's other defaults (`channel`, `fps`,
  `pause_under`, `lock_rest`) equal it, and the page untouched saves it (tests hold all three).
* `--config FILE`, else `~/.config/syncrain/config.json` when it is there. The page checks what it
  loads and saves the same way (`readSettings`, `checkGlyphs`), so a file it saves is one the
  desktop takes; the browser lane draws one on both and compares.
* The login screen's rain reads a copy in `/usr/local/lib/syncrain/config.json`.

## The login screen (`syncrain/login/`, `syncrain/greeter.py`, `syncrain/greetd.py`)

* greetd runs `login.sh` as its user `greeter`; that runs KWin, and in it the native wallpaper and a
  GTK box on the overlay layer, one per screen sharing what is typed.
* The box speaks greetd's IPC (JSON over its socket): the password to PAM's first prompt, further
  prompts shown in the box. greetd checks it and starts the session once KWin is gone.
* While Caps Lock is on, every box says so above greetd's words (GDK's keyboard, `caps-lock-state`),
  as the lock screen's box does.
* No login (no marker file): `login.sh` hands over to greetd's text login.
* Installed to `/usr/local/lib/syncrain` (root's files, links followed), state and logs in
  `/var/lib/syncrain-login` (greetd's user's alone), the greeter's settings fresh at every start, its
  cache kept while the build stays. Only greetd's `[default_session]` changes
  (`syncrain/greetdconf.py`, which reads the config line by line as greetd does, not as TOML, and
  reads its edit back before writing it); greetd's command reads `login.sh` with `sh`, so a policy
  that refuses to run it leaves greetd's text login.
* After the login, Plasma's splash and wallpaper show a still frame of the rain (`syncrain/handover.py`).
* Only `install.sh --login-screen` puts any of it there, with a record of what started at boot
  before (`/etc/greetd/display-manager.before-syncrain`) that `--login-screen-off` goes back to.

## The lock screen (`syncrain/lockscreen/`)

* KWin 6 lets no other locker in (no ext-session-lock): Plasma's own, `kscreenlocker_greet`, which
  KWin starts, loads `lockscreen/LockScreen.qml` from the shell package plasmashellrc names, else
  the one `PLASMA_DEFAULT_SHELL` names. `install.sh --lock-screen` sets that, with
  `QML_IMPORT_PATH`, in a drop-in for KWin's unit alone: Plasma's shell keeps its layout under its
  own package's name and never sees it.
* The package `org.syncrain.lockscreen` (falling back to `org.kde.plasma.desktop`) is QML only: one
  conversation with the `authenticator` the locker gives it for all screens (`Pam.qml`, a singleton
  on the locker's one engine), by the rules of Plasma 6.7 and 6.8 (PAM restarted only after a
  refusal's delay; a kept password handed over after the question's signal, never inside it),
  and on each screen the box (`Box.qml`, the login box's look), showing what `Shared.qml` (another
  singleton) holds for all of them: what is typed, the eye, and whether the box is up (a key or a
  moved pointer, then a minute); PAM decides. The rain and the Caps Lock note (Plasma's keyboard indicator,
  as Plasma's own lock screen has it) come through Loaders, so the box works without them.
* The rain is `SyncRain` (`rainitem.cpp`, the QML module `org.syncrain`): the native passes into a
  framebuffer on Qt Quick's OpenGL context, from the scene file `syncrain --write-scene` writes; the
  native wallpaper rewrites it at every start (the GTK host does not; `install.sh` writes it too),
  so the lock screen draws the desktop's settings and runs no Python. A `lock_rest` above 0 adds a
  `lock-rest` line to the scene (only then: a lock screen built before it refuses the line); the
  item's `rest` sets `Shared.restMs`, and the rain draws 10 fps after that long untouched.

### What the lock screen needs from Plasma

It runs inside Plasma's locker and talks to parts Plasma promises nobody, so **any Plasma update can
break it**, as 6.8.4 did (build 52). The wallpaper and the login screen do not depend on them.

| What it uses | Where | If Plasma changes it |
| --- | --- | --- |
| `authenticator` (package `kscreenlocker`): its signals, their order, `respond`, `startAuthenticating`, `inPasswordDelay` | `Pam.qml` | the right password may not unlock |
| `lockscreen/LockScreen.qml` in the package `PLASMA_DEFAULT_SHELL` names | `LockScreen.qml`, the drop-in | Plasma's own lock screen comes instead |
| Qt Quick on OpenGL | `rainitem.cpp` | the box on black, no rain |
| `org.kde.plasma.private.keyboardindicator`, `...workspace.keyboardlayout`, `...private.sessions` | `CapsLock.qml`, `KeyboardName.qml`, `Suspend.qml` | that note or button is missing |

Tried with a real lock, a wrong password and a quick right one: **6.7.5, 6.8.3 and 6.8.4**. The lanes
lock only what `flake.lock` pins, 6.7.5. Plasma 6.8 also remembers a way to unlock chosen on its own
lock screen: with fingerprint chosen there, it never asks for the password on ours (a roadmap item).

After a newer Plasma, on a desktop or by moving the pin:

1. Lock, type a wrong password, then the right one at once: it opens about 3 s after the wrong one.
   More than two wrong ones in a row and PAM itself locks the account for a while (Arch: 10 minutes).
2. If it stays shut: another console, `loginctl unlock-sessions`; `./install.sh --lock-screen-off`
   gives Plasma's own lock screen back until syncrain's is fixed.
3. To find what changed, compare `greeter/` of github.com/KDE/kscreenlocker between the two versions'
   tags, `pamauthenticators.cpp` and `pamauthenticator.cpp` first. Then add the version here.

## Video (`syncrain/video.py`, the page's `makeVideo`)

* The GTK host draws each frame off the screen at the video's size, in slices of a tenth of a second
  per frame callback, and pipes it to ffmpeg (H.264 or VP9 in BT.709, or a GIF with one palette),
  as `NAME.part.EXT`, renamed when whole. The page encodes with WebCodecs and writes the WebM itself.
* Frame k is the moment t0 + k / fps, drawn as it is (`video.plan`): nothing faded or blended in.
  Python and the page do the same sums, halves rounded up; the browser lane compares their frames
  with each other and with the app's.

## When a frame is drawn (`syncrain/pacing.py`, `syncrain/native/timing.c`)

Each screen draws for the refresh it will be shown on, every Nth refresh so the rate stays at or
under `--fps`. The lead before that refresh moves half a millisecond toward whichever side the
compositor reports a miss on.

## Covered screens (`syncrain/hidden.py`, `syncrain/native/kwin.c`)

KWin asks covered wallpapers for frames anyway. On KDE, with `--pause-under maximized` or
`fullscreen` (the default is `never`), syncrain loads a small KWin script that says which screens a
maximized or full-screen window covers; those stop drawing until they show again.

## Memory and power

* The measurements on the operator's machine: `docs/agent/TARGET_ENVIRONMENT.md`. The watts follow
  the frames, not the pixels or the language; syncrain's own state is a few MiB.
* NVIDIA's explicit-sync leak (`docs/LESSONS.md`) is turned off for syncrain's own process
  (`syncrain/app.py`, `avoid_the_explicit_sync_leak`).
* The C heap keeps what is freed until asked: both hosts hand it back after the first frames and
  every five minutes after. The native wallpaper keeps a record (`record_memory`).
* NVIDIA's 615 driver keeps about 16 bytes for every sync object, and its `eglSwapBuffers` makes
  them; only `eglTerminate` gives them back. When the heap has grown 32 MiB past what it held once
  the screens had drawn, the native wallpaper makes OpenGL anew between two frames
  (`render_renew`): the textures read back from the card, the shaders' sources kept from the scene,
  every screen's Wayland surface kept, so the last frame stays on screen meanwhile (build 48).
* The picture options (`--speed`, `--glow` and the rest, `engine.LOOK`; `--bg-gain` the
  renderer's) are uniforms set once.

## Builds and the stream (`syncrain/build.py`)

* `BUILD_NUMBER` is the only identity; there are no versions.
* The stream id is the start of a SHA-256 over the files that decide the picture (`STREAM_FILES`:
  presets, pictures, shaders, and `data/stream-reference.json`, what the code computes from them:
  every preset's native scene with and without settings that change it, the grid at every size and
  `--scale`, the clock, seeds, fits; `syncrain/stream.py`). Results, not text: a comment changes
  nothing. The C host and the page are held to the Python host's frame by their tests.
  `tests/fixtures/stream_freeze.json` freezes the files, `tools/stream_freeze.py` computes the
  reference again and names the part that moved, and `--write` takes both again, on purpose.

## Packaging and release

* `install.sh` (Arch, Debian, Fedora, openSUSE: `set_packages`): the family's packages, the app in `~/.local`, the native wallpaper built with gcc, an
  optional systemd user service.
* `nix/package.nix`: the package (the native wallpaper and the login screen's Python in `libexec/`),
  with NixOS and home-manager modules beside it; the NixOS module also builds the login screen's
  folder (greetd's command) and points KWin at the lock screen (`nix/lockscreen.nix`);
  `nix/backdrop.nix` is the flavour (Plasma 6 with all of it) and `nix/template/` the flake
  `nix flake init -t` makes from it.
* `tools/package_release.py`: bump, rebuild the pages, run every lane, stamp the notes, write
  `SYNCRAIN<N>.tar.zst`.
