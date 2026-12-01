import base64
import hashlib
import json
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
        self.snapshots.assert_called_once_with(REPO, [])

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
