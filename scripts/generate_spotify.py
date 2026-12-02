#!/usr/bin/env python3
"""Generate a Tokyo Night Terminal Spotify Now Playing SVG (ncspot / TUI style)."""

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
    return "M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.72 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"


def render_svg(theme_name: str = "tokyonight") -> str:
    C = THEMES[theme_name]
    cover_uri = get_cover_data_uri()
    sp_path = get_spotify_path()

    width = 860
    height = 192
    pad_x = 24

    # 16 animated musical equalizer bars in the right TUI visualizer pane
    eq_x0 = 640
    eq_base_y = 152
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
    <clipPath id="spwc"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/></clipPath>
    <clipPath id="art-clip"><rect x="36" y="72" width="96" height="96" rx="10"/></clipPath>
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
    .eq{{transform-box:view-box}}
    {" ".join(eq_css)}
    @keyframes eqb{{0%{{transform:scaleY(.18);opacity:.65}}50%{{transform:scaleY(.62);opacity:.88}}100%{{transform:scaleY(1);opacity:1}}}}
    .prog-fill{{transform-origin:194px 153px;animation:pfill 28s linear infinite}}
    @keyframes pfill{{0%{{transform:scaleX(.18)}}100%{{transform:scaleX(.94)}}}}
    .prog-knob{{animation:pknob 28s linear infinite}}
    @keyframes pknob{{0%{{transform:translateX(0px)}}100%{{transform:translateX(268px)}}}}
    @media (prefers-reduced-motion:reduce){{
      .pulse,.eq,.prog-fill,.prog-knob{{animation:none}}
      .eq{{transform:scaleY(.55)}}.prog-fill{{transform:scaleX(.52)}}.prog-knob{{transform:translateX(120px)}}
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

    <!-- Official Spotify Icon + Breathing Playing Status -->
    <svg x="706" y="41" width="15" height="15" viewBox="0 0 24 24"><path d="{sp_path}" fill="{C["green"]}"/></svg>
    <circle class="pulse" cx="732" cy="48.5" r="3.2" fill="{C["green"]}"/>
    <text x="741" y="52.5" class="bt" fill="{C["green"]}">NOW PLAYING</text>

    <!-- Main Player Container -->
    <rect x="{pad_x}" y="62" width="586" height="116" rx="9" fill="{C["mantle"]}" stroke="{C["surface1"]}" stroke-width="1"/>

    <!-- Official Album Artwork (Gieo) -->
    <image href="{cover_uri}" x="36" y="72" width="96" height="96" clip-path="url(#art-clip)" preserveAspectRatio="xMidYMid slice"/>
    <rect x="36" y="72" width="96" height="96" rx="10" fill="none" stroke="{C["surface1"]}" stroke-width="1.2"/>

    <!-- Track Metadata -->
    <text x="150" y="96" class="title">{escape(TRACK_TITLE)}</text>
    <text x="150" y="117" class="artist">
      <tspan fill="{C["mauve"]}">{escape(TRACK_ARTIST)}</tspan>
      <tspan fill="{C["overlay0"]}">  ·  </tspan>
      <tspan fill="{C["subtext0"]}">{escape(TRACK_ALBUM)}</tspan>
    </text>
    <text x="150" y="135" class="meta">[spotify]  loop: track  ·  click to listen ↗</text>

    <!-- Animated Progress Bar -->
    <text x="150" y="157" class="meta">01:12</text>
    <rect x="194" y="150" width="352" height="6" rx="3" fill="{C["surface0"]}"/>
    <rect class="prog-fill" x="194" y="150" width="352" height="6" rx="3" fill="url(#prog-grad)"/>
    <circle class="prog-knob" cx="257" cy="153" r="4.5" fill="{C["white"]}" stroke="{C["mauve"]}" stroke-width="1.5"/>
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
