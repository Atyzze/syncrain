# Build 52: the lock screen opens again after a mistyped password

**Type: fix; the picture is the same** (stream `f951d3c9`, as build 51). Made on 2027-01-01, from the
operator's report of that day.

## The request

* "Something is broken with it that used to work but now doesn't"; "I know for a fact that I typed my
  password correctly because I have typed it with the characters visible" (2027-01-01 15:51).
* "mention the kde/plasma dependency that we hit, so we know in the future that might become another
  issue later if we update that repo again" (18:57).

## What was wrong

A wrong password, then the right one before PAM's delay was over, and no password was taken any more.
The lock screen keeps a password typed in that delay and hands it over when PAM asks again. It did so
inside the signal that asks. Plasma 6.8's locker notes the question only after that signal, so the
answer was lost, the question stayed open, and every later password waited for a question that
never came. Plasma 6.8.4 shows it (in Arch since 2026-12-06), 6.8.3 and 6.7.5 do not. Build 51 had not
touched this.

## What changed

* **The lock screen** (`Pam.qml`): a kept password is handed over after the signal. PAM is asked to
  start until its first question comes (6.8 runs it in a process of its own, which may not be up
  yet). "Unlocking failed" shows at once, and the next try comes about 3 s after the wrong one, as on
  6.7 (it had become nearly 6).
* **The Plasma dependency**, written down: what the lock screen uses of Plasma's locker, the versions
  tried, what to do after a Plasma update and how to get back in: `docs/ARCHITECTURE.md`, "What the
  lock screen needs from Plasma"; named in the README, `docs/OPERATIONS.md` and `docs/LESSONS.md`.
* **Tests**: two more in the lockscreen lane, by 6.8.4's rules; both fail on build 51.

## Measured here (headless KWin, words typed on its keyboard)

| Wrong, a second, then right | Build 51 | Build 52 |
| --- | --- | --- |
| Plasma 6.8.4 | stays locked | opens |
| Plasma 6.8.4, a real password by Arch's PAM rules | stays locked | opens |
| Plasma 6.8.3 | opens | opens |
| Plasma 6.7.5 | opens | opens |

On the operator's desktop: build 51 stayed locked (17:53); with this `Pam.qml`, "tested, repeated, works
fine now" (18:02).

**Not seen here**: 6.8's real lock with the rain drawn (KWin 6.8 needs a graphics card). The release's
lanes lock Plasma 6.7.5, the version `flake.lock` pins; the 6.8 rows above were run by hand.

## The review of this build

An agent that did not write it read the change against Plasma's source and ran it on 6.8.4, 6.8.3 and
6.7.5: no everyday fault, and nothing that opens without PAM's yes. Left for the next build, rarer, now
in `docs/ROADMAP.md`:

* Where PAM refuses without asking (faillock's `preauth` as `requisite`; Arch's default asks), a right
  password typed while locked out is kept and opens the screen by itself when the lockout ends, and
  "Unlocking failed" covers faillock's minutes. Build 51 did both on 6.7.5; on 6.8.4 the first is back
  with this fix.
* After fingerprint was chosen on Plasma 6.8's own lock screen, the locker never asks ours for a
  password. Not from this build.
* Parts of the fix that no test would miss yet.

## What the operator does

* Unpack, then `./install.sh`: the wallpaper restarts with it, and the login and lock screens you have
  installed are brought to build 52 too (the `Pam.qml` put in by hand is replaced by the same file).
* Lock, type a wrong password, then the right one at once: it opens about three seconds after the
  wrong one.
* After each Plasma update: the same test. If it ever stays shut: Ctrl+Alt+F2 or F3, log in,
  `loginctl unlock-sessions`.

## Verification

583 passed, 1 skipped in 974.39s (0:16:14)
