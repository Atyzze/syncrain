# Build 50: the login screen says Caps Lock; the operator's colour line

**Type: feature; the picture changes** (stream `dc1b15b8` to `4c2aeb91`: the operator's own line
in `composite.frag`, so machines on build 49 and 50 stop matching). Made on 2026-11-10, from the
operator's request of that day.

## The request

* "make sure the lock/login screen shows a warning somewhere when capslock is detected to be on"
  (2026-11-10 20:45).
* On their colour edit, uploaded to GitHub on 2026-11-05 outside a build: "leave the picture the
  change in for sure", one build with both; and "drop the cleanup rule" (2026-11-10 21:14): no more
  consolidation builds at numbers ending in 0.

## What changed

* **The login screen** (`syncrain/greeter.py`): every box says "Caps Lock is on" while it is, above
  what greetd says, and the line goes when Caps Lock does. It reads GDK's keyboard
  (`caps-lock-state`, what GTK's own password field watches): on Wayland, the modifiers KWin sends
  to the box that has the keyboard. Each change is a line in `login.log` with what the boxes say.
* **The lock screen** already said it (Plasma's keyboard indicator, as Plasma's own lock screen
  asks; build 27). Now its changes are in the locker's log too, with what the box says, and a
  machine without that indicator says so instead of staying silent.
* **The colours** (`composite.frag`, `hsv2rgb`): the operator's `smoothstep(1.0, 2.0, p)` in place
  of `clamp(p - 1.0, 0.0, 1.0)`. Each colour lingers a little on the pure hues and passes quicker
  through the ones between; the page, the desktop and the lock screen draw it alike. The stream
  freeze is re-taken for it.
* **The cadence**: build 50 is not a consolidation; the rule and its checks are gone
  (`tests/contract/test_the_working_documents_are_current.py` keeps the notes' Type line).
* **The browser lane** (`tests/browser/page.js`): the page's strip takes no clicks once it has faded
  until the pointer moves, and Playwright 1.63 checks what lies under a button before moving
  there, so it waited on the rain's canvas; build 49's tree failed the same way here. The test now
  moves the pointer to the button first, as a person does. The page is unchanged.

## Measured here (headless KWin 6.7.5, two screens, Caps Lock pressed through libei)

* Caps Lock on before the box or the lock came up, then off, on and off: every change said within
  half a second, by the login boxes (one line for all of them) and by each screen's lock box.
* The password typed after it went as typed: the login box logged in, the lock screen unlocked
  through PAM as before.

## The review of this build

An agent that did not write it read the change against GTK 4, Qt 6 and Plasma 6.7: no everyday
fault, nothing that can stop a login or an unlock, nothing typed in a log. Taken in this build: the
login box logs a Caps Lock already on at its start (where GDK knows it then, not on Wayland), the
lock screen logs the state each change left, and the new tests show the greeter's log when they
fail and cover Caps Lock already on. Left (an open item): GDK's state may be the Caps Lock light, so
with the XKB option `grp_led:caps` the note would follow the second layout, as GTK's own password
field does.

## What the operator does

* Unpack, then `./install.sh`: the wallpaper restarts with it, and the login and lock screens you
  have installed are brought to build 50 too.
* At the login screen and the lock screen: press Caps Lock; "Caps Lock is on" shows in the box on
  every screen, and goes when pressed again.
* The rain's colours: your line, as you uploaded it.

## Verification

574 passed, 1 skipped in 1274.38s (0:21:14)
