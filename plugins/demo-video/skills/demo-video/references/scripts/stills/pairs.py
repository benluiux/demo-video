# Contact sheet of before | after pairs at half size, to pick which pairs go in the video and to check
# that each pair shows comparable data.
#
# usage: python pairs.py <before_dir> <after_dir> <out.jpg> <before_name>:<after_name> [...]
# Names may omit the extension (.png, .jpg and .jpeg are tried).
import os
import sys
from PIL import Image

if len(sys.argv) < 5:
    raise SystemExit("usage: pairs.py <before_dir> <after_dir> <out.jpg> <before>:<after> [...]")
before_dir, after_dir, out = sys.argv[1:4]
pairs = [p.split(":") for p in sys.argv[4:]]


def find(folder, name):
    for ext in ("", ".png", ".jpg", ".jpeg"):
        p = os.path.join(folder, name + ext)
        if os.path.isfile(p):
            return p
    raise SystemExit(f"not found: {name} in {folder}")


w, h = 756, 377
sheet = Image.new("RGB", (w * 2 + 10, (h + 10) * len(pairs)), "white")
for i, (b, a) in enumerate(pairs):
    bi = Image.open(find(before_dir, b)).convert("RGB").resize((w, h), Image.LANCZOS)
    ai = Image.open(find(after_dir, a)).convert("RGB").resize((w, h), Image.LANCZOS)
    sheet.paste(bi, (0, i * (h + 10)))
    sheet.paste(ai, (w + 10, i * (h + 10)))
sheet.save(out, quality=85)
print(out)
