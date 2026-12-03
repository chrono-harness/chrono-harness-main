"""Query product deliveries against published tags and their fixed Git contents."""

import base64
import ctypes
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, unquote, urlsplit

if __package__:
    from .catalog import CatalogPolicy, CatalogReadError, DEFAULT_POLICY, index_requirements, parse_document, read_fixed_catalog
else:
    from catalog import CatalogPolicy, CatalogReadError, DEFAULT_POLICY, index_requirements, parse_document, read_fixed_catalog


NUM = r"(?:0|[1-9][0-9]*)"
PRE = rf"(?:{NUM}|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
TAG = re.compile(rf"v{NUM}\.{NUM}\.{NUM}(?:-(?P<pre>{PRE}(?:\.{PRE})*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
OID = re.compile(r"[0-9a-f]{40}")
CHANGES = {"added", "changed", "fixed", "removed"}
DESTINATION_LIBRARY = "libspec_release.so"
DESTINATION_OPERATION = "verify.spec-release-destination"
DESTINATION_INSTALLATION = Path(".chrono-harness/state/spec-release/installed")
DESTINATION_PROJECTS = ".chrono-harness/projects.json"
DESTINATION_RECORD_LIMIT = 8 * 1024 * 1024
COMPILED_ADAPTERS = ("catalog.py", "prepare_release.py", "query.py", "releases.py", "test_query.py", "test_releases.py")
RUNTIME_ADAPTERS = ("catalog.py", "query.py", "releases.py")
DESTINATION_SOURCES = ("release_destination.rs", "prepare_release.py", *RUNTIME_ADAPTERS)


def destination_sources(spec_dir, include_tests=False):
    return {name: hashlib.sha256((spec_dir / name).read_bytes()).hexdigest()
            for name in (("release_destination.rs", *COMPILED_ADAPTERS) if include_tests else DESTINATION_SOURCES)}


def destination_installation(spec_dir):
    installation = spec_dir.parent / DESTINATION_INSTALLATION
    try:
        installation.lstat()
    except FileNotFoundError:
        # A registered host already has a Runner binding. Loss of the complete
        # installation must fail the eligible query, just like a missing receipt.
        binding = spec_dir.parent / ".chrono-harness/bin/chrono-harness"
        if not os.path.lexists(binding):
            return None
    return installation


@contextmanager
def verified_library(spec_dir, installation):
    receipt_path = installation / "producer.json"
    with receipt_path.open("rb") as opened:
        raw = opened.read(DESTINATION_RECORD_LIMIT + 1)
    require(len(raw) <= DESTINATION_RECORD_LIMIT, "release destination receipt is too large")
    receipt = parse_document(raw, receipt_path)
    require(receipt.get("operation") == DESTINATION_OPERATION,
            "invalid release destination receipt")
    require(isinstance(receipt.get("sources"), dict) and
            all(receipt["sources"].get(name) == digest for name, digest in destination_sources(spec_dir).items()),
            "stale release destination producer or caller")
    projects = (spec_dir.parent / DESTINATION_PROJECTS).read_bytes()
    inputs = receipt.get("inputs")
    require(isinstance(inputs, dict) and inputs.get(DESTINATION_PROJECTS) == hashlib.sha256(projects).hexdigest(),
            "stale release destination registration")
    require(isinstance(receipt.get("library"), str), "missing release destination library")
    artifact = base64.b64decode(receipt["library"], validate=True)
    digest = hashlib.sha256(artifact).hexdigest()
    require(digest == receipt.get("artifact_sha256") and len(artifact) == receipt.get("artifact_length"),
            "unexpected release destination library")

    with artifact_library(artifact, digest) as library:
        check_adapter_sources(library, spec_dir, RUNTIME_ADAPTERS)
        yield library


def check_adapter_sources(library, directory, names):
    read_byte = library.spec_adapter_byte
    read_byte.argtypes = [ctypes.c_uint8, ctypes.c_size_t]
    read_byte.restype = ctypes.c_int16
    for name in names:
        kind = COMPILED_ADAPTERS.index(name)
        source = (directory / name).read_bytes()
        require(read_byte(kind, len(source)) == -1 and all(read_byte(kind, i) == b for i, b in enumerate(source)),
                f"installed {name} differs from the compiler input")


@contextmanager
def artifact_library(artifact, digest):
    from tempfile import TemporaryDirectory

    # Load a private read-only snapshot. The unique name avoids dlopen path reuse.
    # Keep a descriptor on the snapshot throughout the calls.
    with TemporaryDirectory(prefix="chrono-spec-release-") as directory:
        path = Path(directory) / DESTINATION_LIBRARY
        path.write_bytes(artifact)
        path.chmod(0o400)
        with path.open("rb") as opened:
            identity = os.fstat(opened.fileno())
            library = ctypes.CDLL(str(path))
            yield library
            require(os.path.samestat(identity, path.stat()) and hashlib.sha256(opened.read()).hexdigest() == digest,
                    "release destination library changed during invocation")


def byte_function(library, symbol, arity):
    try:
        function = getattr(library, symbol)
    except AttributeError as exc:
        raise ValueError(f"verified SPEC library is missing {symbol}") from exc
    function.argtypes = [ctypes.c_uint8] * arity
    function.restype = ctypes.c_uint8
    return function


def historical_source(historical, same_commit):
    if not historical:
        return 0
    return 1 if same_commit else 2


def version_destination(invalid, change, plan, declared):
    if invalid:
        return 2
    return int(change or plan or declared)


@dataclass(frozen=True)
class ReleasePolicy:
    catalog: CatalogPolicy = DEFAULT_POLICY
    tag_row: Callable = lambda state: state if state in (1, 2) else 0
    historical: Callable = historical_source
    version: Callable = version_destination


BARE_RELEASE = ReleasePolicy()


def classify_tag_catalog(declarations, decide):
    states = {"ready": 1, "planned": 2, "historical": 3}
    changes, plans = [], []
    for row in declarations:
        destination = decide(states[row["state"]])
        if destination == 1:
            changes.append(row)
        elif destination == 2:
            plans.append(row)
        else:
            require(destination == 0, f"invalid release destination {destination}")
    return changes, plans


def valid_tag(tag):
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        raise ValueError(f"expected an exact v-prefixed SemVer tag, got {tag!r}")
    return TAG.fullmatch(tag)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_deliveries(catalog, checkout=None, policy=DEFAULT_POLICY):
    repo = catalog["repository"]
    requirements = catalog["requirements"]
    require(isinstance(requirements, list), f"{repo}: expected requirements array")
    ids = set()
    for item in requirements:
        require(isinstance(item, dict) and isinstance(item.get("id"), str),
                f"{repo}: expected a requirement ID")
        require(item["id"] not in ids, f"{repo}: duplicate requirement {item['id']}")
        ids.add(item["id"])
    rows = catalog.get("deliveries")
    require(isinstance(rows, list), f"{repo}: deliveries must be an array")
    seen = set()
    definitions = {}
    for row in rows:
        fields = {"requirement", "tag", "state", "change", "evidence"}
        require(isinstance(row, dict), f"{repo}: expected a delivery object")
        historical = row.get("state") == "historical"
        if historical:
            fields.add("source_commit")
        if (catalog["schema"] == 2 and row.get("change") == "removed"
                and row.get("state") in ("ready", "historical") and "definition_commit" in row):
            fields.add("definition_commit")
        require(set(row) == fields, f"{repo}: unexpected or missing delivery fields: {set(row) ^ fields}")
        tag, feature, state = row["tag"], row["requirement"], row["state"]
        valid_tag(tag)
        require(isinstance(feature, str), f"{repo}: unknown requirement {feature!r}")
        require((tag, feature) not in seen, f"{repo}: duplicate delivery {feature}@{tag}")
        seen.add((tag, feature))
        require(state in ("planned", "ready", "historical"), f"{repo}: invalid state {state!r}")
        require(isinstance(row["change"], str) and row["change"] in CHANGES, f"{repo}: invalid change")
        evidence = row["evidence"]
        require(isinstance(evidence, list), f"{repo}: evidence must be a list")
        for url in evidence:
            require(isinstance(url, str) and urlsplit(url).scheme == "https" and urlsplit(url).hostname,
                    f"{repo}: expected HTTPS evidence URL")
        require(state == "planned" or evidence, f"{repo}: {state} delivery needs behavior evidence")
        if historical:
            require(isinstance(row["source_commit"], str) and OID.fullmatch(row["source_commit"]),
                    f"{repo}: historical delivery needs a full source commit")

        if "definition_commit" in row:
            sha = row["definition_commit"]
            require(isinstance(sha, str) and OID.fullmatch(sha),
                    f"{repo}: removal needs a full definition commit")
            if sha not in definitions:
                source = f"{repo}@{sha}:spec/catalog.json"
                document = parse_document(read_fixed_catalog(repo, sha, checkout), source, schemas=(1, 2), policy=policy)
                definitions[sha] = index_requirements(document, repo, policy)
            require(feature in definitions[sha], f"{repo}@{sha}: unknown removed requirement {feature!r}")
            ids.add(feature)

    for row in rows:
        feature = row["requirement"]
        require(feature in ids, f"{repo}: unknown requirement {feature!r}")


def api(path, optional=False):
    result = subprocess.run(["gh", "api", "--hostname", "github.com", path], text=True, capture_output=True)
    if result.returncode:
        if optional and "(HTTP 404)" in result.stderr:
            return None
        raise ValueError(f"gh api {path}: {result.stderr.strip()}")
    obj = json.loads(result.stdout)
    require(isinstance(obj, dict), f"gh api {path}: expected an object")
    return obj


def tag_commit(repo, tag):
    refname = f"refs/tags/{tag}"
    ref = api(f"repos/{repo}/git/ref/tags/{quote(tag, safe='')}")
    require(ref.get("ref") == refname, f"{repo}: expected {refname}")
    obj = ref.get("object")
    seen = set()
    while True:
        require(isinstance(obj, dict), f"{repo}: missing tag object for {tag}")
        oid = obj.get("sha")
        require(isinstance(oid, str) and OID.fullmatch(oid), f"{repo}: invalid Git object ID for {tag}")
        if obj.get("type") == "commit":
            return oid
        require(obj.get("type") == "tag" and oid not in seen, f"{repo}: invalid annotated tag")
        seen.add(oid)
        annotated = api(f"repos/{repo}/git/tags/{oid}")
        require(annotated["sha"] == oid, f"{repo}: annotated tag identity mismatch")
        obj = annotated.get("object")


def catalog_at(repo, commit, policy=DEFAULT_POLICY):
    # A successful complete directory listing distinguishes absent data from denied access.
    tree = api(f"repos/{repo}/git/trees/{commit}")
    for name, kind in (("spec", "tree"), ("catalog.json", "blob")):
        require(tree.get("truncated") is False, f"{repo}: incomplete Git tree")
        require(isinstance(tree.get("tree"), list) and all(isinstance(row, dict) for row in tree["tree"]),
                f"{repo}: malformed Git tree")
        entries = [row for row in tree["tree"] if row["path"] == name]
        if not entries:
            return None
        require(len(entries) == 1 and entries[0]["type"] == kind, f"{repo}: unexpected {name} object")
        entry = entries[0]
        require(isinstance(entry.get("sha"), str) and OID.fullmatch(entry["sha"]), f"{repo}: invalid {name} identity")
        if kind == "tree":
            tree = api(f"repos/{repo}/git/trees/{entry['sha']}")
    require(entry["mode"] == "100644", f"{repo}: expected a regular catalog file")
    return decode_catalog(repo, entry["sha"], blob_bytes(repo, entry["sha"]), policy)


def blob_bytes(repo, oid):
    obj = api(f"repos/{repo}/git/blobs/{oid}")
    require(obj["encoding"] == "base64", f"{repo}: invalid catalog blob encoding")
    require(isinstance(obj.get("content"), str), f"{repo}: invalid catalog blob contents")
    return base64.b64decode("".join(obj["content"].split()), validate=True)


class InvalidCatalog(ValueError):
    """The verified blob contains a document that fails the catalog protocol."""


def decode_catalog(repo, expected, raw, policy=DEFAULT_POLICY):
    oid = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(oid == expected, f"{repo}: catalog blob identity mismatch")
    try:
        catalog = parse_document(raw, f"{repo}:spec/catalog.json (blob {expected})", schemas=(1, 2), policy=policy)
        index_requirements(catalog, repo, policy)
        validate_deliveries(catalog, policy=policy)
    except CatalogReadError:
        raise
    except ValueError as exc:
        raise InvalidCatalog(str(exc)) from exc
    return catalog


def declarations_for(catalog, tag):
    declared = {}
    if valid_tag(tag)["pre"]:
        # A preview-specific decision supersedes the plan for its stable target.
        for row in catalog["deliveries"]:
            if row["tag"] == tag.partition("-")[0] and row["state"] != "historical":
                declared[row["requirement"]] = row
    for row in catalog["deliveries"]:
        if row["tag"] == tag:
            declared[row["requirement"]] = row
    return list(declared.values())


def release_report(current, tag, checkout=None, policy=BARE_RELEASE):
    valid_tag(tag)
    validate_deliveries(current, checkout, policy.catalog)
    repo = current["repository"]
    release = api(f"repos/{repo}/releases/tags/{quote(tag, safe='')}", optional=True)
    if release is None or release.get("draft") is True:
        return evaluate_release(current, tag, release, None, None, policy)
    commit = tag_commit(repo, tag)
    return evaluate_release(current, tag, release, commit, catalog_at(repo, commit, policy.catalog), policy)


def evaluate_release(current, tag, release, commit, snapshot, policy=BARE_RELEASE):
    parsed = valid_tag(tag)
    repo = current["repository"]
    target = declarations_for(current, tag)
    report = {"repository": repo, "tag": tag, "changes": []}
    if release is None or release.get("draft") is True:
        report.update(publication="unknown" if release is None else "draft", declarations=target)
        return report

    url = release["html_url"]
    require(release["tag_name"] == tag and isinstance(url, str) and
            unquote(url) == f"https://github.com/{repo}/releases/tag/{tag}" and release["draft"] is False
            and bool(release["published_at"]), f"{repo}: unbound public Release for {tag}")
    preview = parsed["pre"] is not None
    require(release["prerelease"] is preview, f"{repo}: prerelease flag disagrees with {tag}")
    target_ref = release.get("target_commitish", "")
    require(isinstance(target_ref, str), f"{repo}: malformed release source for {tag}")
    if OID.fullmatch(target_ref):
        require(commit == target_ref, f"{repo}: Release source {target_ref} differs from tag {commit}")

    report.update(publication="preview" if preview else "stable", commit=commit, release=url)
    if isinstance(snapshot, InvalidCatalog):
        report.update(coverage="unknown", error=str(snapshot))
    elif snapshot is None:
        changes = []
        for row in target:
            outcome = policy.historical(row["state"] == "historical", row.get("source_commit") == commit)
            require(outcome != 2, f"{repo}: historical commit differs from tag {tag}")
            if outcome == 1:
                changes.append(row)
        report.update(coverage="historical-records" if changes else "unknown", changes=changes)
    else:
        declarations = declarations_for(snapshot, tag)
        changes, plans = classify_tag_catalog(declarations, policy.tag_row)
        report.update(coverage="tag-catalog", changes=changes, plans=plans)
    return report


def list_releases(repo):
    path = f"repos/{repo}/releases?per_page=100"
    fields = ".[] | {tag_name, draft, prerelease, published_at, html_url, target_commitish} | @json"
    result = subprocess.run(["gh", "api", "--hostname", "github.com", "--paginate", path, "--jq", fields],
                            text=True, capture_output=True)
    require(result.returncode == 0, f"gh api {path}: {result.stderr.strip()}")
    releases = {}
    for line in result.stdout.splitlines():
        release = json.loads(line)
        require(isinstance(release, dict) and isinstance(release.get("tag_name"), str)
                and type(release.get("draft")) is bool, f"{repo}: malformed release listing")
        tag = release["tag_name"]
        if TAG.fullmatch(tag):
            require(tag not in releases, f"{repo}: inconsistent duplicate Release {tag}")
            releases[tag] = release
    return releases


def git_objects(repo, expressions, fields):
    """Batch GitHub's repository.object lookups. Null is distinct from a query error."""
    owner, name = repo.split("/")
    values = {}
    expressions = list(dict.fromkeys(expressions))
    for start in range(0, len(expressions), 50):
        batch = expressions[start:start+50]
        selections = [f"q{i}:object(expression:{json.dumps(expr)}){{__typename oid {fields}}}"
                      for i, expr in enumerate(batch)]
        query = ('query($owner:String!,$name:String!){repository(owner:$owner,name:$name){'
                 + " ".join(selections) + "}}")
        response = subprocess.run(["gh", "api", "--hostname", "github.com", "graphql",
                                   "-f", "query="+query, "-f", "owner="+owner, "-f", "name="+name],
                                  text=True, capture_output=True)
        require(response.returncode == 0, f"{repo}: GitHub object query failed: {response.stderr.strip()}")
        doc = json.loads(response.stdout)
        require(not doc.get("errors"), f"{repo}: GitHub object query errors: {doc.get('errors')}")
        data = doc.get("data")
        require(isinstance(data, dict), f"{repo}: missing GitHub object response")
        objects = data.get("repository")
        require(isinstance(objects, dict), f"{repo}: repository object query unavailable")
        for i, expr in enumerate(batch):
            values[expr] = objects[f"q{i}"]
    return values


def published_snapshots(repo, tags, policy=DEFAULT_POLICY):
    refs = {tag: f"refs/tags/{tag}^{{commit}}" for tag in tags}
    objects = git_objects(repo, refs.values(), "")
    commits = {}
    for tag, ref in refs.items():
        obj = objects[ref]
        require(isinstance(obj, dict) and obj.get("__typename") == "Commit"
                and isinstance(obj.get("oid"), str) and OID.fullmatch(obj["oid"]),
                f"{repo}: {tag} does not resolve to a commit")
        commits[tag] = obj["oid"]

    directories = git_objects(repo, (f"{sha}:spec" for sha in commits.values()), "... on Tree{entries{name mode oid}}")
    blobs = {}
    for sha in set(commits.values()):
        tree = directories[f"{sha}:spec"]
        if tree is None:
            continue
        require(isinstance(tree, dict) and tree.get("__typename") == "Tree" and isinstance(tree.get("entries"), list),
                f"{repo}@{sha}: invalid spec directory")
        for entry in tree["entries"]:
            require(isinstance(entry, dict) and isinstance(entry.get("name"), str),
                    f"{repo}@{sha}: invalid spec directory entry")
            if entry["name"] == "catalog.json":
                require(entry["mode"] == 0o100644 and isinstance(entry.get("oid"), str) and OID.fullmatch(entry["oid"]),
                        f"{repo}@{sha}: expected a regular catalog file")
                blobs[sha] = entry["oid"]

    objects = git_objects(repo, blobs.values(), "... on Blob{isTruncated text}")
    catalogs = {}
    for oid, obj in objects.items():
        require(isinstance(obj, dict) and obj.get("__typename") == "Blob" and obj["oid"] == oid,
                f"{repo}: missing catalog blob {oid}")
        if obj["isTruncated"] is False and isinstance(obj["text"], str):
            raw = obj["text"].encode()
        else:
            raw = blob_bytes(repo, oid)
        try:
            catalogs[oid] = decode_catalog(repo, oid, raw, policy)
        except InvalidCatalog as exc:
            catalogs[oid] = exc
    return {tag: (sha, catalogs.get(blobs.get(sha))) for tag, sha in commits.items()}


def version_report(catalog, feature, checkout=None, policy=BARE_RELEASE):
    validate_deliveries(catalog, checkout, policy.catalog)
    repo = catalog["repository"]
    declarations = [row for row in catalog["deliveries"] if row["requirement"] == feature]
    targets = {row["tag"] for row in declarations}
    releases = list_releases(repo)
    snapshots = published_snapshots(repo, [tag for tag, release in releases.items() if not release["draft"]], policy.catalog)
    known = {row["id"] for row in catalog["requirements"]}
    known.update(row["requirement"] for row in catalog["deliveries"])
    versions = []
    unverified = []
    unindexed = 0
    for tag in sorted(releases.keys() | targets):
        commit, snapshot = snapshots.get(tag, (None, None))
        report = evaluate_release(catalog, tag, releases.get(tag), commit, snapshot, policy)
        invalid = "error" in report
        if not invalid and snapshot is not None:
            known.update(row["id"] for row in snapshot["requirements"])
            known.update(row["requirement"] for row in snapshot["deliveries"])
        elif not invalid and commit:
            unindexed += 1
        for key in ("changes", "plans", "declarations"):
            if key in report:
                report[key] = [row for row in report[key] if row["requirement"] == feature]
        destination = policy.version(invalid, bool(report["changes"]), bool(report.get("plans")), tag in targets)
        if destination == 2:
            unverified.append(report)
        elif destination == 1:
            versions.append(report)
    require(feature in known, f"unknown requirement in available catalogs: {feature}")
    return {"requirement": feature, "declarations": declarations, "versions": versions,
            "releases_without_catalog": unindexed, "unverified_releases": unverified}


def register_commands(subparsers):
    release = subparsers.add_parser("release", help="look up SPEC changes in one published product tag")
    release.add_argument("product", help="product short name, e.g. pr")
    release.add_argument("tag", help="exact v-prefixed SemVer tag")
    versions = subparsers.add_parser("versions", help="find releases recording changes to one requirement")
    versions.add_argument("requirement", help="repository-qualified requirement ID, e.g. pr/run-watch")


def dispatch(args, catalogs, library=None):
    short = args.product if args.command == "release" else args.requirement.partition("/")[0]
    repo = "chrono-harness/chrono-harness-" + short
    require(repo in catalogs, f"unknown product {short}")
    policy = BARE_RELEASE if library is None else ReleasePolicy(
        catalogs.policy, byte_function(library, "tag_catalog_destination", 1),
        byte_function(library, "spec_historical_source", 2),
        byte_function(library, "spec_version_destination", 4))
    if args.command == "release":
        return release_report(catalogs[repo], args.tag, catalogs.checkout(repo), policy)
    return version_report(catalogs[repo], args.requirement, catalogs.checkout(repo), policy)
