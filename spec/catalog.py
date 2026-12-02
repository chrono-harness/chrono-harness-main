"""Decode fixed repository documents and validate the SPEC protocol."""
import json
import re
import subprocess
from urllib.parse import urlsplit


PREFIX = "chrono-harness/chrono-harness-"
SPEC_ID = re.compile(r"[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9._-]*")
CAPABILITY = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
POSITION = re.compile(r"(?:issue|section|scenario)-[0-9]+(?:[-.][0-9]+)*")


class CatalogReadError(ValueError):
    """The fixed source could not be read."""


def read_fixed_catalog(repo, sha, checkout=None):
    source = f"{repo}@{sha}:spec/catalog.json"
    if checkout is None:
        command = ["gh", "api", "--hostname", "github.com", "-H",
                   "Accept: application/vnd.github.raw+json",
                   f"repos/{repo}/contents/spec/catalog.json?ref={sha}"]
    else:
        command = ["git", "-C", str(checkout), "show", f"{sha}:spec/catalog.json"]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise CatalogReadError(f"{source}: process exited {result.returncode}: "
                               f"{result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def parse_document(raw, source, schemas=(1,)):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    try:
        obj = json.loads(raw, object_pairs_hook=unique_keys)
        if not isinstance(obj, dict) or type(obj.get("schema")) is not int or obj["schema"] not in schemas:
            raise ValueError(f"expected schema in {schemas}")
        return obj
    except ValueError as exc:
        raise ValueError(f"{source}: {exc}") from exc


def owner(identifier, accepts_id=SPEC_ID.fullmatch):
    if not isinstance(identifier, str) or not accepts_id(identifier):
        raise ValueError(f"invalid SPEC ID {identifier!r}")
    return PREFIX + identifier.partition("/")[0]


def verified_id_validator(step):
    """Bind the byte transition from the installed Verus compiler product."""
    def accepts(identifier):
        prefix = 0
        for byte in identifier.encode("utf-8", errors="surrogatepass"):
            prefix = step(prefix, byte)
        return prefix == 3
    return accepts


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_contract(row):
    name = row["id"]
    slug = name.partition("/")[2]
    if not CAPABILITY.fullmatch(slug) or POSITION.fullmatch(slug):
        raise ValueError(f"{name}: expected a capability name")
    fields = {"id", "title", "behavior", "acceptance", "requires", "details", "evidence"}
    unexpected = row.keys() - fields
    if unexpected:
        raise ValueError(f"{name}: unknown fields {sorted(unexpected)}")
    if not nonempty(row.get("behavior")) or ("details" in row and not nonempty(row["details"])):
        raise ValueError(f"{name}: expected a nonempty behavior and nonempty details if present")
    criteria = row.get("acceptance")
    if not isinstance(criteria, list) or not criteria or not all(nonempty(c) for c in criteria):
        raise ValueError(f"{name}: expected one or more observable acceptance criteria")
    evidence = row.get("evidence", [])
    if not isinstance(evidence, list) or not all(nonempty(url) and urlsplit(url).scheme == "https"
            and urlsplit(url).hostname for url in evidence):
        raise ValueError(f"{name}: expected HTTPS evidence URLs")


def index_requirements(doc, repo, accepts_id=SPEC_ID.fullmatch):
    if set(doc) != {"schema", "repository", "requirements", "deliveries"}:
        raise ValueError(f"{repo}: expected schema, repository, requirements and deliveries")
    if doc["repository"] != repo or not isinstance(doc["requirements"], list):
        raise ValueError(f"expected repository {repo!r} and a requirements array")
    index = {}
    for row in doc["requirements"]:
        if not isinstance(row, dict):
            raise ValueError("requirement must be an object")
        name = row.get("id")
        if owner(name, accepts_id) != repo:
            raise ValueError(f"wrong owner for {name!r}")
        if name in index:
            raise ValueError(f"duplicate SPEC ID {name}")
        if not nonempty(row.get("title")):
            raise ValueError(f"{name}: title is required")
        if doc["schema"] == 2:
            validate_contract(row)
        else:
            # Some immutable published releases already contain a v1 catalog.
            text = row.get("text")
            if isinstance(text, list) and all(isinstance(line, str) for line in text):
                text = "\n".join(text)
            if not nonempty(text):
                raise ValueError(f"{name}: requirement text is required")
        depends = row.get("requires")
        if not isinstance(depends, list):
            raise ValueError(f"{name}: requires must be an array")
        for other in depends:
            owner(other, accepts_id)
        if len(set(depends)) != len(depends):
            raise ValueError(f"{name}: duplicate prerequisite")
        index[name] = row
    return index
