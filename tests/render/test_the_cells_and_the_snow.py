"""The frame drawn cell by cell, and its snow flake by flake (cells.vert, flakes.vert): no pixel left
out between two cells, nothing outside the viewport, and the snow only where a flake is.

Until build 50 one triangle covered the screen and every pixel worked out everything; what can go
wrong since is a seam between cells, or a flake over a neighbouring monitor in one X11 window.
"""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from tests.conftest import app_env
from tests.support import MOMENT

PROBE = """
import json, sys
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk
Gtk.init()
ctx = Gdk.Display.get_default().create_gl_context()
ctx.realize(); ctx.make_current()
from syncrain import gl
from syncrain.app import gl_context_problem
from syncrain.renderer import Renderer
use_es, _ = gl_context_problem(ctx, Gdk)
W, H, X, Y, MOMENT = int(sys.argv[1]), int(sys.argv[2]), 37, 21, float(sys.argv[3])
BIG = (W + 2 * X, H + 2 * Y)
MARK = bytes([255, 0, 255, 7])                  # alpha 7: no frame has it

def target(w, h):
    fbo, tex = gl.gen_framebuffer(), gl.gen_texture()
    gl.glBindTexture(gl.GL_TEXTURE_2D, tex)
    gl.glPixelStorei(gl.GL_UNPACK_ALIGNMENT, 1)
    gl.glTexImage2D(gl.GL_TEXTURE_2D, 0, gl.GL_RGBA8, w, h, 0, gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, MARK * (w * h))
    gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, fbo)
    gl.glFramebufferTexture2D(gl.GL_FRAMEBUFFER, gl.GL_COLOR_ATTACHMENT0, gl.GL_TEXTURE_2D, tex, 0)
    return fbo

def frame(renderer, x, y, w, h):
    fbo = target(w, h)
    renderer.render(MOMENT, fbo, x, y, W, H)
    gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, fbo)
    data = gl.read_pixels(0, 0, w, h)
    return [data[i * w * 4:(i + 1) * w * 4] for i in range(h)]

def made(**look):
    r = Renderer(theme="nixos", glyphs="theme", **look)
    r.init(use_es)
    return r

snow = made()
alone, inside = frame(snow, 0, 0, W, H), frame(snow, X, Y, *BIG)
snow.release()                                  # a process draws one look at a time (renderer.Shared)
bare = frame(made(snow="off"), 0, 0, W, H)
cut = [row[X * 4:(X + W) * 4] for row in inside[Y:Y + H]]
around = b"".join(inside[:Y] + inside[Y + H:] + [row[:X * 4] + row[(X + W) * 4:] for row in inside[Y:Y + H]])
a, b = b"".join(alone), b"".join(bare)
changed = darker = 0
for i in range(0, len(a), 4):
    p, q = a[i:i + 3], b[i:i + 3]
    changed += p != q
    darker += any(x < y for x, y in zip(p, q))
print(json.dumps({"holes": sum(a[i + 3] != 255 for i in range(0, len(a), 4)), "same": b"".join(cut) == a,
                  "leaked": around != MARK * (len(around) // 4), "changed": changed / (W * H), "darker": darker}))
"""


@pytest.mark.parametrize("size", [(640, 360), (641, 363), (1000, 700), (333, 770)], ids=lambda s: f"{s[0]}x{s[1]}")
def test_cells_leave_no_gap_and_flakes_stay_in_their_place(x_display, root, size):
    done = subprocess.run([sys.executable, "-c", PROBE, str(size[0]), str(size[1]), str(MOMENT)], cwd=root,
                          env=app_env(x_display, SYNCRAIN_GL_DEBUG="1"), capture_output=True, text=True, timeout=240)
    assert done.returncode == 0, done.stdout + done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["holes"] == 0, "pixels between cells that nothing drew"
    assert out["same"], "a viewport beside another draws another frame than alone"
    assert not out["leaked"], "drawn outside its viewport"
    assert 0.001 < out["changed"] < 0.08, "the snow is not where its flakes are"
    assert out["darker"] == 0, "snow only adds light"


FALL = PROBE[:PROBE.index("def frame(")] + """
H = 1080                                        # a unit of the snow is a pixel
def picture(r, moment):
    fbo = target(W, H)
    r.render(moment, fbo, 0, 0, W, H)
    gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, fbo)
    data = gl.read_pixels(0, 0, W, H)           # rows bottom to top
    return [data[i * W * 4:(i + 1) * W * 4] for i in reversed(range(H))]

r = Renderer(theme="nixos", glyphs="theme", density=0, logo="none", glow=0, bg_gain=0)
layer = dict(r.th["snow"][3], density=1.0, sway=0)
r.th["snow"] = [layer]
r.init(use_es)
fall = int(layer["speed"])                      # pixels a second

def apart(moment):
    now, later = picture(r, moment), picture(r, moment + 1)
    a, b = b"".join(now[:H - fall]), b"".join(later[fall:])
    assert max(a[0::4]) > 100, "no snow"
    return sum(abs(x - y) for x, y in zip(a[0::4], b[0::4])) / (len(a) // 4)

wrap = r.epoch0 + 2 ** 32 / fall                # the fall offset goes round its 32 bits here
print(json.dumps({"usual": apart(MOMENT), "round": apart(round(wrap - 0.5, 3))}))
"""


def test_the_snow_falls_on_through_the_moment_its_counter_goes_round(x_display, root):
    """Each layer counts how far it has fallen in 32 bits, which go round after some years. The same
    flakes must be there a second later, a second's fall lower, then as at any other moment."""
    done = subprocess.run([sys.executable, "-c", FALL, "640", "1080", str(MOMENT)], cwd=root,
                          env=app_env(x_display), capture_output=True, text=True, timeout=240)
    assert done.returncode == 0, done.stdout + done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["round"] < out["usual"] * 2 + 0.5, f"other flakes after the counter went round: {out}"
