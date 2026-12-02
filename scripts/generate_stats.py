#!/usr/bin/env python3
"""Generate an animated live Terminal TUI / ASCII GitHub Stats SVG (btop-style CSS motion)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from themes import THEMES

REPO_ROOT = Path(__file__).resolve().parent.parent
STATS_JSON = REPO_ROOT / "scripts" / "github_stats.json"
OUT_SVG = REPO_ROOT / "assets" / "stats-ascii.svg"

SPARK_CHARS = "▁▂▃▄▅▆▇█"
SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


def load_stats(stats_path: Path = STATS_JSON) -> dict:
    raw = json.loads(stats_path.read_text(encoding="utf-8"))["data"]["user"]
    repos = raw["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)

    lang_bytes: dict[str, int] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:6]
    langs_pct = [(name, sz / total_bytes * 100.0) for name, sz in top_langs]

    cc = raw["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"][-48:]

    all_days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best_streak = cur_streak = 0
    for d in all_days:
        if d["contributionCount"] > 0:
            cur_streak += 1
            best_streak = max(best_streak, cur_streak)
        else:
            cur_streak = 0

    return {
        "login": raw["login"],
        "repos": raw["repositories"]["totalCount"],
        "stars": stars,
        "followers": raw["followers"]["totalCount"],
        "total_contribs": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "best_streak": best_streak,
        "langs": langs_pct,
        "weeks": weeks,
    }


def compute_rank(total_contribs: int, stars: int, repos: int) -> str:
    score = total_contribs + stars * 15 + repos * 5
    if score >= 2500:
        return "S+"
    if score >= 1600:
        return "A+"
    if score >= 900:
        return "A "
    return "B+"


def render_svg(theme_name: str = "mocha", stats_path: Path = STATS_JSON) -> str:
    C = THEMES[theme_name]
    st = load_stats(stats_path)
    rank = compute_rank(st["total_contribs"], st["stars"], st["repos"])

    width = 860
    height = 406
    pad_x = 24
    box_y = 70
    box_h = 148
    left_w = 398
    right_x = pad_x + left_w + 16
    right_w = width - pad_x - right_x

    overview_rows = [
        ("*", "Stars Earned",    f"{st['stars']:,}",           C["yellow"]),
        ("+", "Yearly Contribs", f"{st['total_contribs']:,}",  C["green"]),
        ("~", "Public Commits",  f"{st['commits']:,}",         C["sapphire"]),
        (">", "Pull Requests",   f"{st['prs']:,}",             C["mauve"]),
        ("#", "Repositories",    f"{st['repos']:,}",           C["blue"]),
        ("^", "Best Streak",     f"{st['best_streak']}d",      C["peach"]),
    ]

    left_parts = []
    for i, (sym, label, val, col) in enumerate(overview_rows):
        ry = box_y + 29 + i * 20.0
        left_parts.append(
            f'    <text x="{pad_x + 16}" y="{ry:.1f}" class="tui" xml:space="preserve">'
            f'<tspan fill="{col}" font-weight="700">[{sym}] </tspan>'
            f'<tspan fill="{C["subtext1"]}">{escape(f"{label:<15s}")}</tspan>'
            f'<tspan fill="{C["white"]}" font-weight="700">{escape(f"{val:>7s}")}</tspan>'
            f"</text>"
        )

    # Animated ASCII Rank Shield + breathing `● active` indicator
    rx_box = pad_x + 310
    rank_lines = [
        (box_y + 29,  "╔═══════╗", C["mauve"]),
        (box_y + 49,  "║ RANK  ║", C["lavender"]),
        (box_y + 69,  f"║  {rank}   ║", C["yellow"]),
        (box_y + 109, "╚═══════╝", C["mauve"]),
    ]
    for ry, txt, col in rank_lines:
        left_parts.append(
            f'    <text x="{rx_box}" y="{ry:.1f}" class="tui" fill="{col}" font-weight="700" xml:space="preserve">{escape(txt)}</text>'
        )
    # Row 3 inside RANK shield: animated pulsing ▓▓▓▓▓ bar
    ry_bar = box_y + 89
    left_parts.append(
        f'    <text x="{rx_box}" y="{ry_bar:.1f}" class="tui" xml:space="preserve">'
        f'<tspan fill="{C["lavender"]}" font-weight="700">║ </tspan>'
        f'<tspan class="rp rp0" fill="{C["mauve"]}">▓</tspan>'
        f'<tspan class="rp rp1" fill="{C["lavender"]}">▓</tspan>'
        f'<tspan class="rp rp2" fill="{C["blue"]}">▓</tspan>'
        f'<tspan class="rp rp3" fill="{C["sapphire"]}">▓</tspan>'
        f'<tspan class="rp rp4" fill="{C["teal"]}">▓</tspan>'
        f'<tspan fill="{C["lavender"]}" font-weight="700"> ║</tspan></text>'
    )
    # Row 5 below RANK shield: breathing ● active dot
    left_parts.append(
        f'    <text x="{rx_box + 4}" y="{box_y + 129:.1f}" class="tui" xml:space="preserve">'
        f'<tspan class="pulse-dot" fill="{C["green"]}">● </tspan>'
        f'<tspan fill="{C["green"]}" font-weight="700">active</tspan></text>'
    )

    # Right box: Top Languages with staggered boot-fill bars + periodic shimmer sweep!
    lang_colors = {
        "JavaScript": C["yellow"],
        "Python": C["blue"],
        "TypeScript": C["sapphire"],
        "Rust": C["peach"],
        "HTML": C["red"],
        "Java": C["mauve"],
        "C++": C["lavender"],
        "Shell": C["green"],
        "CSS": C["pink"],
    }
    fallback_cols = [C["yellow"], C["blue"], C["sapphire"], C["peach"], C["red"], C["mauve"]]

    bar_x = right_x + 95
    bar_len = 20
    right_parts = []
    for i, (lname, pct) in enumerate(st["langs"]):
        ry = box_y + 29 + i * 20.0
        col = lang_colors.get(lname, fallback_cols[i % len(fallback_cols)])
        filled = max(1, min(bar_len, round(pct / 100.0 * bar_len * 2.2)))
        # Label + background empty track + percentage
        right_parts.append(
            f'    <text x="{right_x + 16}" y="{ry:.1f}" class="tui" xml:space="preserve">'
            f'<tspan fill="{C["text"]}" font-weight="600">{escape(f"{lname[:10]:<10s}")}</tspan></text>'
        )
        right_parts.append(
            f'    <text x="{bar_x}" y="{ry:.1f}" class="tui" fill="{C["surface1"]}" xml:space="preserve">{"░" * bar_len}</text>'
        )
        # Animated filled bar growing smoothly from left on load!
        right_parts.append(
            f'    <g class="lbar lb{i}" style="transform-origin:{bar_x}px {ry - 4:.1f}px">'
            f'<text x="{bar_x}" y="{ry:.1f}" class="tui" fill="{col}" xml:space="preserve">{"█" * filled}</text></g>'
        )
        right_parts.append(
            f'    <text x="{bar_x + 154}" y="{ry:.1f}" class="tui" fill="{C["subtext1"]}" xml:space="preserve">{pct:5.1f}%</text>'
        )

    # Bottom full-width box: Living ASCII Contribution Heatmap (48w) + Telemetry Scanner + Sparkline
    hm_y = box_y + box_h + 16
    hm_h = 152
    hm_w = width - 2 * pad_x
    weeks = st["weeks"]

    hm_parts = []
    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    for dow in range(7):
        ry = hm_y + 27 + dow * 15.0
        lbl = day_labels[dow] if dow in (1, 3, 5) else "   "
        cells = []
        for wi, w in enumerate(weeks):
            days = w["contributionDays"]
            cnt = days[dow]["contributionCount"] if dow < len(days) else 0
            band = (wi // 8) % 6
            if cnt == 0:
                cells.append(f'<tspan fill="{C["surface1"]}">· </tspan>')
            elif cnt <= 2:
                cells.append(f'<tspan fill="{C["teal"]}">░ </tspan>')
            elif cnt <= 6:
                cells.append(f'<tspan class="hw hw{band}" fill="{C["green"]}">▒ </tspan>')
            elif cnt <= 12:
                cells.append(f'<tspan class="hw hw{band}" fill="{C["sapphire"]}">▓ </tspan>')
            else:
                cells.append(f'<tspan class="hw hw{band}" fill="{C["mauve"]}">█ </tspan>')
        hm_parts.append(
            f'    <text x="{pad_x + 16}" y="{ry:.1f}" class="hm" xml:space="preserve">'
            f'<tspan fill="{C["overlay1"]}">{lbl}  </tspan>{"".join(cells)}</text>'
        )

    week_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    max_wt = max(week_totals) or 1
    spark = "".join(
        SPARK_CHARS[min(len(SPARK_CHARS) - 1, int(math.sqrt(wt / max_wt) * (len(SPARK_CHARS) - 1)))]
        for wt in week_totals
    )
    leg_y = hm_y + hm_h - 14
    hm_parts.append(
        f'    <text x="{pad_x + 16}" y="{leg_y:.1f}" class="hm" xml:space="preserve">'
        f'<tspan fill="{C["overlay1"]}">vel  </tspan>'
        f'<tspan fill="{C["lavender"]}">{spark}</tspan>'
        f"</text>"
    )
    hm_parts.append(
        f'    <text x="{pad_x + hm_w - 16}" y="{leg_y:.1f}" text-anchor="end" class="hm" xml:space="preserve">'
        f'<tspan fill="{C["overlay1"]}">Less </tspan>'
        f'<tspan fill="{C["surface1"]}">· </tspan>'
        f'<tspan fill="{C["teal"]}">░ </tspan>'
        f'<tspan fill="{C["green"]}">▒ </tspan>'
        f'<tspan fill="{C["sapphire"]}">▓ </tspan>'
        f'<tspan fill="{C["mauve"]}">█ </tspan>'
        f'<tspan fill="{C["overlay1"]}">More</tspan>'
        f"</text>"
    )

    # CLI 10-frame Braille live spinner in top-right of prompt line
    spinner_svg = "\n".join(
        f'    <text x="774" y="53" class="pr sp sp{i}" fill="{C["teal"]}">{ch}</text>'
        for i, ch in enumerate(SPINNER_FRAMES)
    )
    spinner_delay_css = " ".join(
        f".sp{i}{{animation-delay:{-((len(SPINNER_FRAMES) - i) * 0.11):.2f}s}}"
        for i in range(len(SPINNER_FRAMES))
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="cecon123 live animated GitHub stats in ASCII terminal UI">
  <defs>
    <linearGradient id="stbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{C["base"]}"/>
      <stop offset="100%" stop-color="{C["base_mid"]}"/>
    </linearGradient>
    <linearGradient id="scan-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{C["mauve"]}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{C["sky"]}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{C["mauve"]}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="bar-shine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{C["white"]}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{C["white"]}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{C["white"]}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="stwc"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/></clipPath>
    <clipPath id="hm-clip"><rect x="{pad_x + 52}" y="{hm_y + 10}" width="{hm_w - 68}" height="{hm_h - 18}" rx="4"/></clipPath>
    <clipPath id="bar-clip"><rect x="{bar_x}" y="{box_y + 14}" width="148" height="124"/></clipPath>
  </defs>
  <style>
    .wt{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12px;font-weight:600;fill:{C["subtext1"]}}}
    .pr{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12px;font-weight:500}}
    .bt{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:11.5px;font-weight:700}}
    .tui{{font-family:'JetBrains Mono','Fira Code','Cascadia Code','SFMono-Regular',Consolas,'Liberation Mono',monospace;font-size:12px;font-weight:500}}
    .hm{{font-family:'JetBrains Mono','Fira Code','Cascadia Code','SFMono-Regular',Consolas,'Liberation Mono',monospace;font-size:12px;font-weight:500}}
    .cur{{animation:blink 1.1s steps(1,end) infinite}}
    @keyframes blink{{0%,50%{{opacity:1}}50.01%,100%{{opacity:0}}}}

    /* 1. CLI Braille live spinner */
    .sp{{opacity:0;animation:spin 1.10s step-end infinite}}
    {spinner_delay_css}
    @keyframes spin{{0%{{opacity:1}}10%{{opacity:0}}100%{{opacity:0}}}}

    /* 2. Staggered boot fill + gentle periodic shimmer on Top Languages bars */
    .lbar{{transform:scaleX(0);animation:bar-in .95s cubic-bezier(.22,1,.36,1) forwards}}
    .lb0{{animation-delay:.08s}}.lb1{{animation-delay:.18s}}.lb2{{animation-delay:.28s}}
    .lb3{{animation-delay:.38s}}.lb4{{animation-delay:.48s}}.lb5{{animation-delay:.58s}}
    @keyframes bar-in{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
    .shine-rect{{animation:shine 4.8s ease-in-out infinite}}
    @keyframes shine{{0%,62%{{transform:translateX(-48px)}}100%{{transform:translateX(196px)}}}}

    /* 3. Living contribution heatmap wave */
    .hw{{animation:hwave 4.6s ease-in-out infinite}}
    .hw0{{animation-delay:0s}}.hw1{{animation-delay:.55s}}.hw2{{animation-delay:1.10s}}
    .hw3{{animation-delay:1.65s}}.hw4{{animation-delay:2.20s}}.hw5{{animation-delay:2.75s}}
    @keyframes hwave{{0%,100%{{opacity:1}}50%{{opacity:.62}}}}

    /* 4. RANK shield wave + active heartbeat dot */
    .rp{{animation:rpulse 2.2s ease-in-out infinite}}
    .rp0{{animation-delay:0s}}.rp1{{animation-delay:.18s}}.rp2{{animation-delay:.36s}}.rp3{{animation-delay:.54s}}.rp4{{animation-delay:.72s}}
    @keyframes rpulse{{0%,100%{{opacity:1}}50%{{opacity:.45}}}}
    .pulse-dot{{animation:pdot 2.2s ease-in-out infinite}}
    @keyframes pdot{{0%,100%{{opacity:1}}50%{{opacity:.32}}}}

    /* 5. Real-time telemetry scan beam across heatmap and sparkline */
    .scanner{{animation:scan 5.8s linear infinite}}
    @keyframes scan{{0%{{transform:translateX(-40px)}}100%{{transform:translateX(760px)}}}}

    @media (prefers-reduced-motion:reduce){{
      .cur,.sp,.lbar,.shine-rect,.hw,.rp,.pulse-dot,.scanner{{animation:none}}
      .lbar{{transform:scaleX(1)}}.sp0{{opacity:1}}.scanner,.shine-rect{{opacity:0}}
    }}
  </style>
  <g clip-path="url(#stwc)">
    <rect width="{width}" height="{height}" fill="url(#stbg)"/>
    <rect width="{width}" height="34" fill="{C["mantle"]}"/>
    <line x1="0" y1="34" x2="{width}" y2="34" stroke="{C["surface0"]}" stroke-width="1"/>
    <g stroke="{C["subtext0"]}" stroke-width="1.35" stroke-linecap="round">
      <line x1="19" y1="17" x2="27" y2="17"/><line x1="23" y1="13" x2="23" y2="21"/>
      <line x1="35" y1="11" x2="35" y2="23" stroke="{C["surface1"]}" stroke-width="1"/>
      <path d="M42 15.5l3 3 3-3" fill="none"/>
    </g>
    <text x="{width / 2:.1f}" y="21" text-anchor="middle" class="wt">~/stats — gh stats --tui</text>
    <g>
      <circle cx="{width - 74}" cy="17" r="8.5" fill="{C["surface0"]}" opacity="0.65"/>
      <line x1="{width - 78}" y1="17" x2="{width - 70}" y2="17" stroke="{C["subtext1"]}" stroke-width="1.2" stroke-linecap="round"/>
      <circle cx="{width - 48}" cy="17" r="8.5" fill="{C["surface0"]}" opacity="0.65"/>
      <rect x="{width - 51.2}" y="13.8" width="6.4" height="6.4" rx="1.1" fill="none" stroke="{C["subtext1"]}" stroke-width="1.15"/>
      <circle cx="{width - 22}" cy="17" r="8.5" fill="{C["surface0"]}" opacity="0.65"/>
      <path d="M{width - 25} 14l6 6M{width - 19} 14l-6 6" stroke="{C["subtext1"]}" stroke-width="1.2" stroke-linecap="round"/>
    </g>

    <text x="{pad_x}" y="53" class="pr">
      <tspan fill="{C["blue"]}" font-weight="600">cecon123@fedora</tspan>
      <tspan fill="{C["pink"]}"> ~/stats</tspan>
      <tspan fill="{C["mauve"]}" font-weight="700"> &gt; </tspan>
      <tspan fill="{C["green"]}" font-weight="600">gh stats --user cecon123 --ascii-tui</tspan>
    </text>
    <rect class="cur" x="486" y="42" width="7.5" height="13" rx="1.2" fill="{C["mauve"]}"/>

    <!-- Live CLI Braille Spinner -->
{spinner_svg}
    <text x="789" y="53" class="pr" fill="{C["overlay1"]}">live</text>

    <!-- Overview Panel -->
    <rect x="{pad_x}" y="{box_y}" width="{left_w}" height="{box_h}" rx="8" fill="{C["mantle"]}" stroke="{C["surface1"]}" stroke-width="1"/>
    <rect x="{pad_x + 12}" y="{box_y - 7}" width="72" height="14" fill="{C["base"]}"/>
    <text x="{pad_x + 18}" y="{box_y + 4}" class="bt" fill="{C["mauve"]}">overview</text>
    <line x1="{pad_x + 294}" y1="{box_y + 18}" x2="{pad_x + 294}" y2="{box_y + box_h - 14}" stroke="{C["surface0"]}" stroke-width="1" stroke-dasharray="2 3"/>
{chr(10).join(left_parts)}

    <!-- Top Languages Panel -->
    <rect x="{right_x}" y="{box_y}" width="{right_w}" height="{box_h}" rx="8" fill="{C["mantle"]}" stroke="{C["surface1"]}" stroke-width="1"/>
    <rect x="{right_x + 12}" y="{box_y - 7}" width="108" height="14" fill="{C["base"]}"/>
    <text x="{right_x + 18}" y="{box_y + 4}" class="bt" fill="{C["teal"]}">top-languages</text>
{chr(10).join(right_parts)}
    <g clip-path="url(#bar-clip)">
      <rect class="shine-rect" x="{bar_x}" y="{box_y + 14}" width="36" height="124" fill="url(#bar-shine)"/>
    </g>

    <!-- Contribution Heatmap Panel -->
    <rect x="{pad_x}" y="{hm_y}" width="{hm_w}" height="{hm_h}" rx="8" fill="{C["mantle"]}" stroke="{C["surface1"]}" stroke-width="1"/>
    <rect x="{pad_x + 12}" y="{hm_y - 7}" width="318" height="14" fill="{C["base"]}"/>
    <text x="{pad_x + 18}" y="{hm_y + 4}" class="bt">
      <tspan fill="{C["green"]}">contribution-heatmap</tspan>
      <tspan fill="{C["overlay1"]}" font-weight="400"> ({st["total_contribs"]:,} contribs · 48w)</tspan>
    </text>
{chr(10).join(hm_parts)}
    <g clip-path="url(#hm-clip)">
      <rect class="scanner" x="{pad_x + 52}" y="{hm_y + 10}" width="34" height="{hm_h - 18}" fill="url(#scan-grad)"/>
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{C["surface0"]}" stroke-width="1.5"/>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", default="tokyonight", choices=list(THEMES.keys()))
    parser.add_argument("--input", type=Path, default=STATS_JSON, help="Path to GraphQL stats JSON")
    args = parser.parse_args()
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(render_svg(args.theme, args.input), encoding="utf-8")
    print(f"Generated {OUT_SVG.name} ({OUT_SVG.stat().st_size / 1024:.1f} KB, theme={args.theme})")


if __name__ == "__main__":
    main()
