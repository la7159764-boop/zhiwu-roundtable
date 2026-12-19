"""Encode the Cycles frames for web delivery, plus a portable self-contained viewer."""

from pathlib import Path
import base64, json, os
from PIL import Image

root = Path(__file__).resolve().parents[1]
frames = root / "artifacts/studio"
web = root / "deliverables/studio"
names = "room panorama corner table guide library paper detail tea entry".split()


def pack():
    data = {}
    for name in names + ["plan"]:
        f = web / (name + (".svg" if name == "plan" else ".webp"))
        if name != "plan":
            source = frames / ("hq-" + name + ".png")
            if source.exists():
                with Image.open(source) as im:
                    assert im.width >= 1440 and (
                        im.width == 2 * im.height
                        if name == "panorama"
                        else im.width * 5 == im.height * 8
                    )
                    im.save(
                        f,
                        format="WEBP",
                        quality=95 if name in ("guide", "detail", "room") else 92,
                        method=6,
                    )
        mime = "image/svg+xml" if name == "plan" else "image/webp"
        data[name] = "data:" + mime + ";base64," + base64.b64encode(f.read_bytes()).decode("ascii")
    template = (web / "index.html").read_text(encoding="utf-8-sig")
    for script in ["archive.js", "book.js"]:
        template = template.replace(
            f'<script src="{script}"></script>',
            "<script>" + (web / script).read_text(encoding="utf-8-sig") + "</script>",
        )
    needle = "{} /* packed studio */"
    assert template.count(needle) == 1
    frames.mkdir(exist_ok=True, parents=True)
    (frames / "Zhiwu-Studio.html").write_text(
        template.replace(needle, json.dumps(data)), encoding="utf-8"
    )


if __name__ == "__main__":
    pack()
