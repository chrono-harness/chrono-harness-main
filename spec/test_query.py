import io
import ctypes
import hashlib
import json
import re
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import query
from catalog import SPEC_ID


PREFIX = "chrono-harness/chrono-harness-"
PIN = "a" * 40


def observe_identifier_query(folder, artifact_sha256):
    """Compare the compiled ID transitions to the Python grammar and trace a real lookup."""
    installed = query.releases.destination_installation(folder)
    prefixes = ("", "x", "x/", "x/y", "!")
    patterns = (re.compile(""), re.compile("[a-z0-9][a-z0-9-]*"),
                re.compile("[a-z0-9][a-z0-9-]*/"), SPEC_ID)
    with query.releases.verified_library(folder, installed) as library:
        step = query.releases.byte_function(library, "spec_id_step", 2)
        for state, prefix in enumerate(prefixes):
            for byte in range(256):
                word = prefix + chr(byte)
                expect = next((i for i, pattern in enumerate(patterns) if pattern.fullmatch(word)), 4)
                if step(state, byte) != expect:
                    raise ValueError(f"SPEC ID transition differs at state {state}, byte {byte}")

    current = ctypes.CDLL.__getitem__
    calls = 0

    def observe(library, symbol):
        function = current(library, symbol)
        if symbol == "spec_id_step":
            if hashlib.sha256(Path(library._name).read_bytes()).hexdigest() != artifact_sha256:
                raise ValueError("SPEC ID query loaded a different compiler product")

            def after(result, function, args):
                nonlocal calls
                calls += 1
                return result

            function.errcheck = after
        return function

    with query.releases.verified_library(folder, installed) as proof, patch.object(ctypes.CDLL, "__getitem__", observe):
        expect = query.releases.byte_function(proof, "spec_expected_lookup", 4)
        decisions = []
        for identifier, expected_status in (("main/spec-tracking", 0), ("main//invalid", 2)):
            before = calls
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = query.main(["show", identifier], folder)
            valid = expected_status == 0
            if valid:
                matches = json.loads(stdout.getvalue())["requirement"]["id"] == identifier and not stderr.getvalue()
            else:
                matches = not stdout.getvalue() and "invalid SPEC ID" in stderr.getvalue()
            decisions.append(expect(valid, status, matches, calls > before))
        before = calls
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(query.releases, "destination_installation", return_value=None), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            status = query.main(["show", "main/spec-tracking"], folder)
        matches = json.loads(stdout.getvalue())["requirement"]["id"] == "main/spec-tracking" and not stderr.getvalue()
        decisions.append(expect(1, status, matches, calls > before))
        if decisions != [1, 1, 0] or not matches or status != 0:
            raise ValueError(f"unexpected graph replay decisions {decisions}")
    return {"transition_cases": 256 * len(prefixes), "query_calls": calls, "lookup_expectations": decisions,
            "artifact_sha256": artifact_sha256}


def node(name, *requires):
    return {"id": name, "title": name, "behavior": "Return fixed jobs", "acceptance": ["Match the run ID"], "requires": list(requires)}


def catalog(owner, *rows):
    return {"schema": 2, "repository": PREFIX + owner, "requirements": list(rows), "deliveries": []}

def observe_graph_query(folder, artifact_sha256):
    """Run the graph CLI against staged JSON and record the actual ranked edges."""
    calls = []
    schema_results = []
    header_results = []
    contract_results = []
    row_results = []
    impact_results = []
    requires_results = []
    original = ctypes.CDLL.__getitem__

    def observe(library, symbol):
        function = original(library, symbol)
        observed = {"spec_graph_edge": calls, "spec_catalog_schema": schema_results,
                    "spec_catalog_header": header_results, "spec_contract_error": contract_results,
                    "spec_requirement_error": row_results, "spec_impact_member": impact_results,
                    "spec_requires_error": requires_results}.get(symbol)
        if observed is not None:
            if hashlib.sha256(Path(library._name).read_bytes()).hexdigest() != artifact_sha256:
                raise ValueError("graph query loaded a different compiler product")

            def record(result, function, args):
                observed.append(result)
                return result

            function.errcheck = record
        return function

    # The caller owns this temporary, installed host. Exercise the ordinary JSON
    # decoder and CLI without relying on a remote repository or mutable graph.
    (folder / "sources.json").write_text(json.dumps({"schema": 1, "repositories": {}}))
    leaf = node("main/base")
    top = node("main/product", "main/base")
    cases = [
        (["needs", "main/product"], [leaf, top], [0], None),
        (["impact", "main/base"], [leaf, top], [0], None),
        (["check"], [leaf, top], [0], None),
        (["check"], [top], [1], "requires missing SPEC main/base"),
        (["check"], [node("main/base", "main/product"), top], [2, 2], "dependency cycle:"),
    ]
    with patch.object(ctypes.CDLL, "__getitem__", observe):
        for argv, nodes, expected, error in cases:
            (folder / "catalog.json").write_text(json.dumps(catalog("main", *nodes)))
            stdout, stderr = io.StringIO(), io.StringIO()
            before = len(calls)
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = query.main(argv, folder)
            if calls[before:] != expected or status != (2 if error else 0):
                raise ValueError(f"{argv} returned {status} with graph edge results {calls[before:]}")
            if error:
                if error not in stderr.getvalue() or stdout.getvalue():
                    raise ValueError(f"{argv} lost its graph diagnostic")
            elif not json.loads(stdout.getvalue()) or stderr.getvalue():
                raise ValueError(f"{argv} did not return a graph result")
        # The order is prerequisite-first. The unrelated leaf stays outside
        # the closure, the root seeds it, and the dependent joins it.
        (folder / "catalog.json").write_text(json.dumps(catalog("main", node("main/unrelated"), leaf, top)))
        stdout, stderr = io.StringIO(), io.StringIO()
        before = len(impact_results)
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = query.main(["impact", "main/base"], folder)
        if (status or stderr.getvalue() or json.loads(stdout.getvalue())["related"] != ["main/product"]
                or impact_results[before:] != [0, 1, 1]):
            raise ValueError("impact selection did not follow the ranked dependencies")

        valid = catalog("main", leaf)
        malformed = [
            (dict(valid, schema=True), [0], [], "expected schema"),
            (dict(valid, schema=258), [0], [], "expected schema"),
            (dict(valid, unexpected=True), [1], [1], "expected schema, repository"),
            (dict(valid, repository=PREFIX + "other"), [1], [2], "expected repository"),
            (dict(valid, requirements={}), [1], [2], "requirements array"),
        ]
        for document, schemas, headers, message in malformed:
            (folder / "catalog.json").write_text(json.dumps(document))
            s, h = len(schema_results), len(header_results)
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = query.main(["list", "main"], folder)
            if status != 2 or stdout.getvalue() or message not in stderr.getvalue():
                raise ValueError(f"invalid catalog did not report {message}")
            if schema_results[s:] != [1, *schemas] or header_results[h:] != headers:
                raise ValueError(f"catalog {message} did not consume the verified decisions")
        bad_contracts = [
            ({"id": "main/issue-12"}, 1, "capability name"),
            ({"other": True}, 2, "unknown fields"),
            ({"details": ""}, 3, "nonempty details"),
            ({"acceptance": []}, 4, "acceptance criteria"),
            ({"evidence": ["http://example.org"]}, 5, "HTTPS evidence"),
            ({"behavior": "", "evidence": ["https://["]}, 3, "nonempty behavior"),
        ]
        for changes, expected, message in bad_contracts:
            document = catalog("main", dict(leaf, **changes))
            (folder / "catalog.json").write_text(json.dumps(document))
            before = len(contract_results)
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = query.main(["list", "main"], folder)
            if (status != 2 or stdout.getvalue() or message not in stderr.getvalue()
                    or contract_results[before:] != [expected]):
                raise ValueError(f"invalid contract did not exercise decision {expected}: {message}")
        bad_rows = [
            ([None], [1], "requirement must be an object"),
            ([dict(leaf, id=[])], [2], "invalid SPEC ID"),
            ([node("other/alien")], [3], "wrong owner"),
            ([leaf, leaf], [0, 4], "duplicate SPEC ID"),
            ([dict(leaf, title=" ")], [5], "title is required"),
        ]
        for rows, expected, message in bad_rows:
            (folder / "catalog.json").write_text(json.dumps(catalog("main", *rows)))
            before = len(row_results)
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = query.main(["list", "main"], folder)
            if status != 2 or stdout.getvalue() or message not in stderr.getvalue() or row_results[before:] != expected:
                raise ValueError(f"invalid requirement did not exercise {expected}: {message}")
        for raw, expected, message in [(None, 1, "requires must be an array"), ([None], 2, "invalid SPEC ID"),
                                       (["main/base", "main/base"], 3, "duplicate prerequisite")]:
            (folder / "catalog.json").write_text(json.dumps(catalog("main", dict(leaf, requires=raw))))
            before = len(requires_results)
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = query.main(["list", "main"], folder)
            if status != 2 or stdout.getvalue() or message not in stderr.getvalue() or requires_results[before:] != [expected]:
                raise ValueError(f"invalid prerequisites did not exercise {expected}: {message}")
    return {"cases": len(cases), "edge_results": calls, "schema_results": schema_results,
            "header_results": header_results, "contract_results": contract_results, "requirement_results": row_results,
            "impact_results": impact_results, "requires_results": requires_results, "artifact_sha256": artifact_sha256}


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
        with patch.object(subprocess, "run", side_effect=read) as command:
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
        self.assertEqual(self.command.call_args.args[0],
                         ["curl", "--disable", "--proto", "=https", "--fail", "--silent", "--show-error",
                          f"https://raw.githubusercontent.com/{PREFIX}pr/{PIN}/spec/catalog.json"])
        code, body, _ = self.call("impact", "pr/base")
        self.assertEqual(code, 0)
        self.assertEqual(set(json.loads(body)["related"]), {"pr/watch", "pr/check", "main/user"})

    def test_product_discovery_and_readable_contract(self):
        self.assertEqual(json.loads(self.call("list")[1])["products"], ["main", "pr"])
        self.command.assert_not_called()
        self.assertEqual([r["id"] for r in json.loads(self.call("list", "pr")[1])["requirements"]],
                         ["pr/base", "pr/check", "pr/watch"])
        self.assertEqual(self.command.call_count, 1)
        self.assertIn("unknown product", self.call("list", "missing")[2])
        code, text, _ = self.call("show", "main/user", "--format", "text")
        self.assertEqual(code, 0)
        for value in ("main/user", "Return fixed jobs", "Match the run ID", "pr/watch"):
            self.assertIn(value, text)

    def test_live_protocol_checks_behavior_acceptance_and_semantic_identity(self):
        for field, value, message in [("acceptance", [], "acceptance"), ("acceptance", [False], "acceptance"),
                                      ("behavior", "  ", "behavior"), ("id", "pr/scenario-001", "capability"),
                                      ("origin", [12, 23], "unknown fields"), ("evidence", ["local.md"], "HTTPS")]:
            with self.subTest(field=field):
                self.product["requirements"] = [dict(node("pr/base"), **{field: value})]
                self.assertIn(message, self.call("list", "pr")[2])
        self.product["schema"] = 1
        self.assertIn("schema", self.call("list", "pr")[2])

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

    def test_unmerged_product_against_pinned_graph(self):
        self.put("candidate", self.product)
        path = str(self.folder / "candidate.json")
        self.assertEqual(self.call("check", "--candidate", "pr", path)[0], 0)
        self.command.assert_not_called()
        self.assertIn("duplicate candidate", self.call("check", "--candidate", "pr", path,
                                                       "--candidate", "pr", path)[2])
        self.assertIn("unknown candidate", self.call("check", "--candidate", "absent", path)[2])
        self.put("candidate", catalog("pr", node("pr/base")))
        self.assertIn("main/user requires missing SPEC", self.call("check", "--candidate", "pr", path)[2])
        self.put("candidate", catalog("runner", node("runner/base")))
        self.assertIn("repository", self.call("check", "--candidate", "pr", path)[2])

    def test_retired_id_uses_its_fixed_definition_outside_the_live_graph(self):
        prior = self.product
        self.product = catalog("pr", node("pr/watch"), node("pr/check"))
        self.product["deliveries"] = [
            dict(requirement="pr/base", tag="v2.0.0", state="ready", change="removed",
                 definition_commit=PIN, evidence=["https://example.org/retirement"]),
            dict(requirement="pr/base", tag="v1.0.0", state="ready", change="added",
                 evidence=["https://example.org/adoption"]),
        ]
        with patch.object(query.releases, "read_fixed_catalog", return_value=json.dumps(prior).encode()) as read:
            self.assertEqual(self.call("check")[0], 0)
            read.assert_called_with(PREFIX + "pr", PIN, None)
            code, listing, _ = self.call("list", "pr")
            self.assertEqual(code, 0)
            self.assertNotIn("pr/base", listing)
            self.assertEqual(self.call("--checkouts", str(self.folder), "list", "pr")[0], 0)
            read.assert_called_with(PREFIX + "pr", PIN, self.folder / "pr")
            self.product["requirements"][0]["requires"] = ["pr/base"]
            self.assertIn("pr/watch requires missing SPEC pr/base", self.call("check")[2])
            self.product["deliveries"][0]["requirement"] = "pr/bsae"
            self.assertIn("pr/bsae", self.call("check")[2])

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
        with patch.object(subprocess, "run", return_value=result):
            with self.assertRaisesRegex(ValueError, "missing fixed commit"):
                query.Catalogs(self.folder, self.folder)[PREFIX + "pr"]

    def test_duplicate_json_key_and_wrong_schema(self):
        (self.folder / "sources.json").write_text('{"schema":1,"repositories":{},"repositories":{}}')
        self.assertIn("duplicate", self.call("check")[2])
        self.put("sources", {"schema": True, "repositories": {}})
        self.assertIn("schema", self.call("check")[2])


if __name__ == "__main__":
    unittest.main()
