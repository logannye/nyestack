"""Exercise visibility without running a client or including private prompts."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from .catalog_audit import SKILLS, audit


def packet(*rows):
    block = "\n".join(("<skills_instructions>", "### Skill roots", "- `r3` = `/private-example`",
                       "### Available skills", *rows, "</skills_instructions>"))
    return [{"role": role, "type": "message", "content": [{"type": "input_text", "text": block}]}
            for role in ("developer", "user")]


class VisibilityTests(unittest.TestCase):
    fields = {"alpha": "Choose A.", "beta": "Choose B."}
    alpha = "- alpha: Choose A. (file: r3/alpha/SKILL.md)"
    beta = "- beta: (file: /nonexistent path/beta/SKILL.md)"

    def test_full_name_only_and_reordering(self):
        both = audit(packet(self.alpha, self.beta), self.fields)
        self.assertEqual(both, audit(packet(self.beta, self.alpha), self.fields))
        self.assertEqual((both["listed"], both["name_only"], both["full"]), (2, 1, 1))
        self.assertEqual(both["nye_entry_bytes"], len(self.alpha) + len(self.beta) + 2)

    def test_duplicate_missing_and_shadow(self):
        result = audit(packet(self.alpha, self.alpha), self.fields)
        self.assertEqual((result["missing"], result["ambiguous"]), (["beta"], ["alpha"]))
        for bad in ("r3/beta", "r9/alpha", "r3/../alpha", "r3/./alpha"):
            row = self.alpha.replace("r3/alpha", bad)
            self.assertEqual(audit(packet(row, self.beta), self.fields)["ambiguous"], ["alpha"])

    def test_shortened_description_does_not_earn_full_credit(self):
        result = audit(packet(self.alpha.replace("Choose A.", "Choose…")), self.fields)
        self.assertEqual((result["shortened_or_different"], result["full"]), (1, 0))

    def test_unknown_format_and_imitations_are_inconclusive(self):
        for value in ([], {}, packet("Unexpected format"), packet(self.beta) * 2, packet(self.beta)[1:],
                      packet("</skills_instructions>"), packet("### Available skills"), packet(self.alpha + self.beta)):
            with self.assertRaises(ValueError):
                audit(value, self.fields)
        items = packet(self.beta)
        part = items[0]["content"][0]
        part["text"] = part["text"].replace("### Available", "- `r3` = `/another`\n### Available")
        with self.assertRaises(ValueError):
            audit(items, self.fields)
        for role in ("assistant", "tool", None):
            items = packet(self.beta)
            items[0]["role"] = role
            with self.assertRaises(ValueError):
                audit(items, self.fields)

    def test_cli_rejects_missing_or_malformed_input_without_printing_prompt_data(self):
        script = Path(__file__).with_name("catalog_audit.py")
        names = [p.parent.name for p in SKILLS.glob("*/SKILL.md")]
        rows = [f"- {name}: (file: r3/{name}/SKILL.md)" for name in names]
        for data, status in ((json.dumps(packet(*rows)), 0), (json.dumps(packet(*rows[1:])), 1),
                             (json.dumps(packet("private-example")), 2),
                             ('[{"private-example":1,"private-example":2}]', 2), ('[{"private-example":NaN}]', 2)):
            result = subprocess.run([sys.executable, "-IB", str(script)], input=data, text=True, capture_output=True)
            self.assertEqual(result.returncode, status)
            self.assertNotIn("private-example", result.stdout + result.stderr)
            if status == 0:
                self.assertEqual(json.loads(result.stdout)["name_only"], len(names))
