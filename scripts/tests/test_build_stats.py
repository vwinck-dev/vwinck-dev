# SPDX-License-Identifier: MIT
import unittest

from build_stats import validate


class StatsTest(unittest.TestCase):
    overview = "<svg xmlns='http://www.w3.org/2000/svg'><th>V. Winck</th>" + "<td>0</td>" * 5 + "<td>42</td></svg>"
    languages = "<svg><span class='lang'>PHP</span></svg>"

    def test_zero_stars_are_valid(self):
        validate(self.overview, self.languages)

    def test_rejects_failed_collection(self):
        for overview, languages in (
            (self.overview.replace("V. Winck", "No Name"), self.languages),
            (self.overview.replace("42", "0"), self.languages),
            (self.overview, "<svg/>"),
        ):
            with self.subTest(overview=overview, languages=languages), self.assertRaises(ValueError):
                validate(overview, languages)


class PublicStatsTest(unittest.IsolatedAsyncioTestCase):
    async def test_public_stats_exclude_private_repos_forks_and_ignored_languages(self):
        from unittest.mock import MagicMock, patch
        from build_stats import public_snapshot

        session = MagicMock()
        response = session.get.return_value.__aenter__.return_value
        response.raise_for_status = MagicMock()
        response.json.side_effect = [
            {"name": "A & B", "followers": 1, "following": 2},
            [{"private": True}, {"private": False, "full_name": "a/fork", "fork": True},
             {"private": False, "full_name": "a/repo", "fork": False, "stargazers_count": 5,
              "forks_count": 1}],
            {"PHP": 4, "CSS": 1},
        ]
        with patch.dict("os.environ", {"GITHUB_TOKEN": "test", "EXCLUDED_LANGS": "CSS"}, clear=True):
            _, chart, fields = await public_snapshot(session, "a", "")
        self.assertEqual(fields["name"], "A &amp; B")
        self.assertEqual(fields["repos"], 1)
        self.assertEqual(fields["stars"], 5)
        self.assertEqual((await chart.languages)["PHP"]["prop"], 100)
