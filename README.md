# One Image: The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/sw897636-web/fridge-at-3am-20261211/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/sw897636-web/fridge-at-3am-20261211/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

A [make.fun](https://make.fun) bounty entry: a program that draws one PNG of
a fridge's secret 3 a.m. night life.

## The joke

The escaping ice cube, caught in the act. An ice-cube tray sits on the
top shelf under the fridge bulb's warm glow — but one well is empty, and
the eighth cube is right there, half-melted and slumped over the tray's
front lip, dragging a melt trail down the shelf edge to a puddle on the
shelf below, where the last of a cube is still dissolving in ripple
rings. The cube got out, and you can see it going. No text, no faces —
the gap, the climber, the shine and the puddle tell the whole story in
two seconds, even at thumbnail size.

## How it works

`main.py` (pure Python standard library only — `zlib`, `struct`, `math`,
`os`, `binascii`; no third-party packages, no network, no external image
generation) draws the fridge interior directly at 1024x1024 with scanline
shape math and a coarse-grid bulb glow upsampled smoothly — vertical wall
gradient, warm radial glow, dark shelves with low-detail food silhouettes
for context, and the tray drawn big and close so the empty well reads at
thumbnail size — then encodes the PNG by hand (`zlib.compress` scanlines,
`struct` IHDR/IDAT/IEND chunks) and writes exactly one file:

```
/output/entry.png   (MAKEFUN_OUTPUT_DIR, or /output by default)
```

The program is fully deterministic: no randomness, no clock, no network.
Running it twice produces a byte-identical PNG (verified, sha256
`81930caf53cc3300a1897bcc18a353973fe732491cb56cef93959e71150ad529`,
including under `python3 -P -s` with numpy/Pillow imports blocked).

Output: valid PNG, 1024x1024, 239,716 bytes (cap: 1 MiB / 1024x1024).

## Run it

```sh
python3 main.py
# writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png)
```

## Files

- `main.py` — the drawing program (the entrypoint)
- `entry.txt` — static description of the entry (the program never writes it)
- `LICENSE` — MIT

## License

MIT — see [LICENSE](LICENSE).
