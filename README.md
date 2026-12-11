# One Image: The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/sw897636-web/fridge-at-3am-20261211/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/sw897636-web/fridge-at-3am-20261211/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

A [make.fun](https://make.fun) bounty entry: a program that draws one PNG of
a fridge's secret 3 a.m. night life.

## The joke

The escaping ice cube. An ice-cube tray sits on the top shelf under the
fridge bulb's warm glow — but one cube is missing. A glossy wet streak runs
from the empty well, off the shelf edge, down to a tiny puddle on the shelf
below, where a droplet is caught mid-fall. The cube got out. No text, no
faces — the gap, the shine and the puddle tell the whole story in two
seconds, even at thumbnail size.

## How it works

`main.py` (Pillow + numpy only, no network, no external image generation)
draws the fridge interior at 3x supersampling on a 3072x3072 canvas —
vertical wall gradient, radial bulb glow, a soft light cone, dark shelves
with low-detail food silhouettes for context — then downscales to
1024x1024 with LANCZOS and writes exactly one file:

```
/output/entry.png   (MAKEFUN_OUTPUT_DIR, or /output by default)
```

The program is fully deterministic: no randomness, no clock, no network.
Running it twice produces a byte-identical PNG (verified, sha256
`f06f1e2cd2a41ac18cf437b8030ec229b41adb1620988a3488a19a5c355e7660`).

Output: valid PNG, 1024x1024, 219,222 bytes (cap: 1 MiB / 1024x1024).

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
