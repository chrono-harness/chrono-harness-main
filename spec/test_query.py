import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import query


PREFIX = "chrono-harness/chrono-harness-"
PIN = "a" * 40


def node(name, *requires):
    return {"id": name, "title": name, "text": "A requirement", "requires": list(requires)}


def catalog(owner, *rows):
    return {"schema": 1, "repository": PREFIX + owner, "requirements": list(rows), "deliveries": []}


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.put("sources", {"schema": 1, "repositories": {PREFIX + "pr": PIN}})
        self.put("catalog", catalog("main", node("main/user", "pr/watch", "pr/check")))
        self.product = catalog("pr", node("pr/check", "pr/base"), node("pr/watch", "pr/base"), node("pr/base"))

    def put(self, name, value):
        (self.folder / (name + ".json")).write_text(json.dumps(value))

    def call(self, *args):
        def read(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, json.dumps(self.product).encode(), b"")
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(query.subprocess, "run", side_effect=read) as command:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                result = query.main(args, self.folder)
        self.command = command
        return result, stdout.getvalue(), stderr.getvalue()

    def test_forward_reverse_diamond(self):
        code, body, _ = self.call("needs", "main/user")
        self.assertEqual(code, 0)
        result = json.loads(body)
        self.assertEqual(set(result["related"]), {"pr/watch", "pr/check", "pr/base"})
        self.assertEqual(len(result["edges"]), 4)
        self.assertEqual(self.command.call_count, 1)
        self.assertIn(f"repos/{PREFIX}pr/contents/spec/catalog.json?ref={PIN}",
                      self.command.call_args.args[0])
        code, body, _ = self.call("impact", "pr/base")
        self.assertEqual(code, 0)
        self.assertEqual(set(json.loads(body)["related"]), {"pr/watch", "pr/check", "main/user"})

    def test_source_identity_and_git_revision(self):
        code, _, _ = self.call("--checkouts", str(self.folder), "show", "pr/base")
        self.assertEqual(code, 0)
        self.assertEqual(self.command.call_args.args[0],
                         ["git", "-C", str(self.folder / "pr"), "show", PIN + ":spec/catalog.json"])
        self.product["repository"] = PREFIX + "runner"
        self.assertIn("repository", self.call("show", "pr/base")[2])
        self.put("sources", {"schema": 1, "repositories": {PREFIX + "pr": "dev"}})
        self.assertNotEqual(self.call("check")[0], 0)
        self.command.assert_not_called()

    def test_graph_diagnoses_missing_duplicate_and_cycle(self):
        self.product["requirements"].append(node("pr/other", "pr/gone"))
        code, _, err = self.call("check")
        self.assertEqual(code, 2)
        self.assertIn("pr/other", err)
        self.assertIn("pr/gone", err)
        # A separate branch still resolves and the unrelated missing edge stays local.
        self.assertEqual(self.call("needs", "pr/watch")[0], 0)
        self.product["requirements"][-1] = node("pr/base")
        self.assertIn("duplicate", self.call("check")[2])
        self.product["requirements"].pop()
        self.product["requirements"][-1]["requires"] = ["main/user"]
        for args in [("check",), ("needs", "main/user"), ("impact", "pr/base")]:
            code, _, err = self.call(*args)
            self.assertEqual(code, 2)
            self.assertIn("cycle", err)
            self.assertIn("pr/base", err)

    def test_wrong_owner_and_duplicate_edge(self):
        self.product["requirements"].append(node("runner/alien"))
        self.assertIn("owner", self.call("check")[2])
        self.product["requirements"][-1] = node("pr/bad", "pr/base", "pr/base")
        self.assertIn("duplicate", self.call("check")[2])

    def test_source_load_preserves_original_error(self):
        result = subprocess.CompletedProcess([], 1, b"", b"missing fixed commit")
        with patch.object(query.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(ValueError, "missing fixed commit"):
                query.Catalogs(self.folder, self.folder)[PREFIX + "pr"]

    def test_duplicate_json_key_and_wrong_schema(self):
        (self.folder / "sources.json").write_text('{"schema":1,"repositories":{},"repositories":{}}')
        self.assertIn("duplicate", self.call("check")[2])
        self.put("sources", {"schema": True, "repositories": {}})
        self.assertIn("schema", self.call("check")[2])


if __name__ == "__main__":
    unittest.main()
