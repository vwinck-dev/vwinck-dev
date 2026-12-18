# SPDX-License-Identifier: MIT
"""Render the profile technology grid with local Simple Icons paths."""

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

from brand.colours import AZUL, BRANCO, NEUTRALS_DARK, NEUTRALS_LIGHT, ROSA, TERMINAL
from brand.fonts import FONT_STACK, font_faces
from brand.layout import CARD_INSET, CARD_RADIUS, LAYOUT_WIDTH

ICONS = Path(__file__).resolve().parents[1] / "assets/icons/paths.json"
ROWS = {
    "languages": "PHP JavaScript TypeScript Python Java C C++ Bash",
    "backend": "Laravel Filament Livewire Node.js NestJS Express Flask Socket.IO",
    "frontend": "Vue React Inertia Tailwind Vite Bootstrap HTML CSS",
    "data": "PostgreSQL MySQL MariaDB SQLite Redis Meilisearch Sequelize Zod",
    "platform": "Linux Docker Kubernetes OpenShift ArgoCD NGINX Prometheus Grafana",
    "tooling": "Git Actions GitLab Composer pnpm Vitest QEMU ESP32",
}


PRACTICES = (
    ("Jira", "Planning & requirements", "Jira · backlog refinement · sprint planning",
     "Requirements analysis · acceptance criteria"),
    ("UML", "Architecture", "Clean architecture · API design · UML",
     "Data modeling · architecture decisions"),
    ("Git", "Development methods", "Iterative delivery · TDD · code review",
     "Refactoring · versioned releases"),
    ("Markdown", "Technical writing", "Markdown · Mermaid · Wiki.js",
     "API guides · decision records · runbooks"),
    ("Testing Library", "Testing", "Unit · integration · end-to-end · regression",
     "Pest · PHPUnit · Vitest · Playwright"),
    ("ESLint", "Code quality", "PHPStan · Larastan · ESLint · Pint",
     "Static analysis · accessibility checks"),
    ("OWASP", "Application security", "OWASP Top 10 · threat modeling",
     "Secure code review · dependency scanning"),
    ("Wireshark", "Pentesting", "Kali Linux · Nmap · Wireshark",
     "Web security testing · traffic analysis"),
    ("Actions", "DevOps & delivery", "GitHub Actions · GitLab CI · GitOps",
     "Argo CD · OpenShift · rollback planning"),
    ("Grafana", "Operations", "Prometheus · Grafana · monitoring",
     "Capacity planning · troubleshooting"),
)
BANDS = (AZUL, ROSA, BRANCO, BRANCO, ROSA, AZUL)


def render(dark: bool) -> str:
    paths = json.loads(ICONS.read_text())
    neutral = NEUTRALS_DARK if dark else NEUTRALS_LIGHT
    bg, ink = (TERMINAL, BRANCO) if dark else (BRANCO, TERMINAL)
    grid_bottom = 49 + 72 * len(ROWS)
    height = grid_bottom + 60 + 84 * ((len(PRACTICES) + 1) // 2)
    width = LAYOUT_WIDTH - 2 * CARD_INSET
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LAYOUT_WIDTH}" height="{height}" '
        f'viewBox="0 0 {LAYOUT_WIDTH} {height}">',
        '<title>Technology stack and software development practices</title>',
        f'<style>{font_faces()}text{{font:12px {FONT_STACK};fill:{neutral.text}}}'
        f'.heading{{font-size:14px;font-weight:600;fill:{AZUL if dark else ink}}}</style>',
        f'<rect x="{CARD_INSET}" y="{CARD_INSET}" width="{width}" height="{height-2*CARD_INSET}" '
        f'rx="{CARD_RADIUS}" fill="{bg}" stroke="{neutral.border}"/>',
        '<text class="heading" x="29" y="35">Technology stack</text>',
    ]
    for row, (group, names) in enumerate(ROWS.items()):
        y = 49 + 72 * row
        color = BANDS[row] if dark else ink
        if not dark:
            parts.append(f'<rect x="6" y="{y}" width="{width-2}" height="72" '
                         f'fill="{BANDS[row]}" opacity=".22"/>')
        parts.append(f'<path stroke="{neutral.border}" d="M29 {y}H771"/>')
        parts.append(f'<text x="29" y="{y+40}">{group}</text>')
        for index, name in enumerate(names.split()):
            x = 150 + index * 83
            parts.append(f'<path transform="translate({x-12} {y+13})" fill="{color}" d="{paths[name]}"/>')
            parts.append(f'<text x="{x}" y="{y+57}" text-anchor="middle">{escape(name)}</text>')
    parts.append(f'<path stroke="{neutral.border}" d="M6 {grid_bottom}H794"/>')
    parts.append(f'<text class="heading" x="29" y="{grid_bottom+32}">Software development lifecycle</text>')
    for index, (icon, title, line1, line2) in enumerate(PRACTICES):
        row, column = divmod(index, 2)
        x, y = 29 + column * 383, grid_bottom + 48 + row * 84
        parts.append(f'<path stroke="{neutral.border}" d="M{x} {y}h359"/>')
        parts.append(f'<path transform="translate({x} {y+15})" fill="{ink}" d="{paths[icon]}"/>')
        parts.append(f'<text x="{x+36}" y="{y+26}" style="font-weight:600;fill:{ink}">{escape(title)}</text>')
        for offset, line in ((46, line1), (64, line2)):
            parts.append(f'<text x="{x+36}" y="{y+offset}">{escape(line)}</text>')
    return "\n".join(parts) + "\n</svg>\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    directory = parser.parse_args().out_dir
    directory.mkdir(parents=True, exist_ok=True)
    for theme in ("Dark", "Light"):
        (directory / f"stack{theme}Mode.svg").write_text(render(theme == "Dark"))
