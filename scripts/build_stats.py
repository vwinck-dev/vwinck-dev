# SPDX-License-Identifier: MIT
"""Collect one snapshot using the pinned generator on PYTHONPATH."""

import asyncio
from collections import Counter
import os
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape


def validate(overview: str, languages: str) -> None:
    summary = ElementTree.fromstring(overview)
    chart = ElementTree.fromstring(languages)
    heading = summary.findtext(".//{*}th", "")
    values = [td.text for td in summary.findall(".//{*}td") if not td.get("class")]
    if not heading or "No Name" in heading or len(values) != 6 or values[-1] in (None, "0"):
        raise ValueError("Missing account or repositories. Keeping the published cards.")
    if not any((item.text or "").strip() for item in chart.findall(".//*[@class='lang']")):
        raise ValueError("Empty language chart. Keeping the published cards.")


def exclusions(key):
    return {entry.strip() for entry in os.getenv(key, "").split(",") if entry.strip()}


class PublicLanguages:
    """Expose the async property consumed by the upstream chart renderer."""

    def __init__(self, sizes):
        self.sizes = sizes

    @property
    async def languages(self):
        colors = ("#5BCEFA", "#F5A9B8", "#9381FF", "#36B99F", "#E59B41", "#6084CA",
                  "#CB6685", "#77A942", "#A47BBC", "#4495A3", "#E57548", "#8B9298")
        total = sum(self.sizes.values())
        if not total:
            raise ValueError("No public language data")
        return {
            escape(name): {"size": size, "prop": size * 100 / total, "color": colors[i % len(colors)]}
            for i, (name, size) in enumerate(self.sizes.most_common())
        }


async def public_snapshot(session, owner, template):
    async def get(path):
        headers = {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]}
        async with session.get("https://api.github.com" + path, headers=headers) as response:
            response.raise_for_status()
            return await response.json()

    user = await get(f"/users/{owner}")
    excluded = exclusions("EXCLUDED")
    ignored = exclusions("EXCLUDED_LANGS")
    repos = []
    page = 1
    while True:
        batch = await get(f"/users/{owner}/repos?type=owner&per_page=100&page={page}")
        repos.extend(repo for repo in batch if not repo["private"] and repo["full_name"] not in excluded
                     and (not repo["fork"] or os.getenv("COUNT_STATS_FROM_FORKS")))
        if len(batch) < 100:
            break
        page += 1

    sizes = Counter()
    for repo in repos:
        sizes.update(await get(f"/repos/{repo['full_name']}/languages"))
    for language in ignored:
        del sizes[language]

    template = template.replace("GitHub Statistics", "Public GitHub Statistics")
    for label, key, new_label, new_key in (
        ("All-time contributions", "contributions", "Followers", "followers"),
        ("Lines of code changed", "lines_changed", "Languages", "languages"),
        ("Repository views (past two weeks)", "views", "Following", "following"),
        ("Repositories with contributions", "repos", "Public repositories counted", "repos"),
    ):
        template = template.replace(label, new_label).replace("{{ " + key + " }}", "{{ " + new_key + " }}")
    return template, PublicLanguages(sizes), {
        "name": escape(user["name"] or user["login"]),
        "stars": sum(repo["stargazers_count"] for repo in repos),
        "forks": sum(repo["forks_count"] for repo in repos),
        "followers": user["followers"],
        "following": user["following"],
        "languages": len(sizes),
        "repos": len(repos),
    }


async def personal_snapshot(session, owner, token):
    from github_stats import Queries, Stats

    class ProfileQueries(Queries):
        async def query(self, query):
            result = await super().query(query)
            if result.get("errors") or not (result.get("data") or {}).get("viewer"):
                raise ValueError("GitHub GraphQL returned incomplete profile data")
            return result

    stats = Stats(owner, token, session, exclusions("EXCLUDED"), exclusions("EXCLUDED_LANGS"),
                  bool(os.getenv("COUNT_STATS_FROM_FORKS")))
    stats.queries = ProfileQueries(owner, token, session)
    await stats.get_stats()
    return stats, {
        "name": escape(await stats.name),
        "stars": await stats.stargazers,
        "forks": await stats.forks,
        "contributions": await stats.total_contributions,
        "lines_changed": sum(await stats.lines_changed),
        "views": await stats.views,
        "repos": len(await stats.all_repos),
    }


async def main():
    import aiohttp
    from generate_images import generate_languages

    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    token = os.getenv("ACCESS_TOKEN")
    async with aiohttp.ClientSession() as session:
        if token:
            async with session.get("https://api.github.com/user",
                                   headers={"Authorization": f"Bearer {token}"}) as response:
                if response.status == 401:
                    token = None
                else:
                    response.raise_for_status()
                    if (await response.json())["login"].lower() != owner.lower():
                        raise ValueError("ACCESS_TOKEN belongs to a different account")
        overview = Path("templates/overview.svg").read_text()
        if token:
            stats, fields = await personal_snapshot(session, owner, token)
        else:
            print("::warning::ACCESS_TOKEN missing or rejected. Using public statistics.")
            overview, stats, fields = await public_snapshot(session, owner, overview)
        await generate_languages(stats)
        for key, value in fields.items():
            overview = overview.replace("{{ " + key + " }}", f"{value:,}" if isinstance(value, int) else value)
        validate(overview, Path("generated/languages.svg").read_text())
        Path("generated/overview.svg").write_text(overview)


if __name__ == "__main__":
    asyncio.run(main())
