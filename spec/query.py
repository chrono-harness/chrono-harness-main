#!/usr/bin/env python3
"""Read the organization's SPEC catalogs at the revisions in sources.json."""

import argparse
import ctypes
from collections import defaultdict
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
import sys

import releases
from catalog import PREFIX, SPEC_ID, catalog_header, contract_error, index_requirements, owner, parse_document, read_fixed_catalog, requirement_error, verified_id_validator


MAIN = PREFIX + "main"
REPO = re.compile(re.escape(PREFIX) + r"[a-z0-9][a-z0-9-]*")
COMMIT = re.compile(r"[0-9a-f]{40}")


class Catalogs(Mapping):
    def __init__(self, folder, checkouts=None, candidates=()):
        self.folder = folder
        self.accepts_id = SPEC_ID.fullmatch
        self.graph_edge = None
        self.schema_policy = None
        self.header_policy = catalog_header
        self.contract_policy = contract_error
        self.row_policy = requirement_error
        self.checkouts = checkouts
        path = folder / "sources.json"
        pins = parse_document(path.read_bytes(), path).get("repositories")
        if not isinstance(pins, dict) or MAIN in pins:
            raise ValueError(f"{path}: expected external repositories with fixed commits")
        for repo, sha in pins.items():
            if not REPO.fullmatch(repo) or not isinstance(sha, str) or not COMMIT.fullmatch(sha):
                raise ValueError(f"{path}: invalid repository or full Git commit {repo!r} = {sha!r}")
        self.pins = pins
        self.candidates = {}
        for product, path in candidates:
            repo = PREFIX + product
            if repo != MAIN and repo not in pins:
                raise ValueError(f"unknown candidate product {product}")
            if repo in self.candidates:
                raise ValueError(f"duplicate candidate for {product}")
            self.candidates[repo] = Path(path)
        self.loaded = {}
        self.nodes = {}

    def __len__(self):
        return len(self.pins) + 1

    def __iter__(self):
        yield MAIN
        yield from sorted(self.pins)

    def checkout(self, repo):
        if self.checkouts is not None:
            return self.folder.parent if repo == MAIN else self.checkouts / repo[len(PREFIX):]
        return None

    def __getitem__(self, repo):
        if repo in self.loaded:
            return self.loaded[repo]
        checkout = self.checkout(repo)
        if repo == MAIN or repo in self.candidates:
            path = self.candidates.get(repo, self.folder / "catalog.json")
            source = str(path)
            raw = path.read_bytes()
        else:
            sha = self.pins[repo]
            source = f"{repo}@{sha}:spec/catalog.json"
            raw = read_fixed_catalog(repo, sha, checkout)
        doc = parse_document(raw, source, schemas=(2,), schema_policy=self.schema_policy)
        try:
            self.nodes[repo] = index_requirements(doc, repo, self.accepts_id, self.header_policy,
                                                      self.contract_policy, self.row_policy)
            releases.validate_deliveries(doc, checkout)
        except ValueError as exc:
            raise ValueError(f"{source}: {exc}") from exc
        self.loaded[repo] = doc
        return doc

    def lookup(self, identifier):
        repo = owner(identifier, self.accepts_id)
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


def topological_order(graph, graph_edge=None):
    sorter = TopologicalSorter(graph)
    cycle = None
    try:
        sorter.prepare()
    except CycleError as exc:
        cycle = exc
    order = []
    while sorter.is_active():
        ready = sorter.get_ready()
        order.extend(ready)
        sorter.done(*ready)
    ranks = {node: i for i, node in enumerate(order, start=1)}
    blocked = False
    for source, targets in graph.items():
        for target in targets:
            if graph_edge is None:
                if target not in graph:
                    raise ValueError(f"{source} requires missing SPEC {target}")
                continue
            status = graph_edge(target in graph, ranks.get(source, 0), ranks.get(target, 0))
            if status == 1:
                raise ValueError(f"{source} requires missing SPEC {target}")
            if status == 2:
                blocked = True
            elif status != 0:
                raise ValueError(f"{source} requires {target} but its prerequisite was not ordered first")
    if cycle is not None:
        raise ValueError("dependency cycle: " + " -> ".join(reversed(cycle.args[1]))) from cycle
    if blocked or len(ranks) != len(graph):
        raise ValueError("topological order omitted a requirement")
    return order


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
    if args.command == "list":
        if args.product is None:
            return {"products": sorted(repo[len(PREFIX):] for repo in catalogs)}
        repo = PREFIX + args.product
        if repo != MAIN and repo not in catalogs.pins:
            raise ValueError(f"unknown product {args.product!r}")
        rows = catalogs[repo]["requirements"]
        return {"product": args.product,
                "requirements": [{"id": row["id"], "title": row["title"]}
                                 for row in sorted(rows, key=lambda row: row["id"])]}
    if args.command == "show":
        node = catalogs.lookup(args.id)
        repo = owner(args.id, catalogs.accepts_id)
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
    order = topological_order(graph, catalogs.graph_edge)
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
    check = commands.add_parser("check", help="verify catalog identities and the complete dependency DAG")
    check.add_argument("--candidate", action="append", nargs=2, default=[],
                       metavar=("PRODUCT", "CATALOG"), help="verify a local catalog against the pinned graph")
    commands.add_parser("list", help="list products or a product's capabilities").add_argument("product", nargs="?")
    show = commands.add_parser("show", help="read an owning repository's capability contract")
    show.add_argument("id")
    show.add_argument("--format", choices=["json", "text"], default="json")
    for name, message in [("needs", "list all prerequisites"), ("impact", "list all dependent requirements")]:
        commands.add_parser(name, help=message).add_argument("id")
    releases.register_commands(commands)
    args = parser.parse_args(argv)
    try:
        catalogs = Catalogs(folder or Path(__file__).resolve().parent, args.checkouts,
                            candidates=getattr(args, "candidate", ()))
        if args.command in {"release", "versions"}:
            result = releases.dispatch(args, catalogs)
        else:
            installation = releases.destination_installation(catalogs.folder)
            if installation is None or (args.command == "list" and args.product is None):
                result = graph_query(args, catalogs)
            else:
                with releases.verified_library(catalogs.folder, installation) as library:
                    step = releases.byte_function(library, "spec_id_step", 2)
                    catalogs.accepts_id = verified_id_validator(step)
                    catalogs.schema_policy = releases.byte_function(library, "spec_catalog_schema", 2)
                    catalogs.header_policy = releases.byte_function(library, "spec_catalog_header", 3)
                    catalogs.contract_policy = releases.byte_function(library, "spec_contract_error", 7)
                    catalogs.row_policy = releases.byte_function(library, "spec_requirement_error", 5)
                    if args.command in {"needs", "impact", "check"}:
                        edge = library.spec_graph_edge
                        edge.argtypes = [ctypes.c_uint8, ctypes.c_uint64, ctypes.c_uint64]
                        edge.restype = ctypes.c_uint8
                        catalogs.graph_edge = edge
                    result = graph_query(args, catalogs)
        if args.command == "show" and args.format == "text":
            row = result["requirement"]
            print(f"{row['title']} ({row['id']})", row["behavior"], sep="\n\n")
            print("\n验收条件")
            for criterion in row["acceptance"]:
                print(f"- {criterion}")
            if "details" in row:
                print("\n" + row["details"])
            if row["requires"]:
                print("\n前置能力  " + ", ".join(row["requires"]))
            if row.get("evidence"):
                print("\n证据", *row["evidence"], sep="\n")
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"spec: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
