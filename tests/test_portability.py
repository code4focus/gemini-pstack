"""Guard the shared skill against project-local assumptions."""

import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from tools.validate import validate_skill_dir


SKILL = Path(__file__).resolve().parents[1] / "skills/pstack"
BOOKS = SKILL / "references/playbooks"


class PortabilityTests(unittest.TestCase):
    def test_personal_examples_in_fences_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "pstack"
            shutil.copytree(SKILL, root)
            with (root / "SKILL.md").open("a", encoding="utf-8") as f:
                f.write("\n```text\nMARGO\nDS-Bot\nklarkxy\n交给你了\n")
                f.write("https://github.com/sample/project/pull/12\n```\n")
            errors = [e for e in validate_skill_dir(root) if "nonportable" in e]
            self.assertEqual(len(errors), 5, errors)
            self.assertTrue(all(e.startswith("SKILL.md:") for e in errors))

    def test_update_provenance_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "pstack"
            shutil.copytree(SKILL, root)
            with (root / "references/NOTICE.md").open("a", encoding="utf-8") as f:
                f.write("\nInstalled baseline: owner `code4focus` repo `gemini-pstack` commit `" + "a" * 40 + "`\n")
            self.assertEqual(validate_skill_dir(root), [])
            source = root / "references/workflows/update.md"
            self.assertIn("code4focus/gemini-pstack", source.read_text(encoding="utf-8"))
            with source.open("a", encoding="utf-8") as f:
                f.write("\nPersonal repository: code4focus/example\n")
            self.assertTrue(any("maintainer account" in e for e in validate_skill_dir(root)))

    def test_reviewer_configuration(self):
        text = (BOOKS / "babysit.md").read_text(encoding="utf-8")
        roles = json.loads(re.search(r"```json\n(.*?)\n```", text, re.S).group(1))

        def gates(configured):
            return [roles[role] for role in configured]

        self.assertEqual(gates([]), [])
        self.assertEqual(gates(["unconfigured"]), ["inspect_findings"])
        self.assertEqual(gates(["required", "advisory", "required"]),
                         ["verify_current_head", "inspect_findings", "verify_current_head"])
        self.assertEqual(gates(["unknown_requirements"]), ["hold_merge"])

    def test_merge_permission_and_scope_are_explicit(self):
        for book in ("opening-a-pr", "autonomous-run"):
            text = (BOOKS / f"{book}.md").read_text(encoding="utf-8")
            self.assertIn("Auto-Merge: disabled", text)
            self.assertIn("scope and quoted authorization", text)
        setup = (SKILL / "references/review-loop/setup.md").read_text(encoding="utf-8")
        self.assertIn("<confirmed PR filters or none>", setup)
        self.assertIn("<confirmed Issue filters or none>", setup)
        self.assertNotIn("user:<login>", setup)
