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
        self.enter_patch("matching_previews", return_value={preview})
        self.gh.side_effect = lambda path, optional=False: release(path.rsplit("/", 1)[1])
        self.at.return_value = catalog()
        report = releases.version_report(catalog(), ID)
        self.assertEqual([v["publication"] for v in report["versions"]], ["stable", "preview"])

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
