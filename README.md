# Deny Everything: The Cat on the Keyboard

A one-frame comedy picture for the make.fun judged-picture competition:
an orange tabby caught sitting at the keyboard, both paws still planted
on the keys, the screen behind it full of typed gibberish
(`ASDFGHJKL;` …) in an "IMPORTANT FILE" — while it stares at the viewer
with huge innocent eyes and insists, in a speech bubble, "I DIDN'T DO IT!"

## How it works

`main.py` uses only the Python standard library. It procedurally draws
the scene (gradients, ellipses, polygons, thick lines, arcs, a tiny 5x7
bitmap font for the gibberish and speech bubble) at 2x supersampling,
box-downscales to 1024x1024 for anti-aliasing, and encodes the PNG by
hand with `zlib`/`struct`.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, well under 1 MiB), falling back
to `./entry.png` next to the script if `/output` is unavailable.

[![make.fun](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/mytlyy0745/deny-cat-keyboard-20261217/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/mytlyy0745/deny-cat-keyboard-20261217/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
