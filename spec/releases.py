"""Query product deliveries against published tags and their fixed Git contents."""

import base64
import hashlib
import json
import re
import subprocess
from urllib.parse import quote, unquote, urlsplit

if __package__:
    from .catalog import index_requirements, parse_document
else:
    from catalog import index_requirements, parse_document


NUM = r"(?:0|[1-9][0-9]*)"
PRE = rf"(?:{NUM}|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
TAG = re.compile(rf"v{NUM}\.{NUM}\.{NUM}(?:-(?P<pre>{PRE}(?:\.{PRE})*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
OID = re.compile(r"[0-9a-f]{40}")
CHANGES = {"added", "changed", "fixed", "removed"}


def valid_tag(tag):
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        raise ValueError(f"expected an exact v-prefixed SemVer tag, got {tag!r}")
    return TAG.fullmatch(tag)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_deliveries(catalog):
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
    for row in rows:
        fields = {"requirement", "tag", "state", "change", "evidence"}
        require(isinstance(row, dict), f"{repo}: expected a delivery object")
        historical = row.get("state") == "historical"
        if historical:
            fields.add("source_commit")
        require(set(row) == fields, f"{repo}: unexpected or missing delivery fields: {set(row) ^ fields}")
        tag, feature, state = row["tag"], row["requirement"], row["state"]
        valid_tag(tag)
        require(isinstance(feature, str) and feature in ids, f"{repo}: unknown requirement {feature!r}")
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


def catalog_at(repo, commit):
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
    obj = api(f"repos/{repo}/git/blobs/{entry['sha']}")
    require(obj["encoding"] == "base64", f"{repo}: invalid catalog blob encoding")
    require(isinstance(obj.get("content"), str), f"{repo}: invalid catalog blob contents")
    raw = base64.b64decode("".join(obj["content"].split()), validate=True)
    oid = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(oid == entry["sha"], f"{repo}: catalog blob identity mismatch")
    catalog = parse_document(raw, f"{repo}@{commit}:spec/catalog.json")
    index_requirements(catalog, repo)
    validate_deliveries(catalog)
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


def release_report(current, tag):
    parsed = valid_tag(tag)
    validate_deliveries(current)
    repo = current["repository"]
    target = declarations_for(current, tag)
    release = api(f"repos/{repo}/releases/tags/{quote(tag, safe='')}", optional=True)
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
    commit = tag_commit(repo, tag)
    target_ref = release.get("target_commitish", "")
    require(isinstance(target_ref, str), f"{repo}: malformed release source for {tag}")
    if OID.fullmatch(target_ref):
        require(commit == target_ref, f"{repo}: Release source {target_ref} differs from tag {commit}")

    report.update(publication="preview" if preview else "stable", commit=commit, release=url)
    snapshot = catalog_at(repo, commit)
    if snapshot is None:
        changes = [row for row in target if row["state"] == "historical"]
        for row in changes:
            require(row["source_commit"] == commit, f"{repo}: historical commit differs from tag {tag}")
        report.update(coverage="historical-records" if changes else "unknown", changes=changes)
    else:
        declarations = declarations_for(snapshot, tag)
        report.update(coverage="tag-catalog", changes=[row for row in declarations if row["state"] == "ready"],
                      plans=[row for row in declarations if row["state"] == "planned"])
    return report


def matching_previews(repo, targets):
    path = f"repos/{repo}/releases?per_page=100"
    result = subprocess.run(["gh", "api", "--hostname", "github.com", "--paginate", path, "--jq",
                             ".[] | select(.prerelease == true and .draft == false) | .tag_name"],
                            text=True, capture_output=True)
    require(result.returncode == 0, f"gh api {path}: {result.stderr.strip()}")
    return {tag for tag in result.stdout.splitlines() if TAG.fullmatch(tag) and tag.partition("-")[0] in targets}


def version_report(catalog, feature):
    validate_deliveries(catalog)
    require(any(row["id"] == feature for row in catalog["requirements"]), f"unknown requirement {feature}")
    declarations = [row for row in catalog["deliveries"] if row["requirement"] == feature]
    tags = {row["tag"] for row in declarations}
    targets = {row["tag"] for row in declarations if row["state"] != "historical" and not valid_tag(row["tag"])["pre"]}
    if targets:
        tags.update(matching_previews(catalog["repository"], targets))
    versions = []
    for tag in sorted(tags):
        report = release_report(catalog, tag)
        report["changes"] = [row for row in report["changes"] if row["requirement"] == feature]
        for key in ("plans", "declarations"):
            if key in report:
                report[key] = [row for row in report[key] if row["requirement"] == feature]
        if report["changes"] or any(row["tag"] == tag for row in declarations):
            versions.append(report)
    return {"requirement": feature, "declarations": declarations, "versions": versions}


def register_commands(subparsers):
    release = subparsers.add_parser("release", help="look up SPEC changes in one published product tag")
    release.add_argument("product", help="product short name, e.g. pr")
    release.add_argument("tag", help="exact v-prefixed SemVer tag")
    versions = subparsers.add_parser("versions", help="find releases recording changes to one requirement")
    versions.add_argument("requirement", help="repository-qualified requirement ID, e.g. pr/run-watch")


def dispatch(args, catalogs):
    short = args.product if args.command == "release" else args.requirement.partition("/")[0]
    repo = "chrono-harness/chrono-harness-" + short
    require(repo in catalogs, f"unknown product {short}")
    if args.command == "release":
        return release_report(catalogs[repo], args.tag)
    return version_report(catalogs[repo], args.requirement)
