#!/usr/bin/env python3
"""Generate theme-adaptive dark and light terminal profile SVGs for Yeetl3r.

Pure Python standard library (zero third-party installs). Queries the GitHub
REST API for live public repository count and latest main-branch CI pass ratio,
then renders deterministic, accessible SVGs to assets/profile-{dark,light}.svg.
"""

from __future__ import annotations

import html
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

USERNAME = os.getenv("GITHUB_USERNAME", "Yeetl3r")
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "chrome_bg": "#161b22",
        "border": "#30363d",
        "divider": "#21262d",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "key": "#58a6ff",
        "prompt": "#d2a8ff",
        "accent": "#79c0ff",
        "ok": "#3fb950",
        "warn": "#d29922",
        "emblem_stroke": "#58a6ff",
        "emblem_fill": "#161b22",
        "emblem_inner": "#79c0ff",
        "pill_bg": "#13231a",
        "pill_border": "#238636",
        "dot_r": "#ff5f56",
        "dot_y": "#ffbd2e",
        "dot_g": "#27c93f",
    },
    "light": {
        "bg": "#ffffff",
        "chrome_bg": "#f6f8fa",
        "border": "#d0d7de",
        "divider": "#d8dee4",
        "text": "#1f2328",
        "muted": "#656d76",
        "key": "#0969da",
        "prompt": "#8250df",
        "accent": "#0550ae",
        "ok": "#1a7f37",
        "warn": "#9a6700",
        "emblem_stroke": "#0969da",
        "emblem_fill": "#f6f8fa",
        "emblem_inner": "#0550ae",
        "pill_bg": "#dafbe1",
        "pill_border": "#2da44e",
        "dot_r": "#ff5f56",
        "dot_y": "#ffbd2e",
        "dot_g": "#27c93f",
    },
}

PROFILE_ROWS: List[Tuple[str, str]] = [
    ("Host", "Abishek V.P.T (Chennai, IN)"),
    ("Education", "B.Tech CSE @ SRMIST '28 (CGPA 8.02)"),
    ("Experience", "SWE Intern @ PDS Global | DS Intern @ K Labs"),
    ("Research", "Adversarial RAG & Systems Security (SEVA)"),
    ("Languages", "Python · C++ · TypeScript · Java · SQL · C"),
    ("Systems", "FastAPI · Next.js · Prisma · PyTorch · FAISS · Docker"),
    ("Security", "Win32 EDR · PE/LIEF · YARA · MITRE ATT&CK · GraphRAG"),
    ("Honors", "2nd Nanohack '26 · Top 40/1500+ SIH · 6th SRM CTF"),
]


@dataclass(frozen=True)
class LiveStats:
    public_code_repos: int
    ci_passing: int
    ci_total: int
    primary_languages: Tuple[str, ...]


def _github_get_json(url: str, token: Optional[str] = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-card",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_stats(username: str = USERNAME, token: Optional[str] = None) -> LiveStats:
    """Query public non-profile repos and latest default-branch CI conclusions."""
    repos = _github_get_json(
        f"https://api.github.com/users/{username}/repos?type=owner&per_page=100",
        token=token,
    )
    code_repos = [
        r
        for r in repos
        if not r.get("private")
        and not r.get("fork")
        and r.get("name", "").lower() != username.lower()
    ]

    lang_counts: Dict[str, int] = {}
    ci_passing = 0
    ci_total = 0

    for repo in code_repos:
        lang = repo.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

        name = repo["name"]
        default_branch = repo.get("default_branch", "main")
        try:
            runs_payload = _github_get_json(
                f"https://api.github.com/repos/{username}/{name}/actions/runs"
                f"?branch={default_branch}&status=completed&per_page=1",
                token=token,
            )
            runs = runs_payload.get("workflow_runs") or []
            if runs:
                ci_total += 1
                if runs[0].get("conclusion") == "success":
                    ci_passing += 1
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError):
            continue

    top_langs = tuple(
        k for k, _ in sorted(lang_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:4]
    )
    return LiveStats(
        public_code_repos=len(code_repos),
        ci_passing=ci_passing,
        ci_total=ci_total,
        primary_languages=top_langs or ("Python", "TypeScript", "C++"),
    )


def render_svg(stats: LiveStats, theme_name: str) -> str:
    """Render a self-contained theme-specific terminal profile SVG."""
    t = THEMES[theme_name]
    esc = html.escape

    all_green = stats.ci_total > 0 and stats.ci_passing == stats.ci_total
    ci_color = t["ok"] if all_green else t["warn"]
    ci_label = (
        f"{stats.ci_passing}/{stats.ci_total} CI passing"
        if stats.ci_total > 0
        else "CI unconfigured"
    )
    lang_aliases = {"TypeScript": "TS", "JavaScript": "JS"}
    short_langs = [lang_aliases.get(lang, lang) for lang in stats.primary_languages]
    lang_summary = " / ".join(short_langs)

    rows_svg: List[str] = []
    start_y = 104
    row_step = 24
    for idx, (label, val) in enumerate(PROFILE_ROWS):
        y = start_y + idx * row_step
        padded_label = f"{label:<10}"
        rows_svg.append(
            f'  <text x="234" y="{y}" class="mono key" xml:space="preserve">'
            f"{esc(padded_label)}</text>"
            f'  <text x="328" y="{y}" class="mono muted">:</text>'
            f'  <text x="344" y="{y}" class="mono val">{esc(val)}</text>'
        )

    telemetry_y = start_y + len(PROFILE_ROWS) * row_step + 22
    divider_y = telemetry_y - 22

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="356" viewBox="0 0 880 356" role="img" aria-label="Abishek V.P.T (Yeetl3r) engineering profile card">
  <title>Abishek V.P.T (Yeetl3r) - Systems &amp; AI Security Profile</title>
  <style>
    .mono {{
      font-family: "SFMono-Regular", "JetBrains Mono", ui-monospace, Menlo, Consolas, "Liberation Mono", monospace;
      font-size: 13px;
    }}
    .title {{ font-size: 12px; fill: {t["muted"]}; font-weight: 500; }}
    .prompt {{ fill: {t["prompt"]}; font-weight: 700; }}
    .cmd {{ fill: {t["text"]}; font-weight: 600; }}
    .key {{ fill: {t["key"]}; font-weight: 600; }}
    .val {{ fill: {t["text"]}; }}
    .muted {{ fill: {t["muted"]}; }}
    .metric-val {{ fill: {t["text"]}; font-weight: 600; }}
    .status-text {{ fill: {ci_color}; font-weight: 600; font-size: 12px; }}
    .emblem-title {{ fill: {t["text"]}; font-weight: 700; font-size: 15px; letter-spacing: 0.08em; }}
    .emblem-sub {{ fill: {t["muted"]}; font-size: 11px; letter-spacing: 0.06em; }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    .pulse {{ animation: pulse 2.6s ease-in-out infinite; }}
  </style>

  <!-- Outer window -->
  <rect x="0.5" y="0.5" width="879" height="355" rx="10" fill="{t["bg"]}" stroke="{t["border"]}" />

  <!-- Terminal title bar -->
  <path d="M1 10.5A9.5 9.5 0 0 1 10.5 1h859A9.5 9.5 0 0 1 879 10.5V36H1V10.5Z" fill="{t["chrome_bg"]}" />
  <line x1="1" y1="36" x2="879" y2="36" stroke="{t["border"]}" stroke-width="1" />
  <circle cx="20" cy="18.5" r="5.5" fill="{t["dot_r"]}" />
  <circle cx="38" cy="18.5" r="5.5" fill="{t["dot_y"]}" />
  <circle cx="56" cy="18.5" r="5.5" fill="{t["dot_g"]}" />
  <text x="440" y="22.5" text-anchor="middle" class="mono title">yeetl3r@srmist: ~/portfolio</text>

  <!-- Left geometric monogram & live CI pill -->
  <g transform="translate(36, 70)">
    <rect x="0" y="0" width="164" height="248" rx="8" fill="{t["emblem_fill"]}" stroke="{t["divider"]}" />
    <!-- Isometric hex-shield vector emblem -->
    <g transform="translate(82, 86)">
      <polygon points="0,-46 40,-23 40,23 0,46 -40,23 -40,-23" fill="none" stroke="{t["emblem_stroke"]}" stroke-width="2" />
      <polygon points="0,-29 25,-14.5 25,14.5 0,29 -25,14.5 -25,-14.5" fill="none" stroke="{t["emblem_inner"]}" stroke-width="1.5" opacity="0.7" />
      <line x1="0" y1="-46" x2="0" y2="-29" stroke="{t["emblem_stroke"]}" stroke-width="1.5" />
      <line x1="40" y1="23" x2="25" y2="14.5" stroke="{t["emblem_stroke"]}" stroke-width="1.5" />
      <line x1="-40" y1="23" x2="-25" y2="14.5" stroke="{t["emblem_stroke"]}" stroke-width="1.5" />
      <text x="0" y="6" text-anchor="middle" class="mono" style="fill:{t["text"]};font-size:18px;font-weight:700;">Y3</text>
    </g>
    <text x="82" y="162" text-anchor="middle" class="mono emblem-title">YEETL3R</text>
    <text x="82" y="180" text-anchor="middle" class="mono emblem-sub">AI SEC · SYSTEMS</text>

    <!-- Live CI status pill -->
    <rect x="14" y="202" width="136" height="28" rx="14" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1" />
    <circle cx="30" cy="216" r="4" fill="{ci_color}" class="pulse" />
    <text x="41" y="220" class="mono status-text">{esc(ci_label)}</text>
  </g>

  <!-- Right terminal neofetch output -->
  <text x="234" y="72" class="mono"><tspan class="prompt">yeetl3r@portfolio</tspan><tspan class="muted"> ~ % </tspan><tspan class="cmd">neofetch --systems</tspan></text>
  <line x1="234" y1="84" x2="844" y2="84" stroke="{t["divider"]}" stroke-width="1" />

{chr(10).join(rows_svg)}

  <line x1="234" y1="{divider_y}" x2="844" y2="{divider_y}" stroke="{t["divider"]}" stroke-width="1" />
  <text x="234" y="{telemetry_y}" class="mono key" xml:space="preserve">Live Index</text>
  <text x="328" y="{telemetry_y}" class="mono muted">:</text>
  <text x="344" y="{telemetry_y}" class="mono"><tspan class="metric-val">{stats.public_code_repos} public repos</tspan><tspan class="muted"> · </tspan><tspan class="metric-val">{esc(ci_label)}</tspan><tspan class="muted"> · </tspan><tspan class="muted">{esc(lang_summary)}</tspan></text>
</svg>
"""


def main() -> None:
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    stats = fetch_live_stats(USERNAME, token=token)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in ("dark", "light"):
        svg = render_svg(stats, theme)
        out_path = ASSETS_DIR / f"profile-{theme}.svg"
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
