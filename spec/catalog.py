"""Shared decoding and identity rules for SPEC catalogs and revision pins."""

import json
import re


PREFIX = "chrono-harness/chrono-harness-"
SPEC_ID = re.compile(r"[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9._-]*")


def parse_document(raw, source):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    try:
        obj = json.loads(raw, object_pairs_hook=unique_keys)
        if not isinstance(obj, dict) or type(obj.get("schema")) is not int or obj["schema"] != 1:
            raise ValueError("expected schema 1")
        return obj
    except ValueError as exc:
        raise ValueError(f"{source}: {exc}") from exc


def owner(identifier):
    if not isinstance(identifier, str) or not SPEC_ID.fullmatch(identifier):
        raise ValueError(f"invalid SPEC ID {identifier!r}")
    return PREFIX + identifier.partition("/")[0]


def index_requirements(doc, repo):
    if doc.get("repository") != repo or not isinstance(doc.get("requirements"), list):
        raise ValueError(f"expected repository {repo!r} and a requirements array")
    index = {}
    for row in doc["requirements"]:
        if not isinstance(row, dict):
            raise ValueError("requirement must be an object")
        name = row.get("id")
        if owner(name) != repo:
            raise ValueError(f"wrong owner for {name!r}")
        if name in index:
            raise ValueError(f"duplicate SPEC ID {name}")
        title, text = row.get("title"), row.get("text")
        if isinstance(text, list) and all(isinstance(line, str) for line in text):
            text = "\n".join(text)
        if not isinstance(title, str) or not title.strip() or not isinstance(text, str) or not text.strip():
            raise ValueError(f"{name}: title and requirement text are required")
        depends = row.get("requires")
        if not isinstance(depends, list):
            raise ValueError(f"{name}: requires must be an array")
        for other in depends:
            owner(other)
        if len(set(depends)) != len(depends):
            raise ValueError(f"{name}: duplicate prerequisite")
        index[name] = row
    return index
