"""Unit tests for the pure-stdlib profile SVG generator."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

from scripts.generate_card import LiveStats, fetch_live_stats, render_svg


class TestGenerateCard(unittest.TestCase):
    def test_render_dark_and_light_valid_xml(self) -> None:
        stats = LiveStats(
            public_code_repos=7,
            ci_passing=7,
            ci_total=7,
            primary_languages=("Python", "TypeScript", "JavaScript"),
        )
        for theme in ("dark", "light"):
            svg = render_svg(stats, theme)
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"))
            self.assertIn("7/7 CI passing", svg)
            self.assertIn("7 public repos", svg)
            self.assertIn("Python / TS / JS", svg)
            self.assertIn("Abishek V.P.T", svg)
            self.assertIn("CGPA 8.02", svg)
            self.assertNotIn("Total Stars", svg)

    def test_fetch_live_stats_excludes_profile_and_forks(self) -> None:
        fake_repos = [
            {"name": "Yeetl3r", "private": False, "fork": False, "language": None, "default_branch": "main"},
            {"name": "SEVA", "private": False, "fork": False, "language": "Python", "default_branch": "main"},
            {"name": "PDS-Global", "private": False, "fork": False, "language": "TypeScript", "default_branch": "main"},
            {"name": "PrivateRepo", "private": True, "fork": False, "language": "Python", "default_branch": "main"},
            {"name": "SomeFork", "private": False, "fork": True, "language": "Go", "default_branch": "main"},
        ]

        def fake_get(url: str, token=None):
            if "/users/" in url:
                return fake_repos
            if "/SEVA/" in url:
                return {"workflow_runs": [{"conclusion": "success"}]}
            if "/PDS-Global/" in url:
                return {"workflow_runs": [{"conclusion": "failure"}]}
            return {"workflow_runs": []}

        with patch("scripts.generate_card._github_get_json", side_effect=fake_get):
            stats = fetch_live_stats("Yeetl3r", token="dummy")

        self.assertEqual(stats.public_code_repos, 2)
        self.assertEqual(stats.ci_passing, 1)
        self.assertEqual(stats.ci_total, 2)
        self.assertEqual(stats.primary_languages, ("Python", "TypeScript"))


if __name__ == "__main__":
    unittest.main()
