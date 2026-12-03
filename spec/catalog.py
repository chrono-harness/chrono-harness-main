"""Decode fixed repository documents and validate the SPEC protocol."""
import json
import re
import subprocess
from dataclasses import dataclass
from typing import Callable, Optional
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


def parse_document(raw, source, schemas=(1,), policy=None):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    try:
        obj = json.loads(raw, object_pairs_hook=unique_keys)
        version = obj.get("schema") if isinstance(obj, dict) else None
        if policy is None or policy.schema is None:
            accepted = type(version) is int and version in schemas
        else:
            wire_version = version if type(version) is int and version in (1, 2) else 0
            accepted = policy.schema(wire_version, (1 in schemas) + 2 * (2 in schemas)) == 1
        if not accepted:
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


def contract_error(capability, positional, fields, behavior, details, criteria, evidence):
    if not capability or positional:
        return 1
    if not fields:
        return 2
    if not behavior or details > 1:
        return 3
    if not criteria:
        return 4
    if not evidence:
        return 5
    return 0


def validate_contract(row, decide=contract_error):
    name = row["id"]
    slug = name.partition("/")[2]
    fields = {"id", "title", "behavior", "acceptance", "requires", "details", "evidence"}
    unexpected = row.keys() - fields
    details = 0 if "details" not in row else 1 if nonempty(row["details"]) else 2
    criteria = row.get("acceptance")
    criteria_ok = isinstance(criteria, list) and bool(criteria) and all(map(nonempty, criteria))
    evidence = row.get("evidence", [])
    invalid_url = None
    try:
        urls_ok = isinstance(evidence, list) and all(nonempty(url) and urlsplit(url).scheme == "https"
                                                     and urlsplit(url).hostname for url in evidence)
    except ValueError as exc:
        # Report a URL parser diagnostic only after all preceding fields passed.
        urls_ok = False
        invalid_url = exc
    error = decide(bool(CAPABILITY.fullmatch(slug)), bool(POSITION.fullmatch(slug)),
                   not unexpected, nonempty(row.get("behavior")), details, criteria_ok, urls_ok)
    if error == 1:
        raise ValueError(f"{name}: expected a capability name")
    if error == 2:
        raise ValueError(f"{name}: unknown fields {sorted(unexpected)}")
    if error == 3:
        raise ValueError(f"{name}: expected a nonempty behavior and nonempty details if present")
    if error == 4:
        raise ValueError(f"{name}: expected one or more observable acceptance criteria")
    if error == 5:
        if invalid_url is not None:
            raise invalid_url
        raise ValueError(f"{name}: expected HTTPS evidence URLs")
    if error:
        raise ValueError(f"{name}: unknown contract error {error}")


def catalog_header(fields, repository, rows):
    if not fields:
        return 1
    if not repository or not rows:
        return 2
    return 0


def requirement_error(object_row, valid_id, owned, duplicate, title):
    if not object_row:
        return 1
    if not valid_id:
        return 2
    if not owned:
        return 3
    if duplicate:
        return 4
    if not title:
        return 5
    return 0


def requires_error(array, valid_ids, distinct):
    if not array:
        return 1
    if not valid_ids:
        return 2
    return 0 if distinct else 3


@dataclass(frozen=True)
class CatalogPolicy:
    identifier: Callable = SPEC_ID.fullmatch
    schema: Optional[Callable] = None
    header: Callable = catalog_header
    contract: Callable = contract_error
    requirement: Callable = requirement_error
    requires: Callable = requires_error

    @classmethod
    def from_library(cls, library, bind):
        return cls(
            identifier=verified_id_validator(bind(library, "spec_id_step", 2)),
            schema=bind(library, "spec_catalog_schema", 2),
            header=bind(library, "spec_catalog_header", 3),
            contract=bind(library, "spec_contract_error", 7),
            requirement=bind(library, "spec_requirement_error", 5),
            requires=bind(library, "spec_requires_error", 3),
        )


DEFAULT_POLICY = CatalogPolicy()


def index_requirements(doc, repo, policy=DEFAULT_POLICY):
    fields = set(doc) == {"schema", "repository", "requirements", "deliveries"}
    correct_repo = doc.get("repository") == repo
    rows = isinstance(doc.get("requirements"), list)
    header = policy.header(fields, correct_repo, rows)
    if header == 1:
        raise ValueError(f"{repo}: expected schema, repository, requirements and deliveries")
    if header != 0:
        raise ValueError(f"expected repository {repo!r} and a requirements array")
    index = {}
    for row in doc["requirements"]:
        object_row = isinstance(row, dict)
        name = row.get("id") if object_row else None
        valid_id = isinstance(name, str) and bool(policy.identifier(name))
        owned = valid_id and PREFIX + name.partition("/")[0] == repo
        duplicate = valid_id and name in index
        error = policy.requirement(object_row, valid_id, owned, duplicate, object_row and nonempty(row.get("title")))
        if error == 1:
            raise ValueError("requirement must be an object")
        if error == 2:
            raise ValueError(f"invalid SPEC ID {name!r}")
        if error == 3:
            raise ValueError(f"wrong owner for {name!r}")
        if error == 4:
            raise ValueError(f"duplicate SPEC ID {name}")
        if error:
            raise ValueError(f"{name}: title is required")
        if doc["schema"] == 2:
            validate_contract(row, policy.contract)
        else:
            # Some immutable published releases already contain a v1 catalog.
            text = row.get("text")
            if isinstance(text, list) and all(isinstance(line, str) for line in text):
                text = "\n".join(text)
            if not nonempty(text):
                raise ValueError(f"{name}: requirement text is required")
        depends = row.get("requires")
        array = isinstance(depends, list)
        entries = depends if array else ()
        invalid = next((i for i, entry in enumerate(entries)
                        if not isinstance(entry, str) or not policy.identifier(entry)), None)
        distinct = invalid is None and len(set(entries)) == len(entries)
        error = policy.requires(array, invalid is None, distinct)
        if error == 1:
            raise ValueError(f"{name}: requires must be an array")
        if error == 2:
            raise ValueError(f"invalid SPEC ID {entries[invalid]!r}")
        if error:
            raise ValueError(f"{name}: duplicate prerequisite")
        index[name] = row
    return index
