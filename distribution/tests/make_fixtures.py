"""Regenerate the TIFF files in data/ (needs numpy, tifffile and imagecodecs).

Every group holds the same image saved uncompressed and compressed, so
SmokeTest.java can use the uncompressed file as the reference.
"""
from pathlib import Path

import numpy as np
import tifffile

DATA = Path(__file__).parent / "data"
LABELS = ["DAPI", "GFP", "mCherry"]
VARIANTS = {
    "none": {},
    "zlib": {"compression": "zlib"},
    "zstd": {"compression": "zstd"},
    "zstd-predictor": {"compression": "zstd", "predictor": True},
}


def main():
    DATA.mkdir(exist_ok=True)
    rng = np.random.default_rng(0)
    # 37 rows in strips of 16 leaves a short last strip.
    y, x = np.mgrid[:37, :41]
    base = np.stack([(x * 5 + y * 3 + 40 * c) % 251 for c in range(3)])
    base = base + rng.integers(0, 4, base.shape)
    stacks = {
        "gray8": base.astype("uint8"),
        "gray16": (base * 200).astype("uint16"),
        "gray32": (base / 7).astype("float32"),
    }
    for name, stack in stacks.items():
        for variant, options in VARIANTS.items():
            if name == "gray32" and "predictor" in options:
                continue  # floating point predictor: not supported by ImageJ
            tifffile.imwrite(
                DATA / f"{name}_{variant}.tif",
                stack,
                imagej=True,
                rowsperstrip=16,
                metadata={"axes": "CYX", "Labels": LABELS, "mode": "composite"},
                **options,
            )
    rgb = np.moveaxis(base, 0, -1).astype("uint8")
    for variant, options in VARIANTS.items():
        tifffile.imwrite(
            DATA / f"rgb_{variant}.tif", rgb, photometric="rgb",
            rowsperstrip=16, **options,
        )


if __name__ == "__main__":
    main()
