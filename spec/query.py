#!/usr/bin/env python3
"""Read the organization's SPEC catalogs at the revisions in sources.json."""

import argparse
from collections import defaultdict
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
import subprocess
import sys

import releases
from catalog import PREFIX, index_requirements, owner, parse_document


MAIN = PREFIX + "main"
REPO = re.compile(re.escape(PREFIX) + r"[a-z0-9][a-z0-9-]*")
COMMIT = re.compile(r"[0-9a-f]{40}")


class Catalogs(Mapping):
    def __init__(self, folder, checkouts=None):
        self.folder = folder
        self.checkouts = checkouts
        path = folder / "sources.json"
        pins = parse_document(path.read_bytes(), path).get("repositories")
        if not isinstance(pins, dict) or MAIN in pins:
            raise ValueError(f"{path}: expected external repositories with fixed commits")
        for repo, sha in pins.items():
            if not REPO.fullmatch(repo) or not isinstance(sha, str) or not COMMIT.fullmatch(sha):
                raise ValueError(f"{path}: invalid repository or full Git commit {repo!r} = {sha!r}")
        self.pins = pins
        self.loaded = {}
        self.nodes = {}

    def __len__(self):
        return len(self.pins) + 1

    def __iter__(self):
        yield MAIN
        yield from sorted(self.pins)

    def __getitem__(self, repo):
        if repo in self.loaded:
            return self.loaded[repo]
        if repo == MAIN:
            path = self.folder / "catalog.json"
            source = str(path)
            raw = path.read_bytes()
        else:
            sha = self.pins[repo]
            source = f"{repo}@{sha}:spec/catalog.json"
            if self.checkouts is None:
                command = ["gh", "api", "--hostname", "github.com", "-H",
                           "Accept: application/vnd.github.raw+json",
                           f"repos/{repo}/contents/spec/catalog.json?ref={sha}"]
            else:
                path = self.checkouts / repo[len(PREFIX):]
                command = ["git", "-C", str(path), "show", f"{sha}:spec/catalog.json"]
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode:
                raise ValueError(f"{source}: process exited {result.returncode}: "
                                 f"{result.stderr.decode(errors='replace').strip()}")
            raw = result.stdout
        doc = parse_document(raw, source)
        try:
            self.nodes[repo] = index_requirements(doc, repo)
            releases.validate_deliveries(doc)
        except ValueError as exc:
            raise ValueError(f"{source}: {exc}") from exc
        self.loaded[repo] = doc
        return doc

    def lookup(self, identifier):
        repo = owner(identifier)
        if repo != MAIN and repo not in self.pins:
            raise ValueError(f"{identifier}: owner repository {repo} is absent from sources.json")
        self[repo]
        try:
            return self.nodes[repo][identifier]
        except KeyError:
            raise ValueError(f"{repo}: unknown SPEC ID {identifier}") from None

    def all_nodes(self):
        # Each worker reads a distinct immutable repository object. Exceptions
        # are collected in source order so diagnostics are reproducible.
        with ThreadPoolExecutor(max_workers=6) as workers:
            list(workers.map(self.__getitem__, self))
        return {key: row for repo in self for key, row in self.nodes[repo].items()}


def topological_order(graph):
    for source, targets in graph.items():
        for target in targets:
            if target not in graph:
                raise ValueError(f"{source} requires missing SPEC {target}")
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError("dependency cycle: " + " -> ".join(reversed(exc.args[1]))) from exc


def related_nodes(root, neighbors):
    todo = [root]
    found = set()
    while todo:
        current = todo.pop()
        if current not in found:
            found.add(current)
            todo.extend(neighbors(current))
    return found


def graph_query(args, catalogs):
    if args.command == "show":
        node = catalogs.lookup(args.id)
        repo = owner(args.id)
        source = {"repository": repo, "path": "spec/catalog.json"}
        if repo != MAIN:
            source["commit"] = catalogs.pins[repo]
        return {"source": source, "requirement": node}
    if args.command == "needs":
        # Resolve only this root and its prerequisites. Preserve the incoming
        # edge when a target or its repository cannot be resolved.
        graph = {}
        todo = [(None, args.id)]
        while todo:
            source, identifier = todo.pop()
            if identifier in graph:
                continue
            try:
                graph[identifier] = catalogs.lookup(identifier)["requires"]
            except ValueError as exc:
                if source is None:
                    raise
                raise ValueError(f"{source} requires {identifier}: {exc}") from exc
            todo.extend((identifier, target) for target in graph[identifier])
    else:
        graph = {name: row["requires"] for name, row in catalogs.all_nodes().items()}
    order = topological_order(graph)
    if args.command == "check":
        return {"repositories": len(catalogs), "requirements": len(graph),
                "requires_edges": sum(len(targets) for targets in graph.values())}
    if args.command == "impact":
        if args.id not in graph:
            raise ValueError(f"unknown SPEC ID {args.id}")
        consumers = defaultdict(list)
        for name, targets in graph.items():
            for target in targets:
                consumers[target].append(name)
        reached = related_nodes(args.id, consumers.__getitem__)
    else:
        reached = set(graph)
    return {"id": args.id,
            "related": [name for name in order if name in reached and name != args.id],
            "edges": [[name, target] for name in order if name in reached
                      for target in graph[name] if target in reached]}


def main(argv=None, folder=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkouts", type=Path,
                        help="read each external catalog from the pinned Git object in DIR/<shortname>")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="verify catalog identities and the complete dependency DAG")
    for name, message in [("show", "show the owning repository's requirement"),
                          ("needs", "list all prerequisites"), ("impact", "list all dependent requirements")]:
        commands.add_parser(name, help=message).add_argument("id")
    releases.register_commands(commands)
    args = parser.parse_args(argv)
    try:
        catalogs = Catalogs(folder or Path(__file__).resolve().parent, args.checkouts)
        if args.command in {"release", "versions"}:
            result = releases.dispatch(args, catalogs)
        else:
            result = graph_query(args, catalogs)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"spec: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
