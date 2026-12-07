"""Build a looping GIF from the per-Congress PNGs in INDEX.md order."""

import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
DURATION_MS = 500
FINAL_DURATION_MS = 5_000
WIDTH = 990
OUTPUT = ROOT / "congresses.gif"


def main():
    index = (ROOT / "INDEX.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \| \[PNG\]\((congress-\d{3}\.png)\) \|", index, re.M)
    if not rows or any(
        int(number) != i or filename != f"congress-{i:03d}.png"
        for i, (number, filename) in enumerate(rows, 1)
    ):
        raise ValueError("Expected consecutive Congress rows starting with Congress 1")

    frames = []
    for _, filename in rows:
        with Image.open(ROOT / filename) as source:
            rgba = source.convert("RGBA")
            background = Image.new("RGBA", rgba.size, "white")
            background.alpha_composite(rgba)
            height = round(WIDTH * background.height / background.width)
            rgb = background.convert("RGB").resize((WIDTH, height), Image.Resampling.LANCZOS)
            frames.append(rgb.quantize(colors=128, dither=Image.Dither.NONE))

    delays = [DURATION_MS] * (len(frames) - 1) + [FINAL_DURATION_MS]
    frames[0].save(
        OUTPUT, save_all=True, append_images=frames[1:],
        duration=delays, loop=0, disposal=1,
    )
    with Image.open(OUTPUT) as gif:
        assert gif.n_frames == len(frames) and gif.info["loop"] == 0
        for i, expected in enumerate(frames):
            gif.seek(i)
            assert gif.info["duration"] == delays[i], i
            assert gif.convert("RGB").tobytes() == expected.convert("RGB").tobytes(), i

    print(f"{len(frames)} frames; {DURATION_MS} ms each, final {FINAL_DURATION_MS} ms: {OUTPUT}")


if __name__ == "__main__":
    main()
