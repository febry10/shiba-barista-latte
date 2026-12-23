# Shiba Barista Latte Art

[![make.fun · u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![rank](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/febry10/shiba-barista-latte/rank.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![reward](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/febry10/shiba-barista-latte/reward.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)

Entry for the make.fun competition **"Shiba Barista Latte Art Sprint"**
(`u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f`).

## The picture

One original picture of a focused Shiba Inu dog dressed as a coffee shop
barista, carefully pouring latte art into a ceramic cup:

- A big orange-and-cream Shiba with tall pointy ears, furrowed
  concentration eyebrows and eyes fixed downward on the cup, wearing a
  dark-green barista cap and apron (heart on the pocket).
- Its right paw holds a tilted steel milk pitcher; a thin stream of steamed
  milk pours into a white ceramic cup on a saucer, where a white heart of
  latte art blooms on the coffee, with gentle steam rising.
- Warm café around it: sunny window, chalkboard menu reading
  "SHIBA BARISTA — LATTE ART", pendant lamps, a shelf of cups, a tip jar,
  coffee beans and a potted plant on the wooden counter.

## How it works

`main.py` is a single self-contained Python 3 program using **only the
standard library** (`zlib` + `struct` for the PNG encoder, `math`, `os`,
`sys`). It renders the whole scene with its own small vector renderer
(ellipses, polygons, rounded rects, thick lines, curves, gradients and a
tiny 5×7 bitmap font, all with 2×2 supersampling anti-aliasing) and writes
one PNG.

No network, no randomness, no time: the output is fully deterministic —
every run produces byte-identical output.

## Run it

```sh
python3 main.py
# writes /output/entry.png (1024x1024, ~57 KB)
```

`OUTPUT_DIR` overrides the output directory (used for local testing).

## License

MIT — see [LICENSE](LICENSE).
