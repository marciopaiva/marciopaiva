"""Shared palette and SVG helpers for the profile generators."""
from html import escape

BG = "#070b14"
PANEL = "#0c1322"
PANEL2 = "#101a2e"
BORDER = "#1c2a45"
GRID = "#13203a"
TEXT = "#e4ecf7"
MUTED = "#7b8ba8"
CYAN = "#22d3ee"
SKY = "#38bdf8"
BLUE = "#3b82f6"
TEAL = "#2dd4bf"
INDIGO = "#818cf8"
RUST = "#fb923c"
GREEN = "#4ade80"

SANS = "'Segoe UI',Inter,Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Cascadia Code',Consolas,'SF Mono',Menlo,monospace"

# contribution levels, empty to busiest
LEVELS = ["#111c30", "#0e3a52", "#0e6a86", "#14a3c4", "#67e8f9"]


def esc(s) -> str:
    return escape(str(s), quote=True)


def svg(w, h, body, title=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">\n'
        f"<title>{esc(title)}</title>\n{body}\n</svg>\n"
    )


def text(x, y, s, size=16, fill=TEXT, font=SANS, weight=400, anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'
    )


def panel(w, h, rx=14):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{rx}" fill="{PANEL}" stroke="{BORDER}"/>'


def tag(x, y, label, color=CYAN, size=11.5):
    """Small square-ish tag; returns (svg, width)."""
    w = int(len(label) * size * 0.62) + 18
    body = (
        f'<rect x="{x}" y="{y}" width="{w}" height="22" rx="5" fill="{color}" fill-opacity=".10" '
        f'stroke="{color}" stroke-opacity=".40"/>'
        + text(x + w / 2, y + 15, label, size, color, MONO, 600, "middle")
    )
    return body, w


def tags(x, y, labels, color=CYAN, gap=7, size=11.5):
    out = []
    for lab in labels:
        b, w = tag(x, y, lab, color, size)
        out.append(b)
        x += w + gap
    return "".join(out)


def fade_in(body, delay, dy=8, dur=0.5):
    return (
        f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="{dur}s" begin="{delay:.2f}s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" dur="{dur}s" '
        f'begin="{delay:.2f}s" fill="freeze"/>{body}</g>'
    )
