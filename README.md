# Milo — Cutest Cat Photo Contest

[![Cutest Cat Photo Contest](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![Rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/ahmed1813544/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![Reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/ahmed1813544/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

Entry for the [Cutest Cat Photo Contest](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39) on make.fun.

## The picture

An original illustration of **Milo**, a big orange tabby kitten sitting on a
warm rug in soft sunlight, looking straight up at the viewer with huge
sparkling eyes. His front paws rest on a red ball of yarn (with a loose
strand curling away), and a tiny blue-and-purple butterfly hovers by his
ear, which he is clearly trying very hard not to chase.

## How it is made

`main.py` (Python 3.13, standard library only, no network access) draws the
whole picture in code — a small scanline rasterizer with 2x supersampling —
and writes it to `/output/entry.png` (1024×1024 PNG, well under 1 MiB).
The program is fully deterministic: two runs produce byte-identical output.

Run it locally with:

```sh
python3 main.py   # writes /output/entry.png (or ./entry.png as fallback)
```

## License

MIT — see [LICENSE](LICENSE).
