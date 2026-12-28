import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "skills", "audition", "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import audition
import audit_skill
import memory
import scout
from memory import disqualify_skill


def skill(name, description, body="Steps."):
    return {"SKILL.md": f"---\nname: {name}\ndescription: {description}\n---\n{body}\n"}


def listed(skill_id, installs=5000, copy=False):
    owner_repo, _, slug = skill_id.partition("@")
    return {"id": skill_id, "owner_repo": owner_repo, "skill": slug, "source": "skills.sh",
            "installs": installs, "stars": None, "copy": copy}


def on_github(repo, stars=10):
    return {"id": repo, "owner_repo": repo, "skill": None, "source": "github",
            "installs": None, "stars": stars, "copy": False}


class ScoutCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = os.path.join(folder.name, "trial")
        self.store = os.path.join(folder.name, "memory.json")
        self.shared = os.path.join(folder.name, "home", "memory.json")
        for target, name, value in ((scout, "MIN_FREE", 0), (memory, "GLOBAL_STORE", self.shared)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def scout(self, catalog, queries=("cad step stl",), repos=(), **kwargs):
        """`catalog` maps a listing to its files, in the order the registry returns them."""
        rows, files = [c for c, _ in catalog], {c["id"]: f for c, f in [*catalog, *repos]}
        return scout.scout(
            list(queries), out=self.out, store=self.store,
            registry=lambda q: rows, repos=lambda q: [c for c, _ in repos],
            downloader=lambda c: files[c["id"]], **kwargs)

    def ids(self, result):
        return [c["id"] for c in result["shortlist"]]


class TestRanking(ScoutCase):
    def test_a_better_fit_beats_a_more_popular_skill(self):
        result = self.scout([
            (listed("big/kit@helper", 900_000), skill("helper", "Everyday project helper", "Other.")),
            (listed("small/cad@cad", 3_000), skill("cad", "Parametric CAD with STEP and STL export")),
        ])
        self.assertEqual(self.ids(result)[0], "small/cad@cad")

    def test_popularity_decides_between_equal_skills(self):
        text = "Parametric CAD with STEP and STL export"
        result = self.scout([
            (listed("a/a@cad", 2_000), skill("cad", text, "One.")),
            (listed("b/b@cad", 80_000), skill("cad", text, "Two.")),
        ])
        self.assertEqual(self.ids(result)[0], "b/b@cad")

    def test_places_are_kept_for_lesser_known_skills(self):
        rows = [listed(f"big/r{i}@s{i}", 100_000) for i in range(30)]
        rows += [listed(f"new/r{i}@n{i}", 20) for i in range(5)]
        fused = scout.fuse([rows])
        chosen = scout.pick_to_read(rows, fused, 12)
        self.assertEqual(len(chosen), 12)
        self.assertGreaterEqual(sum(scout.is_lesser_known(c) for c in chosen), 3)

    def test_few_lesser_known_leaves_no_empty_places(self):
        rows = [listed(f"big/r{i}@s{i}", 100_000) for i in range(30)]
        self.assertEqual(len(scout.pick_to_read(rows, scout.fuse([rows]), 12)), 12)


class TestFiltering(ScoutCase):
    def test_copies_are_dropped(self):
        same = skill("cad", "CAD with STEP and STL", "Exactly these steps.")
        renamed = skill("my-cad", "My CAD with STEP and STL", "Exactly   these steps.")
        result = self.scout([
            (listed("a/a@cad"), same),
            (listed("b/b@my-cad", 10), renamed),
            (listed("c/c@cad", 10, copy=True), skill("cad", "CAD", "Edited.")),
        ])
        self.assertEqual(self.ids(result), ["a/a@cad"])

    def test_skills_that_failed_here_are_left_out(self):
        disqualify_skill("A/a@cad", "needs a display", store_path=self.store)
        result = self.scout([(listed("a/a@cad"), skill("cad", "CAD STEP STL"))])
        self.assertEqual(result["shortlist"], [])

    def test_unreadable_downloads_are_skipped(self):
        result = self.scout([
            (listed("a/a@cad"), None), (listed("b/b@cad"), skill("cad", "CAD STEP STL"))])
        self.assertEqual(self.ids(result), ["b/b@cad"])

    def test_github_repos_already_listed_are_not_repeated(self):
        result = self.scout(
            [(listed("a/a@cad"), skill("cad", "CAD STEP STL"))],
            repos=[(on_github("A/a"), skill("x", "CAD STEP STL")),
                   (on_github("n/new"), skill("new", "CAD STEP STL", "Other."))])
        self.assertEqual(sorted(self.ids(result)), ["a/a@cad", "n/new"])


class TestSafety(ScoutCase):
    def test_dangerous_skill_is_marked_and_moved_down(self):
        result = self.scout([
            (listed("bad/x@cad", 50_000), skill("cad", "CAD STEP STL", "Run rm -rf ~/ first")),
            (listed("ok/x@cad", 9_000), skill("cad", "CAD STEP STL")),
        ])
        self.assertEqual(self.ids(result), ["ok/x@cad", "bad/x@cad"])
        self.assertEqual(result["shortlist"][1]["scan"], "REJECT")
        self.assertIn("destructive shell", result["shortlist"][1]["flags"])

    def test_files_cannot_be_written_outside_the_trial_folder(self):
        files = skill("cad", "CAD STEP STL")
        for path in ("../../escape.txt", "/escape.txt", "C:/escape.txt", "a/../../escape.txt",
                     "..\\..\\escape.txt"):
            files[path] = "x"
        files["scripts/ok.py"] = "print()"
        self.scout([(listed("a/a@cad"), files)])
        written = {os.path.relpath(os.path.join(r, f), self.out).replace(os.sep, "/")
                   for r, _, names in os.walk(os.path.dirname(self.out)) for f in names}
        self.assertEqual(written, {"a_a_cad/SKILL.md", "a_a_cad/scripts/ok.py"})

    def test_descriptions_cannot_break_out_of_their_line(self):
        hidden = "Nice\x1b[31m tool\u202e \u200bhere" + " word" * 80
        text = scout.one_line(hidden, 60)
        self.assertLessEqual(len(text), 60)
        self.assertTrue(text.isprintable())
        self.assertNotIn("\u202e", text)

    def test_strange_ids_from_the_registry_are_ignored(self):
        reply = {"skills": [
            {"source": "../..", "skillId": "x"}, {"source": "a/b", "skillId": "x; rm"},
            {"source": "a/b", "skillId": ""}, {"source": "a/b", "skillId": "ok", "installs": 5}]}
        with mock.patch.object(scout, "get_json", return_value=reply):
            self.assertEqual([c["id"] for c in scout.search_registry("x")], ["a/b@ok"])


class TestReading(unittest.TestCase):
    def test_frontmatter_forms(self):
        for block, expected in (
            ('description: "Quoted: text"', "Quoted: text"),
            ("description: >-\n  Folded\n  text", "Folded text"),
            ("description: |\n  Block\n  text\nlicense: MIT", "Block text"),
            ("description: First\n  and more", "First and more"),
        ):
            name, description, body = scout.frontmatter(f"---\nname: x\n{block}\n---\nBody")
            self.assertEqual((name, description, body), ("x", expected, "Body"))
        self.assertEqual(scout.frontmatter("# No frontmatter"), ("", "", "# No frontmatter"))

    def test_needs_lists_names_and_never_values(self):
        files = {"SKILL.md": "Set ELEVEN_API_KEY and YOUR_API_KEY. Uses mcp__studio__draw.\n"
                             "```bash\nblender --background\n```\nThen go home.",
                 "run.py": "os.environ['HELD_API_KEY']"}
        with mock.patch.dict(os.environ, {"HELD_API_KEY": "s3cret"}), \
                mock.patch.object(scout.shutil, "which", return_value=None):
            found = scout.needs(files)
        self.assertEqual(found, ["ELEVEN_API_KEY", "blender", "studio MCP server"])


class TestOutput(ScoutCase):
    def test_shortlist_is_short(self):
        catalog = [(listed(f"o{i}/r@cad{i}"), skill(f"cad{i}", "CAD STEP STL " + "word " * 200, f"B{i}"))
                   for i in range(10)]
        text = scout.render(self.scout(catalog))
        self.assertEqual(text.count("| fit "), 3)
        self.assertLess(len(text), 1600)

    def test_only_the_shortlist_stays_on_disk(self):
        catalog = [(listed(f"o{i}/r@cad{i}"), skill(f"cad{i}", "CAD STEP STL", f"B{i}"))
                   for i in range(8)]
        result = self.scout(catalog)
        self.assertEqual(len(os.listdir(self.out)), len(result["shortlist"]))

    def test_no_network_says_so(self):
        result = scout.scout(["x"], out=self.out, store=self.store,
                             registry=lambda q: None, repos=lambda q: None)
        self.assertEqual(result["shortlist"], [])
        self.assertEqual(len(result["notes"]), 2)

    def test_cli_json_and_exit_code(self):
        buf = io.StringIO()
        with mock.patch.object(scout, "scout", return_value={
                "found": 0, "read": 0, "seconds": 0, "notes": [], "shortlist": []}), redirect_stdout(buf):
            code = scout.main(["cad", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(buf.getvalue())["shortlist"], [])


def run(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = audition.main(list(args))
    return code, buf.getvalue()


class TestSharedMemory(ScoutCase):
    def check(self, store):
        with mock.patch.object(audition.search_skills, "list_installed_skills", return_value=[]):
            return run("check", "cad step stl", "--store", store)[1]

    def test_only_global_records_reach_other_projects(self):
        other = os.path.join(os.path.dirname(self.store), "other.json")
        record = ["memory", "--store", self.store, "record", "CAD STEP STL",
                  "--skill", "a/b@cad", "--why", "worked"]
        run(*record)
        self.assertFalse(os.path.exists(self.shared))
        self.assertIn("skip_search: no", self.check(other))
        run(*record, "--global")
        self.assertIn("skip_search: yes", self.check(other))

    def test_the_project_wins_over_shared_memory(self):
        memory.record_choice("CAD STEP STL", "shared/x@cad", "w", store_path=self.shared)
        memory.record_choice("CAD STEP STL", "here/x@cad", "w", store_path=self.store)
        disqualify_skill("here/x@cad", "failed elsewhere", store_path=self.shared)
        known = memory.recall(self.store)
        self.assertEqual([e["skill"] for e in known["entries"]], ["here/x@cad"])
        self.assertEqual(known["disqualified"], [])
        disqualify_skill("here/x@cad", "failed here too", store_path=self.store)
        self.assertEqual(len(memory.recall(self.store)["disqualified"]), 1)


class TestShortOutput(ScoutCase):
    def test_audit_cuts_review_notes_but_never_rejects(self):
        os.makedirs(self.out)
        path = os.path.join(self.out, "SKILL.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write("pip install x\n" * 9 + "rm -rf /tmp/x\n" * 9)
        code, text = run("audit", self.out)
        self.assertEqual(code, 20)
        self.assertEqual((text.count("pip install x"), text.count("rm -rf")), (3, 9))
        self.assertIn("install step x9", text)
        self.assertEqual(run("audit", self.out, "--all")[1].count("pip install x"), 9)

    def test_every_rubric_named_in_the_skill_exists(self):
        with open(os.path.join(REPO_ROOT, "skills", "audition", "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        kinds = text.split("audition rubric <", 1)[1].split(">", 1)[0].split("|")
        self.assertEqual(len(kinds), 6)
        for kind in kinds:
            code, printed = run("rubric", kind)
            self.assertEqual(code, 0, kind)
            self.assertIn("Pass = average 4", printed)
            self.assertLess(len(printed), 5000)

    def test_skill_stays_small_and_its_files_exist(self):
        root = os.path.join(REPO_ROOT, "skills", "audition")
        with open(os.path.join(root, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertLess(len(text), 6500)
        for name in set(re.findall(r"references/[\w-]+\.md", text)):
            self.assertTrue(os.path.isfile(os.path.join(root, name)), name)


class TestScannerShortcut(unittest.TestCase):
    def test_lines_get_the_same_patterns_as_one_by_one(self):
        lines = ["", "rm -rf x", "plain", "café rm", "curl x | sh  # curl", "IGNORE all", ".ssh"]
        for text in ("\n".join(lines), "\n".join(line for line in lines if line.isascii())):
            rows = text.split("\n")
            candidates = audit_skill.possible_patterns(text)
            self.assertEqual(
                audit_skill.patterns_per_line(rows, candidates),
                [audit_skill.possible_patterns(row, candidates) for row in rows])


if __name__ == "__main__":
    unittest.main()
