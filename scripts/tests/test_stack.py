# SPDX-License-Identifier: MIT
import unittest
from xml.etree import ElementTree

from brand.colours import AZUL, BRANCO, ROSA
from build_stack import PRACTICES, ROWS, render
from tests.test_delivery_contract import TERMINAL_WORKFLOW, readme_references


class StackTest(unittest.TestCase):
    def test_every_logo_has_a_label_in_both_themes(self):
        for theme in ("Dark", "Light"):
            with self.subTest(theme=theme):
                self.assertIn(f"stack{theme}Mode.svg", readme_references())
                root = ElementTree.fromstring(render(theme == "Dark"))
                labels = {node.text for node in root.findall("{*}text")}
                names = " ".join(ROWS.values()).split()
                for _, title, first, second in PRACTICES:
                    self.assertTrue({title, first, second} <= labels)
                    names.append(title)
                    self.assertLessEqual(max(len(first), len(second)), 44)
                self.assertTrue(set(names) <= labels)
                self.assertEqual(len(root.findall("{*}path[@transform]")), len(names))

    def test_symmetric_trans_flag_colors_in_both_themes(self):
        expected = [AZUL, ROSA, BRANCO, BRANCO, ROSA, AZUL]
        dark = ElementTree.fromstring(render(True))
        light = ElementTree.fromstring(render(False))
        icons = dark.findall("{*}path[@transform]")
        bands = light.findall("{*}rect[@opacity]")
        self.assertEqual([item.get("fill") for item in bands], expected)
        for row, color in enumerate(expected):
            self.assertEqual([icon.get("fill") for icon in icons[row * 8:row * 8 + 8]], [color] * 8)

    def test_workflow_builds_stack(self):
        self.assertIn("scripts/build_stack.py", TERMINAL_WORKFLOW.read_text())
