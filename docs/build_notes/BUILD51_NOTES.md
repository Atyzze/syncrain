# Build 51: a smooth glow round the symbols, drawn with less work

**Type: picture and performance; the picture changes** (stream `4c2aeb91` to `f951d3c9`: the glow is
smoother, so machines on build 50 and 51 stop matching to the pixel; the drops and their symbols
are the same). Made on 2026-12-22, from the operator's request of that day.

## The request

* "see if you can find any other performance gains? but not 1-5% gains, I'm talking 25% and above,
  in terms of less power/memory needed per frame or just in general a smarter more efficient way to
  get the same visual effects with less resources used" (2026-12-22 12:47).
* After trying it: "this build 51 isnt so much about reduced power gain as it is about cleaned up
  glyphs shade no longer looking pixelated" (2026-12-22 15:20). So the glow comes first below.

## What changed

* **The glow in ten bits**: it is multiplied by up to 9.5 (the default's bloom), and in eight bits
  its steps showed as squares round the symbols. Ten bits a colour take the same four bytes, and the
  glow is smooth.

The rest is the same picture for less work. 94% of a frame's drawing was the composite, where every
pixel worked out everything for itself.

* **The snow** (`flakes.vert`, `snow.frag`): a seventh pass draws a square around each flake and adds
  its light to the frame. Every pixel used to look for a flake in all four layers: over 40% of the
  composite, for the few percent of the screen that has one.
* **A cell's own values once a cell** (`cells.vert`): the grid is drawn as its cells, and a symbol's
  colours, its column's hue, the logo's turn and the clock's angles are worked out at a cell's
  corners, not at its thousands of pixels.
* **The blur** (`taps.vert`, `blur.frag`): the same 17 texels in 9 reads, its weights once a pass.
* All three hosts draw it: the native wallpaper and the lock screen (`passes.c`), the GTK host, the
  page. The native and GTK hosts' frames are equal to the pixel, as before.
* The scene file is `syncrain-scene-3`: a lock screen of an earlier build refuses it (its box works,
  without the rain); `./install.sh` rebuilds an installed lock screen, as at every build.

## Measured here (no graphics card: Mesa's software renderer, processor time a frame)

| Default look | Build 50 | Build 51 | |
| --- | --- | --- | --- |
| 3840x2160 | 1222 ms | 431 ms | -65% |
| 2560x1440 | 500 ms | 211 ms | -58% |
| 1920x1080 | 338 ms | 137 ms | -59% |

* What an ordinary pixel (no flake near, no logo) runs in the composite, by Mesa's own compilers for
  real cards: NVIDIA (TU102) 1,099 to 234 instructions, AMD (Navi 21) 1,010 to 241.
* The nixos preset gains as much. The matrix preset (no snow, logo or colour cycle) had little to
  lose: 298 to 205 instructions, and no gain in the software renderer.
* The picture against one drawn with a 16-bit glow, 20 looks and sizes: closer than build 50 in all
  of them (the default at 4K 43.6 dB, was 41.0), but with the bloom at 0, where build 50 is the
  reference itself. Mesa's software renderer cuts a ten-bit value off where a card rounds it, so a
  card should come closer still.
* The page and the desktop at the default glow: 0.35 of 255 apart on average, was 1.44; the browser
  lane now compares them at that glow.
* Where a flake lies over something already bright, the sum is up to 14 of 255 brighter than before
  (it is added after the soft clip): 0.02 to 0.04% of the pixels in the default look.

## Measured on the operator's desktop (RTX 5090, driver 620.85.02, 2026-12-22)

Watts over the idle desktop, each sweep over its own. Before: build 49 with their colour line, which
draws as build 50 does.

| | Before | Build 51 | Saved |
| --- | --- | --- | --- |
| 30 fps (as installed) | 8.5 W | 8.2 W | 0.3 W |
| 20 fps | 5.5 W | 4.3 W | 1.2 W |
| 15 fps | 3.6 W | 3.2 W | 0.4 W |
| Behind a maximized window (`pause_under` never) | 7.6 W | 7.1 W | 0.5 W |
| Behind a full-screen window | 7.7 W | 7.0 W | 0.7 W |
| GTK host, 30 fps | 8.9 W | 7.6 W | 1.4 W |

* Every one of the sweep's seven rows fell (build 4's timer the seventh), by 0.9 W on average (12%), and the idle desktop alone moved 0.5 W between the two
  sweeps: a small gain, not the 25% asked for. On this card most of a frame's energy is waking it.
* The native wallpaper took 20% less processor time over its five rows (1.94 to 1.71% of a core at
  30 fps); memory as before, 122 MiB.

## Tried and left out

* **Drawing only what changed**: 82 to 100% of the cells change every frame.
* **The glow at an eighth of the size**: little more to gain, and wrong on small and tall screens.
* **The background's gradient worked out at the corners too**: a value run between corners rounds by
  where the window is, and the native and GTK hosts differed by five values in a frame.

## The review of this build

An agent that did not write it read the change, ran 34 looks against build 50 and compiled every
shader for OpenGL ES 3.0 and OpenGL 3.3: nothing that stops the wallpaper, the lock screen or the
login screen from drawing or unlocking. Fixed in this build: the lanes' OpenGL renewal test (build
48) took Sway's empty screen for the first frame when run by itself, and now waits for the rain;
OpenGL's face culling is turned off, in case the lock screen's context comes with it on; a mask's mip
level at a flake's edge; a limit in the browser lane too loose to catch the fault it names. Found
before the review, by drawing the moments themselves: the snow's rows had to go round with its
32-bit fall counter, or a layer's flakes changed places once in some years (`tests/render/` follows
the snow across such a moment).

## What the operator does

* Unpack, `./install.sh`; the wallpaper restarts with it.
* On NixOS, log out and in after the switch: until then the lock screen's box may come without the rain.
* Look at the glow round the dim symbols: smooth, where it was made of small squares.

## Verification

582 passed in 865.56s (0:14:25)
