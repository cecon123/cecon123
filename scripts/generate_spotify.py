#!/usr/bin/env python3
"""Generate an animated Tokyo Night Terminal Spotify Now Playing SVG (ncspot + spinning vinyl + live clock)."""

from __future__ import annotations

import argparse
import base64
import io
import re
import sys
import urllib.request
from html import escape
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from themes import THEMES

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_SVG = REPO_ROOT / "assets" / "spotify-now-playing.svg"
COVER_CACHE = REPO_ROOT / "scripts" / "spotify_cover.jpg"

TRACK_TITLE = "Em Trang Trí"
TRACK_ARTIST = "Ngọt"
TRACK_ALBUM = "Gieo · 2022"
TRACK_DURATION = "02:46"
COVER_URL = "https://image-cdn-fa.spotifycdn.com/image/ab67616d00001e020771b564830e3dedb2d31358"
SPOTIFY_SVG_URL = "https://raw.githubusercontent.com/simple-icons/simple-icons/develop/icons/spotify.svg"


def get_cover_data_uri() -> str:
    if not COVER_CACHE.exists():
        req = urllib.request.Request(COVER_URL, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=10).read()
        im = Image.open(io.BytesIO(raw)).convert("RGB").resize((180, 180), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=86, optimize=True)
        COVER_CACHE.write_bytes(buf.getvalue())
    b64 = base64.b64encode(COVER_CACHE.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def get_spotify_path() -> str:
    try:
        req = urllib.request.Request(SPOTIFY_SVG_URL, headers={"User-Agent": "Mozilla/5.0"})
        svg = urllib.request.urlopen(req, timeout=8).read().decode()
        m = re.search(r'<path[^>]*d="([^"]+)"', svg)
        if m:
            return m.group(1)
    except Exception:
        pass
    return "M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"


def render_svg(theme_name: str = "tokyonight") -> str:
    C = THEMES[theme_name]
    cover_uri = get_cover_data_uri()
    sp_path = get_spotify_path()

    width = 860
    height = 192
    pad_x = 24

    # Spinning vinyl disc geometry (peeking out from right edge of 92x92 album cover!)
    art_x, art_y, art_sz = 36, 74, 92
    v_cx, v_cy = 128, 120  # Right edge of cover is 128 -> half the vinyl disc peeks out!

    # Progress bar geometry (synced 1:1 with real ticking clock 01:00 -> 02:00 out of 02:46 = 166s)
    bar_x, bar_y, bar_w = 232, 150, 314
    start_frac = 60.0 / 166.0   # 0.3614 (01:00)
    end_frac = 120.0 / 166.0    # 0.7229 (02:00)
    knob_x0 = bar_x + bar_w * start_frac
    knob_dx = bar_w * (end_frac - start_frac)

    # 1-second real-time ticking clock (01:00 -> 01:59 over 60s)
    tens_svg = "\n".join(
        f'    <text x="208.5" y="157" class="meta dt dt{i}">{i}</text>' for i in range(6)
    )
    ones_svg = "\n".join(
        f'    <text x="215.2" y="157" class="meta do do{i}">{i}</text>' for i in range(10)
    )
    tens_css = " ".join(f".dt{i}{{animation-delay:{-((6 - i) * 10):.1f}s}}" for i in range(6))
    ones_css = " ".join(f".do{i}{{animation-delay:{-((10 - i) * 1):.1f}s}}" for i in range(10))

    # 16 animated musical equalizer bars in the right TUI visualizer pane
    eq_x0 = 640
    eq_base_y = 152
    if theme_name == "tokyominimal":
        eq_colors = [
            "#3b5994", "#4668a8", "#5378bf", "#6189d6",
            "#7098ea", "#7aa2f7", "#89c4f4", "#89c4f4",
            "#7aa2f7", "#7098ea", "#6189d6", "#5378bf",
            "#4668a8", "#3b5994", "#4668a8", "#5378bf",
        ]
    else:
        eq_colors = [
            C["blue"], C["blue"], C["sapphire"], C["sapphire"],
            C["teal"], C["teal"], C["green"], C["mauve"],
            C["mauve"], C["pink"], C["pink"], C["red"],
            C["peach"], C["yellow"], C["sapphire"], C["blue"],
        ]
    eq_durs = [1.15, 0.92, 1.38, 0.86, 1.24, 1.05, 1.44, 0.96, 1.18, 0.88, 1.32, 1.02, 1.26, 0.94, 1.40, 1.08]
    eq_delays = [0.0, 0.18, 0.42, 0.10, 0.55, 0.25, 0.08, 0.48, 0.22, 0.62, 0.14, 0.36, 0.52, 0.28, 0.05, 0.40]
    eq_heights = [38, 52, 64, 46, 68, 58, 72, 62, 70, 56, 66, 48, 60, 44, 54, 36]

    eq_bars = []
    eq_css = []
    for i in range(16):
        bx = eq_x0 + i * 11.2
        bh = eq_heights[i]
        by = eq_base_y - bh
        eq_bars.append(
            f'    <rect class="eq e{i}" x="{bx:.1f}" y="{by}" width="7" height="{bh}" rx="2" fill="{eq_colors[i]}" '
            f'style="transform-origin:{bx + 3.5:.1f}px {eq_base_y}px"/>'
        )
        eq_css.append(f".e{i}{{animation:eqb {eq_durs[i]:.2f}s ease-in-out -{eq_delays[i]:.2f}s infinite alternate}}")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Now playing Em Trang Trí by Ngọt on Spotify">
  <defs>
    <linearGradient id="spbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{C["base"]}"/>
      <stop offset="100%" stop-color="{C["base_mid"]}"/>
    </linearGradient>
    <linearGradient id="prog-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{C["blue"]}"/>
      <stop offset="55%" stop-color="{C["mauve"]}"/>
      <stop offset="100%" stop-color="{C["pink"]}"/>
    </linearGradient>
    <radialGradient id="vinyl-grad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#222436"/>
      <stop offset="55%" stop-color="#13141c"/>
      <stop offset="100%" stop-color="#0d0e15"/>
    </radialGradient>
    <clipPath id="spwc"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/></clipPath>
    <clipPath id="art-clip"><rect x="{art_x}" y="{art_y}" width="{art_sz}" height="{art_sz}" rx="10"/></clipPath>
  </defs>
  <style>
    .wt{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12px;font-weight:600;fill:{C["subtext1"]}}}
    .pr{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12px;font-weight:500}}
    .title{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:17px;font-weight:700;fill:{C["white"]}}}
    .artist{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:13px;font-weight:600}}
    .meta{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:11px;font-weight:500;fill:{C["overlay1"]}}}
    .bt{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:11px;font-weight:700}}
    .pulse{{animation:pdot 1.8s ease-in-out infinite}}
    @keyframes pdot{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}

    /* Smoothly spinning vinyl record behind the album sleeve */
    .vinyl{{transform-origin:{v_cx}px {v_cy}px;animation:vspin 5.5s linear infinite}}
    @keyframes vspin{{from{{transform:rotate(0deg)}}to{{transform:rotate(360deg)}}}}

    /* 16-band audio equalizer visualizer */
    .eq{{transform-box:view-box}}
    {" ".join(eq_css)}
    @keyframes eqb{{0%{{transform:scaleY(.18);opacity:.65}}50%{{transform:scaleY(.62);opacity:.88}}100%{{transform:scaleY(1);opacity:1}}}}

    /* Progress bar + scrubber synced 1:1 with real 1-second clock (01:00 -> 02:00 / 02:46) */
    .prog-fill{{transform-origin:{bar_x}px {bar_y + 3}px;animation:pfill 60s linear infinite}}
    @keyframes pfill{{0%{{transform:scaleX({start_frac:.4f})}}100%{{transform:scaleX({end_frac:.4f})}}}}
    .prog-knob{{animation:pknob 60s linear infinite}}
    @keyframes pknob{{0%{{transform:translateX(0px)}}100%{{transform:translateX({knob_dx:.1f}px)}}}}

    /* Live ticking seconds clock */
    .dt{{opacity:0;animation:t10 60s step-end infinite}}
    {tens_css}
    @keyframes t10{{0%{{opacity:1}}16.6667%{{opacity:0}}100%{{opacity:0}}}}
    .do{{opacity:0;animation:o10 10s step-end infinite}}
    {ones_css}
    @keyframes o10{{0%{{opacity:1}}10%{{opacity:0}}100%{{opacity:0}}}}

    @media (prefers-reduced-motion:reduce){{
      .pulse,.vinyl,.eq,.prog-fill,.prog-knob,.dt,.do{{animation:none}}
      .eq{{transform:scaleY(.55)}}.prog-fill{{transform:scaleX(.50)}}.prog-knob{{transform:translateX(44px)}}
      .dt0,.do0{{opacity:1}}
    }}
  </style>
  <g clip-path="url(#spwc)">
    <rect width="{width}" height="{height}" fill="url(#spbg)"/>
    <!-- Fedora GNOME Header -->
    <rect width="{width}" height="34" fill="{C["mantle"]}"/>
    <line x1="0" y1="34" x2="{width}" y2="34" stroke="{C["surface0"]}" stroke-width="1"/>
    <g stroke="{C["subtext0"]}" stroke-width="1.35" stroke-linecap="round">
      <line x1="19" y1="17" x2="27" y2="17"/><line x1="23" y1="13" x2="23" y2="21"/>
      <line x1="35" y1="11" x2="35" y2="23" stroke="{C["surface1"]}" stroke-width="1"/>
      <path d="M42 15.5l3 3 3-3" fill="none"/>
    </g>
    <text x="{width / 2:.1f}" y="21" text-anchor="middle" class="wt">~/music — ncspot · spotify</text>
    <g>
      <circle cx="{width - 74}" cy="17" r="8.5" fill="{C["surface0"]}" opacity="0.65"/>
      <line x1="{width - 78}" y1="17" x2="{width - 70}" y2="17" stroke="{C["subtext1"]}" stroke-width="1.2" stroke-linecap="round"/>
      <circle cx="{width - 48}" cy="17" r="8.5" fill="{C["surface0"]}" opacity="0.65"/>
      <rect x="{width - 51.2}" y="13.8" width="6.4" height="6.4" rx="1.1" fill="none" stroke="{C["subtext1"]}" stroke-width="1.15"/>
      <circle cx="{width - 22}" cy="17" r="8.5" fill="{C["surface0"]}" opacity="0.65"/>
      <path d="M{width - 25} 14l6 6M{width - 19} 14l-6 6" stroke="{C["subtext1"]}" stroke-width="1.2" stroke-linecap="round"/>
    </g>

    <!-- Command Prompt + Spotify Playing Badge -->
    <text x="{pad_x}" y="53" class="pr">
      <tspan fill="{C["blue"]}" font-weight="600">cecon123@fedora</tspan>
      <tspan fill="{C["pink"]}"> ~/music</tspan>
      <tspan fill="{C["mauve"]}" font-weight="700"> &gt; </tspan>
      <tspan fill="{C["green"]}" font-weight="600">ncspot --now-playing</tspan>
    </text>

    <svg x="706" y="41" width="15" height="15" viewBox="0 0 24 24"><path d="{sp_path}" fill="{C["green"]}"/></svg>
    <circle class="pulse" cx="732" cy="48.5" r="3.2" fill="{C["green"]}"/>
    <text x="741" y="52.5" class="bt" fill="{C["green"]}">NOW PLAYING</text>

    <!-- Main Player Container -->
    <rect x="{pad_x}" y="62" width="586" height="116" rx="9" fill="{C["mantle"]}" stroke="{C["surface1"]}" stroke-width="1"/>

    <!-- Spinning Vinyl Record peeking behind the album cover -->
    <g class="vinyl">
      <circle cx="{v_cx}" cy="{v_cy}" r="42" fill="url(#vinyl-grad)" stroke="{C["surface1"]}" stroke-width="1.2"/>
      <circle cx="{v_cx}" cy="{v_cy}" r="35" fill="none" stroke="{C["surface0"]}" stroke-width="0.9"/>
      <circle cx="{v_cx}" cy="{v_cy}" r="28" fill="none" stroke="{C["surface0"]}" stroke-width="0.8"/>
      <circle cx="{v_cx}" cy="{v_cy}" r="21" fill="none" stroke="{C["surface0"]}" stroke-width="0.8"/>
      <!-- Rotating glossy specular reflections so spin is unmistakably visible -->
      <path d="M{v_cx},{v_cy} L{v_cx + 38},{v_cy - 14} A40,40 0 0,1 {v_cx + 38},{v_cy + 14} Z" fill="{C["white"]}" opacity="0.09"/>
      <path d="M{v_cx},{v_cy} L{v_cx - 38},{v_cy + 14} A40,40 0 0,1 {v_cx - 38},{v_cy - 14} Z" fill="{C["white"]}" opacity="0.09"/>
      <!-- Center vinyl label + notch dot -->
      <circle cx="{v_cx}" cy="{v_cy}" r="14" fill="{C["mauve"]}"/>
      <circle cx="{v_cx}" cy="{v_cy}" r="10.5" fill="{C["pink"]}" opacity="0.45"/>
      <circle cx="{v_cx + 7}" cy="{v_cy}" r="1.8" fill="{C["yellow"]}"/>
      <circle cx="{v_cx}" cy="{v_cy}" r="3.5" fill="{C["mantle"]}"/>
    </g>

    <!-- Official Album Artwork Sleeve (Gieo) -->
    <image href="{cover_uri}" x="{art_x}" y="{art_y}" width="{art_sz}" height="{art_sz}" clip-path="url(#art-clip)" preserveAspectRatio="xMidYMid slice"/>
    <rect x="{art_x}" y="{art_y}" width="{art_sz}" height="{art_sz}" rx="10" fill="none" stroke="{C["surface1"]}" stroke-width="1.2"/>

    <!-- Track Metadata -->
    <text x="188" y="96" class="title">{escape(TRACK_TITLE)}</text>
    <text x="188" y="117" class="artist">
      <tspan fill="{C["mauve"]}">{escape(TRACK_ARTIST)}</tspan>
      <tspan fill="{C["overlay0"]}">  ·  </tspan>
      <tspan fill="{C["subtext0"]}">{escape(TRACK_ALBUM)}</tspan>
    </text>
    <text x="188" y="135" class="meta">[spotify]  loop: track  ·  click to listen ↗</text>

    <!-- Live Ticking Clock + Synced Progress Bar -->
    <text x="188" y="157" class="meta">01:</text>
{tens_svg}
{ones_svg}
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="6" rx="3" fill="{C["surface0"]}"/>
    <rect class="prog-fill" x="{bar_x}" y="{bar_y}" width="{bar_w}" height="6" rx="3" fill="url(#prog-grad)"/>
    <circle class="prog-knob" cx="{knob_x0:.1f}" cy="{bar_y + 3}" r="4.5" fill="{C["white"]}" stroke="{C["mauve"]}" stroke-width="1.5"/>
    <text x="556" y="157" class="meta">{escape(TRACK_DURATION)}</text>

    <!-- Right TUI Equalizer Box -->
    <rect x="626" y="62" width="210" height="116" rx="9" fill="{C["mantle"]}" stroke="{C["surface1"]}" stroke-width="1"/>
    <rect x="638" y="55" width="74" height="14" fill="{C["base"]}"/>
    <text x="644" y="65" class="bt" fill="{C["sapphire"]}">visualizer</text>
{chr(10).join(eq_bars)}
    <line x1="638" y1="{eq_base_y + 2}" x2="824" y2="{eq_base_y + 2}" stroke="{C["surface1"]}" stroke-width="1"/>
    <text x="640" y="168" class="meta">60Hz</text>
    <text x="720" y="168" class="meta">1kHz</text>
    <text x="794" y="168" class="meta">16kHz</text>
  </g>
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{C["surface0"]}" stroke-width="1.5"/>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", default="tokyonight", choices=list(THEMES.keys()))
    args = parser.parse_args()
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(render_svg(args.theme), encoding="utf-8")
    print(f"Generated {OUT_SVG.name} ({OUT_SVG.stat().st_size / 1024:.1f} KB, theme={args.theme})")


if __name__ == "__main__":
    main()
