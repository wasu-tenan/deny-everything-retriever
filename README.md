# Deny Everything: The Golden Retriever Sofa Cushion

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/wasu-tenan/deny-everything-retriever/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/wasu-tenan/deny-everything-retriever/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

One editorial cartoon, drawn by a hand-written stdlib rasteriser: a golden
retriever sits proudly in the exploded middle cushion of a teal sofa —
3 exposed springs, 4 torn flaps, 14 fluff clusters (arms, floor drifts,
airborne puffs, one worn as a hat, one on his nose), 1 chewed remote,
1 picture knocked askew — wearing the half-lidded side-eye of a dog who
is certain nothing happened: "IT WAS LIKE THAT."

## Run

```sh
python3 main.py            # writes $MAKEFUN_OUTPUT_DIR/entry.png
                           # (default /output/entry.png), 1024x1024 PNG
```

No dependencies: shapes are filled scanline spans on a 2x supersampled
buffer, box-downsampled and PNG-encoded with `zlib`/`struct` only.
