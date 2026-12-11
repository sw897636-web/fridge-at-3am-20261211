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

`main.py` (Pillow + numpy only, no network, no external image generation)
draws the fridge interior at 3x supersampling on a 3072x3072 canvas —
vertical wall gradient, radial bulb glow, a soft light cone, dark shelves
with low-detail food silhouettes for context, and the tray drawn big and
close so the empty well reads at thumbnail size — then downscales to
1024x1024 with LANCZOS and writes exactly one file:

```
/output/entry.png   (MAKEFUN_OUTPUT_DIR, or /output by default)
```

The program is fully deterministic: no randomness, no clock, no network.
Running it twice produces a byte-identical PNG (verified, sha256
`0175923f04f5c2fbe9e52c6aed3ee76cdfdc1c0bd11f0c85abdfbd4a332bc935`).

Output: valid PNG, 1024x1024, 183,245 bytes (cap: 1 MiB / 1024x1024).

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
