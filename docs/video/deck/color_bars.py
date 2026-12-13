"""Give each bar of the slide-5 ranking chart its own colour with native <c:dPt> elements (pptxgenjs has no per-point
fill). Colours come from .bar_colors.json, written by build_deck.js in category order."""
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def dpt(i: int, hexcol: str) -> str:
    return (f'<c:dPt><c:idx val="{i}"/><c:invertIfNegative val="0"/><c:bubble3D val="0"/>'
            f'<c:spPr><a:solidFill><a:srgbClr val="{hexcol}"/></a:solidFill></c:spPr></c:dPt>')


def main(deck: str) -> None:
    colors = json.load(open(os.path.join(HERE, ".bar_colors.json")))
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    bars = [n for n, b in parts.items() if re.match(r"ppt/charts/chart\d+\.xml$", n) and b'<c:barDir val="bar"/>' in b]
    if len(bars) != 1:
        raise ValueError(f"expected one horizontal bar chart, found {bars}")
    xml = parts[bars[0]].decode()
    if xml.count("<c:ser>") != 1 or "<c:dLbls>" not in xml:
        raise ValueError("ranking chart should have one series with data labels")
    xml = xml.replace("<c:dLbls>", "".join(dpt(i, c) for i, c in enumerate(colors)) + "<c:dLbls>", 1)
    parts[bars[0]] = xml.encode()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pptx").name
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)
    shutil.move(tmp, deck)
    print(f"coloured {len(colors)} bars in {bars[0]}")


if __name__ == "__main__":
    main(sys.argv[1])
