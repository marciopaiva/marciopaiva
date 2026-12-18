"""Generates the static profile cards: header, about, section titles, projects and footer.

Star counts are read from the GitHub API when GH_TOKEN is set; otherwise the
fallback values below are used.
"""
import json
import math
import os
import urllib.request
from pathlib import Path

from theme import (BG, BLUE, BORDER, CYAN, GRID, INDIGO, MONO, MUTED, PANEL, PANEL2, RUST, SANS, SKY, TEAL, TEXT,
                   esc, fade_in, panel, svg, tags, text)

OUT = Path(__file__).parent
USER = os.environ.get("GH_USER", "marciopaiva")

PROJECTS = [
    # file, repo, title, description, tags, accent, fallback stars
    ("runic", "runic-ssh", "Runic SSH",
     "Open-source SSH and SFTP client for people who live in a terminal. Small, auditable, cross-platform.",
     ["Rust", "Tauri", "TypeScript"], RUST, 10),
    ("hotrod", "infinispan-hotrod-rs", "infinispan-hotrod-rs",
     "Pure Rust client for the Infinispan Hot Rod binary protocol, plus a PHP extension bridge.",
     ["Rust", "Tokio", "PHP ext"], RUST, 1),
    ("inf-php", "infinispan-php", "infinispan-php",
     "PIE package for the infinispan PHP extension: a Hot Rod client for Infinispan and Red Hat Data Grid.",
     ["PHP", "PIE", "Hot Rod"], SKY, 1),
    ("inf-laravel", "infinispan-laravel", "infinispan-laravel",
     "Laravel cache store, atomic locks and session driver for Infinispan, through the infinispan PHP extension.",
     ["PHP", "Laravel", "Cache"], TEAL, 1),
    ("inf-symfony", "infinispan-symfony", "infinispan-symfony",
     "Symfony cache adapter, session handler and lock store, with a bundle, for Infinispan.",
     ["PHP", "Symfony", "Bundle"], INDIGO, 1),
    ("inf-psr", "infinispan-psr", "infinispan-psr",
     "PSR-16 and PSR-6 caches and a PHP session handler for Infinispan and Red Hat Data Grid.",
     ["PHP", "PSR-6", "PSR-16"], SKY, 1),
    ("inf-stubs", "infinispan-stubs", "infinispan-stubs",
     "Stubs of the infinispan PHP extension, for IDEs, PHPStan and Psalm.",
     ["PHP", "PHPStan", "Psalm"], BLUE, 1),
    ("inf-laravel-rust", "laravel-rust-infinispan", "laravel-rust-infinispan",
     "Infinispan cache and session drivers for Laravel, written in Rust, over the Hot Rod protocol.",
     ["Rust", "Laravel", "Hot Rod"], RUST, 0),
    ("molecule", "molecule-systemd-images", "molecule-systemd-images",
     "Base container images with systemd for testing Ansible roles with the Molecule framework.",
     ["Docker", "Ansible", "Molecule"], BLUE, 23),
    ("insights", "insights4you-jekyll-theme", "Insights4YOU",
     "Sleek Jekyll theme inspired by the Tabler admin dashboard, ready for GitHub Pages.",
     ["Jekyll", "SCSS", "Pages"], CYAN, 1),
]

SECTIONS = [("about", "01"), ("projects", "02"), ("stack", "03"), ("activity", "04"), ("contact", "05")]


def stars(repo, fallback):
    token = os.environ.get("GH_TOKEN")
    if not token:
        return fallback
    req = urllib.request.Request(f"https://api.github.com/repos/{USER}/{repo}",
                                 headers={"Authorization": f"bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["stargazers_count"]
    except Exception:
        return fallback


def wrap(s, width):
    lines, cur = [], ""
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


def dot_grid(w, h, step=22, color=GRID):
    return (f'<pattern id="dots" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.2" fill="{color}"/></pattern>'
            f'<rect width="{w}" height="{h}" fill="url(#dots)"/>')


# ------------------------------------------------------------------ header
def header():
    W, H = 880, 250
    out = [f'<defs><linearGradient id="hg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{PANEL2}"/>'
           f'<stop offset="1" stop-color="{BG}"/></linearGradient>'
           f'<radialGradient id="glow" cx=".78" cy=".5" r=".45"><stop offset="0" stop-color="{CYAN}" stop-opacity=".16"/>'
           f'<stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>'
           f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>',
           f'<g clip-path="url(#hc)"><rect width="{W}" height="{H}" fill="url(#hg)"/>{dot_grid(W, H)}'
           f'<rect width="{W}" height="{H}" fill="url(#glow)"/></g>',
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{BORDER}"/>']

    # left: identity
    left = [
        text(44, 68, "$ whoami", 14, CYAN, MONO, 600),
        text(44, 118, "Marcio Paiva Barbosa", 40, TEXT, SANS, 800, "start", 'letter-spacing="-1"'),
        text(44, 152, "Solution Architect · Cloud & DevOps", 18, SKY, SANS, 600),
        text(44, 180, "Kubernetes · OpenShift · Automation · Rust", 13.5, MUTED, MONO),
    ]
    for i, el in enumerate(left):
        out.append(fade_in(el, 0.1 + i * 0.15))
    out.append(fade_in(tags(44, 202, ["Sicoob", "Brasília, DF"], CYAN), 0.8))
    out.append(f'<rect x="113" y="56" width="8" height="15" fill="{CYAN}">'
               f'<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></rect>')

    # right: a small cluster topology with traffic moving between nodes
    cx, cy, r = 705, 125, 78
    nodes = [(cx, cy)] + [(cx + r * math.cos(a), cy + r * math.sin(a))
                          for a in [math.radians(-90 + 60 * k) for k in range(6)]]
    edges = [(0, k) for k in range(1, 7)] + [(k, k % 6 + 1) for k in range(1, 7)]
    g = []
    for i, (a, b) in enumerate(edges):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        g.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{BORDER}" stroke-width="1.5"/>')
    for i, (a, b) in enumerate(edges[:6]):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        if i % 2:
            x1, y1, x2, y2 = x2, y2, x1, y1
        g.append(f'<circle r="2.6" fill="{CYAN}"><animateMotion path="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" '
                 f'dur="{1.8 + i * 0.25:.2f}s" begin="{i * 0.3:.1f}s" repeatCount="indefinite"/></circle>')
    labels = ["api", "db", "cache", "ci", "edge", "ops"]
    for i, (x, y) in enumerate(nodes):
        core = i == 0
        rad = 20 if core else 13
        col = CYAN if core else SKY
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{PANEL}" stroke="{col}" stroke-width="1.6"/>')
        if core:
            g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="none" stroke="{CYAN}" stroke-width="1.2">'
                     f'<animate attributeName="r" values="{rad};{rad + 16}" dur="2.4s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values=".8;0" dur="2.4s" repeatCount="indefinite"/></circle>')
            g.append(text(round(x, 1), round(y + 4, 1), "k8s", 11, CYAN, MONO, 700, "middle"))
        else:
            g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{col}"/>')
            lx = x + (24 if x > cx + 1 else -24 if x < cx - 1 else 0)
            ly = y + (-20 if y < cy - r + 1 else 26 if y > cy + r - 1 else 4)
            anchor = "start" if x > cx + 1 else "end" if x < cx - 1 else "middle"
            g.append(text(round(lx, 1), round(ly, 1), labels[i - 1], 10.5, MUTED, MONO, 400, anchor))
    out.append(fade_in("".join(g), 0.4, 0, 0.9))
    return svg(W, H, "\n".join(out), "Marcio Paiva Barbosa, Solution Architect, Cloud and DevOps")


# ------------------------------------------------------------------ about
def about():
    W, H = 880, 232
    rows = [
        ("role", '"Solution Architect @ Sicoob"', TEXT),
        ("based_in", '"Brasília, DF, Brazil"', TEXT),
        ("focus", "[cloud, kubernetes, openshift, automation, rust]", SKY),
        ("building", "[runic-ssh, infinispan-hotrod-rs, infinispan for php]", RUST),
        ("motto", '"Turning complex challenges into scalable solutions"', MUTED),
    ]
    out = [panel(W, H),
           f'<path d="M1 44 H{W-1}" stroke="{BORDER}"/>',
           *[f'<circle cx="{26 + i * 18}" cy="22" r="5.5" fill="{c}" fill-opacity=".85"/>'
             for i, c in enumerate(["#f87171", "#fbbf24", "#4ade80"])],
           text(W / 2, 27, "marcio@cloud: ~/about.yaml", 12, MUTED, MONO, 400, "middle")]
    y = 82
    for i, (k, v, col) in enumerate(rows):
        line = (text(28, y, f"{i + 1:>2}", 13, BORDER, MONO, 400)
                + f'<text x="64" y="{y}" font-family="{MONO}" font-size="14.5">'
                  f'<tspan fill="{CYAN}">{esc(k)}</tspan><tspan fill="{MUTED}">:</tspan>'
                  f'<tspan x="190" fill="{col}">{esc(v)}</tspan></text>')
        out.append(fade_in(line, 0.15 + i * 0.18, 0, 0.35))
        y += 30
    return svg(W, H, "\n".join(out),
               "Solution Architect at Sicoob in Brasília. Focus on cloud, Kubernetes, OpenShift, automation and Rust.")


# ------------------------------------------------------------------ section titles
def section_title(name, idx):
    W, H = 880, 46
    label = f"~/{name}"
    lw = len(label) * 22 * 0.6 + 36
    body = (text(0, 32, "❯", 20, CYAN, MONO, 700)
            + text(28, 32, label, 22, TEXT, MONO, 700)
            + f'<line x1="{lw + 14:.0f}" y1="25" x2="{W - 46}" y2="25" stroke="{BORDER}" stroke-width="1.5" '
              f'stroke-dasharray="{W}" stroke-dashoffset="{W}"><animate attributeName="stroke-dashoffset" '
              f'from="{W}" to="0" dur="1s" begin=".2s" fill="freeze"/></line>'
            + text(W, 31, idx, 13, MUTED, MONO, 600, "end"))
    return svg(W, H, body, f"{idx} {name}")


# ------------------------------------------------------------------ projects
def project_card(repo, title, desc, labels, accent, star_count):
    W, H = 430, 190
    out = [panel(W, H),
           f'<rect x="1" y="18" width="3" height="{H - 36}" rx="1.5" fill="{accent}"/>',
           f'<rect x="22" y="22" width="30" height="30" rx="8" fill="{accent}" fill-opacity=".12" stroke="{accent}" stroke-opacity=".5"/>',
           # repo glyph
           f'<path d="M30 30 h10 a2 2 0 0 1 2 2 v12 h-10 a2 2 0 0 0 -2 2 z M30 46 v-14" fill="none" stroke="{accent}" stroke-width="1.6" stroke-linejoin="round"/>',
           text(64, 43, title, 18, TEXT, SANS, 700),
           f'<g transform="translate({W - 22},0)">'
           f'<path d="M-46 30 l2.2 4.6 5 .7 -3.6 3.5 .9 5 -4.5 -2.4 -4.5 2.4 .9 -5 -3.6 -3.5 5 -.7z" fill="none" stroke="{MUTED}" stroke-width="1.3" stroke-linejoin="round" transform="translate(4,0)"/>'
           f'{text(0, 43, str(star_count), 13, MUTED, MONO, 600, "end")}</g>']
    out.append(text(64, 62, f"{USER}/{repo}", 11, "#4a5b7c", MONO))
    for i, line in enumerate(wrap(desc, 52)[:3]):
        out.append(text(22, 94 + i * 20, line, 13.5, MUTED, SANS))
    out.append(tags(22, H - 38, labels, accent))
    return svg(W, H, "\n".join(out), f"{title}: {desc}")


# ------------------------------------------------------------------ footer
def footer():
    W, H = 880, 70
    body = (f'<line x1="0" y1="10" x2="{W}" y2="10" stroke="{BORDER}"/>'
            + text(W / 2 - 6, 48, "$ exit  # thanks for stopping by", 14, MUTED, MONO, 400, "middle")
            + f'<rect x="{W / 2 + 128}" y="36" width="8" height="15" fill="{CYAN}">'
              f'<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></rect>')
    return svg(W, H, body, "Thanks for stopping by")


def main():
    (OUT / "header.svg").write_text(header(), encoding="utf-8")
    (OUT / "about.svg").write_text(about(), encoding="utf-8")
    (OUT / "footer.svg").write_text(footer(), encoding="utf-8")
    for name, idx in SECTIONS:
        (OUT / f"title-{name}.svg").write_text(section_title(name, idx), encoding="utf-8")
    for file, repo, title, desc, labels, accent, fallback in PROJECTS:
        (OUT / f"project-{file}.svg").write_text(
            project_card(repo, title, desc, labels, accent, stars(repo, fallback)), encoding="utf-8")


if __name__ == "__main__":
    main()
