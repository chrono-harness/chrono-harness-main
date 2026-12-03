import base64
from contextlib import redirect_stderr, redirect_stdout
import ctypes
import hashlib
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

try:
    from . import releases
except ImportError:
    import releases


REPO = "chrono-harness/chrono-harness-pr"
ID = "pr/run-watch"
SHA = "1" * 40
TAG = "v0.1.22"


def catalog(state="ready", tag=TAG):
    row = dict(requirement=ID, tag=tag, state=state, change="fixed",
               evidence=["https://github.com/chrono-harness/chrono-harness-pr/pull/111"])
    if state == "historical":
        row["source_commit"] = SHA
    requirement = dict(id=ID, title="Read a run", text="Return original jobs.", requires=[])
    return dict(schema=1, repository=REPO, requirements=[requirement], deliveries=[row])


def release(tag=TAG):
    return dict(tag_name=tag, html_url=f"https://github.com/{REPO}/releases/tag/{tag}",
                draft=False, prerelease="-" in tag, published_at="2026-11-29T18:19:54Z",
                target_commitish=SHA)


REPLAY_REPO = "chrono-harness/chrono-harness-main"
REPLAY_TAG = "v1.2.0"
REPLAY_COMMIT = "47ef0f9466fc32464520920180ea1386375d510b"
REPLAY_TREE = "7e65a2985e6a177a0a9c622f1f52aff597dbe156"
REPLAY_BLOB = "d5ba99d9f56a9ee5c3f60b94e553abee8cee1800"
REPLAY_STDOUT = "4eb22371678051ae79510d9337f7bbb16f03fc717bf1c900c465cb8b15a862f7"
DESTINATION_SYMBOL = "tag_catalog_destination"


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def replay_release(spec_dir, state, catalog_bytes):
    """Replay the regular CLI with fixed GitHub replies and genuine ctypes calls."""
    import query

    ref = f"refs/tags/{REPLAY_TAG}"
    responses = {
        f"/releases/tags/{REPLAY_TAG}": dict(tag_name=REPLAY_TAG, target_commitish=REPLAY_COMMIT,
                                            html_url=f"https://github.com/{REPLAY_REPO}/releases/tag/{REPLAY_TAG}",
                                            published_at="2026-12-01T18:01:11Z", draft=False, prerelease=False),
        f"/git/ref/tags/{REPLAY_TAG}": dict(ref=ref, object=dict(type="commit", sha=REPLAY_COMMIT)),
        f"/git/trees/{REPLAY_COMMIT}": dict(truncated=False, tree=[dict(path="spec", type="tree", sha=REPLAY_TREE)]),
        f"/git/trees/{REPLAY_TREE}": dict(truncated=False, tree=[dict(path="catalog.json", type="blob",
                                                                    mode="100644", sha=REPLAY_BLOB)]),
        f"/git/blobs/{REPLAY_BLOB}": dict(encoding="base64", content=base64.b64encode(catalog_bytes).decode()),
    }
    replies = {f"repos/{REPLAY_REPO}{path}": body for path, body in responses.items()}
    requested = []

    def gh(argv, *, text, capture_output):
        releases.require(text and capture_output and argv[:4] == ["gh", "api", "--hostname", "github.com"],
                         f"unexpected GitHub command {argv!r}")
        requested.append(argv[4])
        return subprocess.CompletedProcess(argv, 0, json.dumps(replies[argv[4]]), "")

    calls = []
    lookup = ctypes.CDLL.__getitem__

    def observe(library, symbol):
        function = lookup(library, symbol)
        if symbol == DESTINATION_SYMBOL:
            def after(value, function, args):
                product = Path(library._name).read_bytes()
                calls.append({"symbol": symbol, "arg": args[0], "result": value,
                              "artifact_sha256": sha256(product)})
                return value
            function.errcheck = after
        return function

    stdout, stderr = io.StringIO(), io.StringIO()
    with patch.object(subprocess, "run", side_effect=gh), patch.object(ctypes.CDLL, "__getitem__", observe), \
            redirect_stdout(stdout), redirect_stderr(stderr):
        status = query.main(["release", "main", REPLAY_TAG], folder=spec_dir)
    expected_requests = list(replies) if status == 0 else []
    releases.require(requested == expected_requests, "release fixture read unexpected GitHub inputs")
    stdout_bytes = stdout.getvalue().encode("utf-8")
    state.with_suffix(".stdout").write_bytes(stdout_bytes)
    state.with_suffix(".stderr").write_text(stderr.getvalue(), encoding="utf-8")
    result = {"exit": status, "calls": calls, "stdout_bytes": len(stdout_bytes), "stdout_sha256": sha256(stdout_bytes)}
    save_json(state.with_suffix(".json"), result)
    return result, stderr.getvalue()


TAG_CATALOG_REPLAY = 1
REVERSE_HISTORY_REPLAY = 2
WRONG_HISTORY_SOURCE_REPLAY = 3


def replay_expectation(oracle, case, status, returns):
    # Keep the original count so extra calls cannot disappear in the fixed ABI.
    sample = (returns + [-1, -1, -1])[:3]
    return oracle(case, status, len(returns), *sample)


def observe_release_history(spec_dir, artifact_sha256, oracle):
    """Exercise both public query directions with fixed GitHub replies."""
    import query

    feature = "main/spec-tracking"
    other = "v9.0.0"
    different_commit = "2" * 40
    path = spec_dir / "catalog.json"
    original = path.read_bytes()
    catalog_doc = json.loads(original)
    row = next(row for row in catalog_doc["deliveries"]
               if row["requirement"] == feature and row["tag"] == REPLAY_TAG)
    historical = dict(row, state="historical", source_commit=REPLAY_COMMIT)
    catalog_doc["deliveries"] = [historical]

    def publication(tag):
        return dict(tag_name=tag, draft=False, prerelease=False, target_commitish="dev",
                    published_at="2026-12-01T18:01:11Z",
                    html_url=f"https://github.com/{REPLAY_REPO}/releases/tag/{tag}")

    def gh(argv, *, text, capture_output):
        assert argv[:4] == ["gh", "api", "--hostname", "github.com"] and text and capture_output
        route = argv[4]
        if route == "--paginate" and argv[5] == f"repos/{REPLAY_REPO}/releases?per_page=100":
            output = "\n".join(json.dumps(publication(tag)) for tag in (REPLAY_TAG, other))
        elif route == "graphql":
            expression = argv[6]
            if f"refs/tags/{REPLAY_TAG}^{{commit}}" in expression and f"refs/tags/{other}^{{commit}}" in expression:
                objects = {q: {"__typename": "Commit", "oid": REPLAY_COMMIT} for q in ("q0", "q1")}
            elif f"{REPLAY_COMMIT}:spec" in expression:
                objects = {"q0": None}
            else:
                raise AssertionError(expression)
            output = json.dumps({"data": {"repository": objects}})
        else:
            replies = {
                f"repos/{REPLAY_REPO}/releases/tags/{REPLAY_TAG}": publication(REPLAY_TAG),
                f"repos/{REPLAY_REPO}/git/ref/tags/{REPLAY_TAG}": {
                    "ref": f"refs/tags/{REPLAY_TAG}", "object": {"type": "commit", "sha": different_commit}},
                f"repos/{REPLAY_REPO}/git/trees/{different_commit}": {"truncated": False, "tree": []},
            }
            output = json.dumps(replies[route])
        return subprocess.CompletedProcess(argv, 0, output, "")

    calls = []
    lookup = ctypes.CDLL.__getitem__

    def observe(library, symbol):
        fn = lookup(library, symbol)
        if symbol in ("spec_historical_source", "spec_version_destination"):
            def returned(result, _function, args):
                calls.append([symbol, list(args), result, sha256(Path(library._name).read_bytes())])
                return result
            fn.errcheck = returned
        return fn

    checks = unittest.TestCase()
    try:
        save_json(path, catalog_doc)
        with patch.object(subprocess, "run", side_effect=gh), patch.object(ctypes.CDLL, "__getitem__", observe):
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                reverse_status = query.main(["versions", feature], folder=spec_dir)
            checks.assertEqual(reverse_status, 0, stderr.getvalue())
            reverse_end = len(calls)
            reverse_returns = [call[2] for call in calls]
            checks.assertEqual(replay_expectation(oracle, REVERSE_HISTORY_REPLAY, reverse_status, reverse_returns), 1)
            report = json.loads(stdout.getvalue())
            checks.assertEqual(report["releases_without_catalog"], 2)
            checks.assertEqual(report["unverified_releases"], [])
            checks.assertEqual([item["tag"] for item in report["versions"]], [REPLAY_TAG])
            checks.assertEqual(report["versions"][0]["changes"], [historical])
            checks.assertEqual(report["versions"][0]["coverage"], "historical-records")
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                direct_status = query.main(["release", "main", REPLAY_TAG], folder=spec_dir)
            direct_returns = [call[2] for call in calls[reverse_end:]]
            checks.assertEqual(replay_expectation(oracle, WRONG_HISTORY_SOURCE_REPLAY, direct_status, direct_returns), 1)
            checks.assertEqual(direct_status, 2)
            checks.assertEqual(stdout.getvalue(), "")
            checks.assertIn("historical commit differs from tag", stderr.getvalue())
    finally:
        path.write_bytes(original)

    expected = [
        ["spec_historical_source", [1, 1], 1, artifact_sha256],
        ["spec_version_destination", [0, 1, 0, 1], 1, artifact_sha256],
        ["spec_version_destination", [0, 0, 0, 0], 0, artifact_sha256],
        ["spec_historical_source", [1, 0], 2, artifact_sha256],
    ]
    checks.assertEqual(calls, expected)
    return calls


def observe_release(state, catalog_bytes, spec_dir, proof, library_path):
    """Exercise the ordinary CLI discovery against the admitted compiler original."""
    installed = spec_dir.parent / releases.DESTINATION_INSTALLATION
    receipt = installed / "producer.json"
    match = {"symbol": DESTINATION_SYMBOL, "arg": 1, "result": 1, "artifact_sha256": proof["artifact_sha256"]}
    expected = {"exit": 0, "calls": [match], "stdout_bytes": 631, "stdout_sha256": REPLAY_STDOUT}

    compiler_product = ctypes.CDLL(str(library_path))
    oracle = compiler_product.spec_test_release_replay
    oracle.argtypes = [ctypes.c_uint8, ctypes.c_int32, ctypes.c_size_t, *([ctypes.c_int16] * 3)]
    oracle.restype = ctypes.c_uint8

    def require_observation(result, error):
        returns = [call["result"] for call in result["calls"]]
        accepted = replay_expectation(oracle, TAG_CATALOG_REPLAY, result["exit"], returns)
        releases.require(accepted == 1 and result == expected and not error,
                         "the fixed release did not observe the verified native return")
        return accepted

    bare, error = replay_release(spec_dir, state / "bare", catalog_bytes)
    releases.require(bare == dict(expected, calls=[]) and not error, "bare CLI differs from the fixed release")

    installed.mkdir(parents=True)
    save_json(receipt, proof)
    positive, error = replay_release(spec_dir, state / "positive", catalog_bytes)
    tag_accepted = require_observation(positive, error)

    # Return identical release bytes through the old path and require the observer to reject them.
    with patch.object(releases, "destination_installation", return_value=None):
        bypassed, error = replay_release(spec_dir, state / "bypassed", catalog_bytes)
    releases.require(bypassed == dict(expected, calls=[]) and not error, "bypass control changed the CLI result")
    bypass_accepted = replay_expectation(oracle, TAG_CATALOG_REPLAY, bypassed["exit"],
                                         [call["result"] for call in bypassed["calls"]])
    releases.require(bypass_accepted == 0, "the native replay expectation accepted the skipped call")
    with unittest.TestCase().assertRaisesRegex(ValueError, "did not observe"):
        require_observation(bypassed, error)

    wrong = dict(proof, library=base64.b64encode(b"wrong library").decode())
    for case, changed, diagnostic in (
        ("wrong-library", wrong, "unexpected release destination library"),
        ("missing-library", {k: v for k, v in proof.items() if k != "library"}, "missing release destination library"),
        ("stale-receipt", dict(proof, sources={}), "stale release destination producer or caller"),
        ("stale-registration", dict(proof, inputs={}), "stale release destination registration"),
    ):
        save_json(receipt, changed)
        rejected, error = replay_release(spec_dir, state / case, catalog_bytes)
        releases.require(rejected["exit"] == 2 and not rejected["calls"] and not rejected["stdout_bytes"]
                         and diagnostic in error, f"{case} was not rejected before invocation")
    receipt.unlink()
    rejected, error = replay_release(spec_dir, state / "missing-receipt", catalog_bytes)
    releases.require(rejected["exit"] == 2 and not rejected["calls"] and not rejected["stdout_bytes"]
                     and "producer.json" in error, "missing installed receipt was not rejected")

    installed.rmdir()
    binding = spec_dir.parent / ".chrono-harness/bin/chrono-harness"
    binding.parent.mkdir()
    binding.symlink_to("registered-runner")
    rejected, error = replay_release(spec_dir, state / "missing-installation", catalog_bytes)
    releases.require(rejected["exit"] == 2 and not rejected["calls"] and not rejected["stdout_bytes"]
                     and "producer.json" in error, "registered host silently lost its installation")
    installed.mkdir()
    save_json(receipt, proof)
    for name in ("release_destination.rs", "prepare_release.py", "releases.py"):
        path = spec_dir / name
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        rejected, error = replay_release(spec_dir, state / f"stale-{path.stem}", catalog_bytes)
        path.write_bytes(original)
        releases.require(rejected["exit"] == 2 and not rejected["calls"] and not rejected["stdout_bytes"]
                         and "stale release destination producer or caller" in error, f"changed {name} was not rejected")

    adapter = spec_dir / "catalog.py"
    original = adapter.read_bytes()
    replacement = original.replace(b"SPEC protocol", b"SPEC catalog ", 1)
    releases.require(replacement != original and len(replacement) == len(original), "missing catalog adapter fixture")
    adapter.write_bytes(replacement)
    save_json(receipt, dict(proof, sources=dict(proof["sources"], **{"catalog.py": sha256(replacement)})))
    rejected, error = replay_release(spec_dir, state / "changed-compiled-adapter", catalog_bytes)
    releases.require(rejected["exit"] == 2 and not rejected["calls"] and not rejected["stdout_bytes"]
                     and "differs from the compiler input" in error, "changed compiled adapter was accepted")
    adapter.write_bytes(original)
    save_json(receipt, proof)

    releases.require(sha256(library_path.read_bytes()) == proof["artifact_sha256"], "classifier bytes changed after replay")
    function = compiler_product.tag_catalog_destination
    function.argtypes = [ctypes.c_uint8]
    function.restype = ctypes.c_uint8
    values = bytes(function(value) for value in range(256))
    (state / "abi-returns.bin").write_bytes(values)
    releases.require(values == bytes(value if value in (1, 2) else 0 for value in range(256)), "ABI classifier mismatch")
    return {"candidate": proof["candidate"], "operation": "observe.spec-release-destination",
            "producer_sha256": sha256(receipt.read_bytes()),
            "release_invocation_sha256": sha256((state / "positive.json").read_bytes()),
            "abi_returns_sha256": sha256(values), "abi_inputs": len(values),
            "calls": positive["calls"], "stdout_bytes": positive["stdout_bytes"],
            "tag_accepted": tag_accepted, "bypass_accepted": bypass_accepted,
            "history_calls": observe_release_history(spec_dir, proof["artifact_sha256"], oracle)}


class ReleaseQueryTests(unittest.TestCase):
    def setUp(self):
        self.gh = self.enter_patch("api")
        self.tag = self.enter_patch("tag_commit", return_value=SHA)
        self.at = self.enter_patch("catalog_at", return_value=None)
        self.gh.return_value = release()
        self.listed = self.enter_patch("list_releases", return_value={TAG: release()})
        self.snapshots = self.enter_patch("published_snapshots", return_value={TAG: (SHA, None)})

    def enter_patch(self, name, **kwargs):
        handle = patch.object(releases, name, **kwargs)
        self.addCleanup(handle.stop)
        return handle.start()

    def test_historical_both_directions_bind_source(self):
        doc = catalog("historical")
        direct = releases.release_report(doc, TAG)
        reverse = releases.version_report(doc, ID)["versions"]
        self.assertEqual(reverse, [direct])
        self.assertEqual(direct["commit"], SHA)
        self.assertEqual(direct["publication"], "stable")
        self.assertEqual(direct["changes"], doc["deliveries"])
        self.tag.return_value = "2" * 40
        self.gh.return_value["target_commitish"] = "dev"
        with self.assertRaisesRegex(ValueError, "historical commit"):
            releases.release_report(doc, TAG)

    def test_native_snapshots_select_ready_only(self):
        doc = catalog("ready")
        self.at.return_value = catalog("planned")
        result = releases.release_report(doc, TAG)
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["plans"], self.at.return_value["deliveries"])
        self.at.return_value = catalog("ready")
        self.assertEqual(releases.release_report(doc, TAG)["changes"], self.at.return_value["deliveries"])
        self.at.return_value = None
        result = releases.release_report(doc, TAG)
        self.assertEqual(result["coverage"], "unknown")
        self.assertEqual(result["changes"], [])

    def test_preview_requires_its_own_catalog(self):
        preview = TAG + "-alpha.179"
        doc = catalog("ready")
        self.at.return_value = doc
        self.gh.return_value = release(preview)
        result = releases.release_report(doc, preview)
        self.assertEqual(result["publication"], "preview")
        self.assertEqual(result["changes"], doc["deliveries"])
        self.at.return_value = catalog("planned")
        self.assertEqual(releases.release_report(doc, preview)["changes"], [])
        self.gh.return_value["prerelease"] = False
        with self.assertRaisesRegex(ValueError, "prerelease"):
            releases.release_report(doc, preview)

    def test_explicit_preview_plan_shadows_stable_ready(self):
        preview = TAG + "-alpha.179"
        doc = catalog("ready")
        doc["deliveries"].extend(catalog("planned", preview)["deliveries"])
        self.at.return_value = doc
        self.gh.return_value = release(preview)
        report = releases.release_report(doc, preview)
        self.assertEqual(report["changes"], [])
        self.assertEqual(report["plans"], [doc["deliveries"][1]])

    def test_reverse_query_keeps_only_released_preview_coverage(self):
        preview = TAG + "-alpha.179"
        self.listed.return_value = {tag: release(tag) for tag in (TAG, preview)}
        self.snapshots.return_value = {tag: (SHA, catalog()) for tag in (TAG, preview)}
        report = releases.version_report(catalog(), ID)
        self.assertEqual([v["publication"] for v in report["versions"]], ["stable", "preview"])

    def test_reverse_discovers_feature_present_only_in_later_published_tag(self):
        new = "v1.2.3"
        pinned = catalog()
        pinned.update(requirements=[], deliveries=[])
        self.listed.return_value[new] = release(new)
        self.snapshots.return_value[new] = (SHA, catalog(tag=new))
        report = releases.version_report(pinned, ID)
        self.assertEqual(report["releases_without_catalog"], 1)
        self.assertEqual(report["declarations"], [])
        [found] = report["versions"]
        self.at.return_value = catalog(tag=new)
        self.gh.return_value = release(new)
        self.assertEqual(found, releases.release_report(pinned, new))

    def test_reverse_finds_removed_id_when_no_published_tag_contains_its_live_definition(self):
        current = catalog()
        current.update(schema=2, requirements=[])
        current["deliveries"][0].update(change="removed", definition_commit=SHA)
        self.snapshots.return_value = {TAG: (SHA, current)}
        with patch.object(releases, "read_fixed_catalog", return_value=json.dumps(catalog()).encode()):
            report = releases.version_report(current, ID)
        self.assertEqual(report["versions"][0]["changes"], current["deliveries"])

    def test_plans_and_drafts_survive_absence_of_published_snapshots(self):
        missing = "v1.2.0"
        pinned = catalog("planned")
        pinned["deliveries"].extend(catalog("planned", missing)["deliveries"])
        self.listed.return_value = {TAG: dict(release(), draft=True)}
        self.snapshots.return_value = {}
        result = releases.version_report(pinned, ID)
        self.assertEqual([(x["tag"], x["publication"]) for x in result["versions"]],
                         [(TAG, "draft"), (missing, "unknown")])
        self.snapshots.assert_called_once_with(REPO, [], releases.DEFAULT_POLICY)

    def test_draft_missing_and_mismatched_release(self):
        doc = catalog()
        self.gh.return_value = None
        result = releases.release_report(doc, TAG)
        self.assertEqual((result["publication"], result["changes"]), ("unknown", []))
        self.gh.return_value = dict(release(), draft=True)
        self.assertEqual(releases.release_report(doc, TAG)["publication"], "draft")
        self.gh.return_value = dict(release(), target_commitish="2" * 40)
        with self.assertRaisesRegex(ValueError, "differs from tag"):
            releases.release_report(doc, TAG)

    def test_registration_rejects_invalid_rows(self):
        for field, value in [("tag", ">=1.0.0"), ("tag", "v0.1.22-alpha.01"), ("source_commit", "dev"),
                             ("requirement", "other/feature"), ("change", "maybe"), ("evidence", [])]:
            doc = catalog("historical")
            doc["deliveries"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                releases.validate_deliveries(doc)
        doc = catalog("ready")
        doc["deliveries"] *= 2
        with self.assertRaisesRegex(ValueError, "duplicate"):
            releases.validate_deliveries(doc)


class GithubInputTests(unittest.TestCase):
    @patch.object(subprocess, "run")
    def test_batches_tag_sources_and_reads_shared_catalog_once(self, gh):
        published_doc = catalog()
        raw = json.dumps(published_doc)
        oid = hashlib.sha1(f"blob {len(raw)}\0{raw}".encode()).hexdigest()
        responses = [
            {"q0": {"__typename": "Commit", "oid": SHA}, "q1": {"__typename": "Commit", "oid": SHA}},
            {"q0": {"__typename": "Tree", "entries": [{"name":"catalog.json", "mode":0o100644, "oid":oid}]}},
            {"q0": {"__typename":"Blob", "oid":oid, "isTruncated":False, "text":raw}},
        ]
        gh.side_effect = [subprocess.CompletedProcess([], 0, json.dumps({"data": {"repository": r}}), "")
                          for r in responses]
        preview = TAG + "-alpha.1"
        self.assertEqual(releases.published_snapshots(REPO, [TAG, preview]),
                         {tag: (SHA, published_doc) for tag in (TAG, preview)})
        calls = [item.args[0] for item in gh.call_args_list]
        self.assertEqual(len(calls), 3)
        self.assertIn("refs/tags/"+preview+"^{commit}", calls[0][6])
        self.assertIn(SHA+":spec", calls[1][6])
        self.assertIn(oid, calls[2][6])

    @patch.object(releases, "git_objects")
    @patch.object(releases, "list_releases")
    def test_reverse_reports_each_invalid_catalog_and_keeps_valid_changes(self, listed, objects):
        new_tag = "v0.1.23"
        new_sha = "2" * 40
        preview = TAG + "-alpha.1"
        tags = {TAG: SHA, preview: SHA, new_tag: new_sha}
        listed.return_value = {tag: dict(release(tag), target_commitish=sha) for tag, sha in tags.items()}
        invalid = catalog()
        invalid["schema"] = 2  # The published v2 row mistakenly uses the v1 text field.
        docs = {SHA: invalid, new_sha: catalog(tag=new_tag)}
        blobs, trees = {}, {}
        for sha, doc in docs.items():
            raw = json.dumps(doc)
            oid = hashlib.sha1(f"blob {len(raw)}\0{raw}".encode()).hexdigest()
            blobs[oid] = {"__typename": "Blob", "oid": oid, "isTruncated": False, "text": raw}
            trees[sha + ":spec"] = {"__typename": "Tree", "entries": [
                {"name": "catalog.json", "mode": 0o100644, "oid": oid}]}
        refs = {f"refs/tags/{tag}^{{commit}}": {"__typename": "Commit", "oid": sha} for tag, sha in tags.items()}
        objects.side_effect = lambda repo, exprs, fields: {expr: (refs | trees | blobs)[expr] for expr in exprs}
        current = catalog("historical")
        result = releases.version_report(current, ID)
        self.assertEqual(result["declarations"], current["deliveries"])
        self.assertEqual([r["tag"] for r in result["versions"]], [new_tag])
        self.assertEqual(result["versions"][0]["changes"], docs[new_sha]["deliveries"])
        errors = result["unverified_releases"]
        self.assertEqual([(row["tag"], row["commit"]) for row in errors], [(TAG, SHA), (preview, SHA)])
        for row in errors:
            self.assertIn("unknown fields ['text']", row["error"])
        self.assertEqual(result["releases_without_catalog"], 0)
        listed.return_value[TAG]["target_commitish"] = new_sha
        with self.assertRaisesRegex(ValueError, "differs from tag"):
            releases.version_report(current, ID)
        listed.return_value[TAG]["target_commitish"] = SHA
        next(iter(blobs.values()))["text"] = "{}"
        with self.assertRaisesRegex(ValueError, "catalog blob identity mismatch"):
            releases.version_report(current, ID)

    @patch.object(subprocess, "run")
    def test_failed_page_is_not_empty_coverage(self, gh):
        gh.return_value = subprocess.CompletedProcess([], 1, "", "HTTP 503")
        with self.assertRaisesRegex(ValueError, "503"):
            releases.list_releases(REPO)
        self.assertIn("--paginate", gh.call_args.args[0])
        gh.return_value = subprocess.CompletedProcess([], 0,
            json.dumps({"data": {"repository": {"q0":None}}, "errors":[{"message":"denied"}]}), "")
        with self.assertRaisesRegex(ValueError, "denied"):
            releases.published_snapshots(REPO, [TAG])

    @patch.object(releases, "api")
    def test_annotated_tag_peels_to_expected_commit(self, api):
        annotated = "a" * 40
        api.side_effect = [{"ref": "refs/tags/" + TAG, "object": {"type":"tag","sha":annotated}},
                           {"sha": annotated, "object": {"type":"commit","sha":SHA}}]
        self.assertEqual(releases.tag_commit(REPO, TAG), SHA)

    @patch.object(subprocess, "run")
    def test_mismatched_ref_and_private_error(self, gh):
        path = f"repos/{REPO}/git/ref/tags/{TAG}"
        gh.return_value = subprocess.CompletedProcess([], 0, '{"ref":"refs/tags/v0.1.21"}', "")
        with self.assertRaisesRegex(ValueError, "expected refs/tags/"):
            releases.tag_commit(REPO, TAG)
        gh.assert_called_once_with(["gh", "api", "--hostname", "github.com", path], capture_output=True, text=True)
        gh.return_value = subprocess.CompletedProcess([], 1, "", "gh: denied (HTTP 403)")
        with self.assertRaisesRegex(ValueError, "403"):
            releases.api(path, optional=True)

    def blob_responses(self, raw):
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        return [
            {"truncated": False, "tree": [{"type": "tree", "path": "spec", "sha": "2"*40}]},
            {"truncated": False, "tree": [{"type": "blob", "path": "catalog.json", "mode": "100644", "sha": blob}]},
            {"encoding": "base64", "content": base64.b64encode(raw).decode()},
        ]

    @patch.object(releases, "api")
    def test_reads_verified_catalog_from_commit(self, api):
        doc = catalog()
        api.side_effect = self.blob_responses(json.dumps(doc).encode())
        self.assertEqual(releases.catalog_at(REPO, SHA), doc)
        self.assertEqual(api.call_args_list[0].args, (f"repos/{REPO}/git/trees/{SHA}",))

    @patch.object(releases, "api")
    def test_reads_capability_protocol_at_published_commit(self, api):
        doc = catalog()
        doc["schema"] = 2
        row = doc["requirements"][0]
        row["behavior"] = row.pop("text")
        row["acceptance"] = ["Return the jobs of the requested run"]
        api.side_effect = self.blob_responses(json.dumps(doc).encode())
        self.assertEqual(releases.catalog_at(REPO, SHA), doc)
        del row["acceptance"]
        api.side_effect = self.blob_responses(json.dumps(doc).encode())
        with self.assertRaisesRegex(ValueError, "acceptance"):
            releases.catalog_at(REPO, SHA)

    @patch.object(releases, "api")
    def test_tag_catalog_uses_graph_validation(self, api):
        wrong_owner = catalog()
        wrong_owner["requirements"][0]["id"] = "ci/read"
        duplicate = catalog()
        duplicate["requirements"] *= 2
        for raw, message in [(b'[]', "schema"), (b'{"schema":1,"schema":1}', "duplicate JSON key"),
                             (json.dumps(wrong_owner).encode(), "wrong owner"),
                             (json.dumps(duplicate).encode(), "duplicate SPEC ID")]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                api.side_effect = self.blob_responses(raw)
                releases.catalog_at(REPO, SHA)

    @patch.object(releases, "api")
    def test_malformed_tag_ref(self, api):
        for obj in (None, {"type": "commit", "sha": 9}, {"type": "tree", "sha": SHA}):
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                api.return_value = {"ref": "refs/tags/" + TAG, "object": obj}
                releases.tag_commit(REPO, TAG)


if __name__ == "__main__":
    unittest.main()
