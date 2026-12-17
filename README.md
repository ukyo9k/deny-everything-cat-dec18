# Deny Everything: The Cat on the Keyboard

[![make.fun · u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/ukyo9k/deny-everything-cat-dec18/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/ukyo9k/deny-everything-cat-dec18/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

Entry for the make.fun bounty
[Deny Everything: The Cat on the Keyboard](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7).

A ginger tabby sits squarely on the keyboard, one paw still planted on the
crushed keys, the other raised in a "wasn't me" wave — halo tilted, sweat
drop forming, huge innocent eyes looking anywhere but at you — while the
monitor glows with the `qwertyuiop / asd…kl; / zxc…nm,` gibberish it just
typed and popped keycaps fly off the board.

![entry preview](entry.png)

## How it works

`main.py` is pure Python standard library — no PIL, no assets, no network.
It draws the entire scene shape by shape (ellipses, polygons, capsules,
curves, and a tiny 5x7 block font for the gibberish) on a 2x supersampled
raster, box-downsamples it for anti-aliasing, and writes a 1024x1024 PNG
with its own `zlib`/`struct` PNG encoder. Output is deterministic.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (falling back to `./entry.png` if `/output` is
not writable): a 1024x1024 PNG, well under 1 MiB.
