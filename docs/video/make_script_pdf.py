"""Render docs/video/SCRIPT.md as a large-print reading PDF (docs/video/SCRIPT.pdf) with headless Chrome."""
import html
import os
import re
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """
@page { size: Letter; margin: 0.75in 0.85in; }
body { font-family: Charter, Georgia, serif; font-size: 13.5pt; line-height: 1.55; color: #1f2a3a; }
h1 { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 20pt; margin: 0 0 4pt; }
.lede { font-size: 10.5pt; color: #5b6472; margin-bottom: 18pt; }
.block { break-inside: avoid; margin: 0 0 16pt; }
.cue { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt; color: #8a3b12; letter-spacing: 0.02em; margin-bottom: 3pt; }
.cue b { color: #1f2a3a; }
code { font-family: Menlo, monospace; font-size: 10pt; }
"""


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def to_html(md: str) -> str:
    title, rest = md.split("\n", 1)
    paras = [p.strip() for p in rest.strip().split("\n\n")]
    lede, blocks = paras[0], paras[1:]
    out = [f"<h1>{inline(title.lstrip('# '))}</h1>", f"<p class='lede'>{inline(' '.join(lede.split()))}</p>"]
    for b in blocks:
        head, body = b.split("\n", 1)
        m = re.match(r"\*\*\[(.+?)\] (.+?)\*\* \*(.+?)\*$", head)
        if not m:
            raise ValueError(f"unexpected script block header: {head!r}")
        out.append(f"<div class='block'><div class='cue'><b>{m[1]} · {inline(m[2])}</b> &nbsp; {inline(m[3])}</div>"
                   f"<div>{inline(' '.join(body.split()))}</div></div>")
    return f"<!doctype html><meta charset='utf-8'><style>{CSS}</style>" + "\n".join(out)


def main() -> None:
    src = open(os.path.join(HERE, "SCRIPT.md"), encoding="utf-8").read()
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(to_html(src))
    out = os.path.join(HERE, "SCRIPT.pdf")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out}", f.name],
                   check=True, capture_output=True)
    os.unlink(f.name)
    print(out)


if __name__ == "__main__":
    main()
