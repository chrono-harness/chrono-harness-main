"""Produce and install the verified SPEC release destination for this checkout."""

import argparse
import base64
import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

import releases


ROOT = Path(__file__).resolve().parent.parent
PROJECTS = releases.DESTINATION_PROJECTS
PRODUCER = releases.DESTINATION_OPERATION
INSTALLATION = ROOT / releases.DESTINATION_INSTALLATION
LIMIT = releases.DESTINATION_RECORD_LIMIT
PROCESS_LIMIT = 65536
TOOL_ENV = ("PATH", "HOME", "TMPDIR", "RUSTUP_HOME", "CARGO_HOME")


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def compiler_query(runner, state, operation, **fields):
    result = subprocess.run([runner, "compiler-output-v1"], cwd=state,
                            input=json.dumps(dict(operation=operation, **fields)),
                            text=True, stdout=subprocess.PIPE, check=True, timeout=30)
    return json.loads(result.stdout)


def retained_request(session, operation, **fields):
    session.stdin.write(json.dumps(dict(operation=operation, **fields)) + "\n")
    session.stdin.flush()
    response = json.loads(session.stdout.readline(12 * PROCESS_LIMIT))
    releases.require("Ok" in response, f"{operation}: {response.get('Err', response)}")
    return response["Ok"]


def observe_product(state, method, runner, candidate, sources, verus, process, stdout):
    """Verify the completed compiler invocation, report, dependencies and library together."""
    argv = method["argv"]
    output = argv[10]
    source = Path(argv[8])
    compiled_sources = []
    for path in (source, *(source.with_name(name) for name in releases.COMPILED_ADAPTERS)):
        raw = (state / path).read_bytes()
        releases.require(sha256(raw) == sources[path.name], f"{path} differs from the candidate")
        compiled_sources.append({"path": list(os.fsencode(path)), "sha256": list(sources[path.name].encode()),
                                 "length": len(raw)})
    compiler_digest = sha256(verus.read_bytes())
    contract = method["output_contract"]
    releases.require(process["exit_code"] == 0 and process["failure"] is None
                     and process["owned_work_joined"] and process["stdout_complete"]
                     and process["stderr_complete"], f"Verus did not complete successfully. See {state}")
    releases.require(process["argv"] == [str(verus), *argv] and process["sha256"] == compiler_digest,
                     "retained process differs from the registered Verus invocation")
    releases.require(sha256(stdout) == process["stdout_sha256"], "retained Verus report changed")
    releases.require(compiler_query(runner, state, "proof-rows", contract=contract,
                     rows=[stdout.decode("utf-8")]) == [True],
                     f"Verus did not verify the whole crate with the registered compiler. See {state}")

    original = state / output
    with original.with_name(original.name + ".d").open("rb") as dep_info:
        dependency = dep_info.read(PROCESS_LIMIT + 1)
    releases.require(len(dependency) <= PROCESS_LIMIT, "release destination dep-info is too large")
    releases.require(compiler_query(
        runner, state, "dependency-matches", dependency=list(dependency),
        targets=[list(os.fsencode(name)) for name in (output + ".d", output)],
        sources=compiled_sources,
    ) is True, f"Verus dep-info does not bind the original library and source. See {state}")
    with original.open("rb") as library:
        artifact = library.read(LIMIT + 1)
    releases.require(len(artifact) <= LIMIT, "release destination library exceeds the installation limit")
    digest = sha256(artifact)
    record = {"schema": 1, "operation": PRODUCER, "candidate": candidate, "sources": sources,
              "runner_sha256": sha256(runner.read_bytes()),
              "compiler_sha256": compiler_digest, "compiler_contract": contract,
              "argv": process["argv"], "cwd": process["cwd"],
              "artifact_sha256": digest, "artifact_length": len(artifact),
              "library": base64.b64encode(artifact).decode(),
              "dependency": dependency.decode(), "dependency_sha256": sha256(dependency),
              "verifier_stdout": stdout.decode(), "verifier_stdout_sha256": sha256(stdout)}
    return original, record


def produce(state, method, runner, candidate, sources):
    """Use the registered Verus command inside a Runner-owned process original."""
    state.mkdir(parents=True)
    argv = compiler_query(runner, state, "bind", directory=".chrono-harness/state", argv=method["argv"])
    method = dict(method, argv=argv)
    output = argv[10]
    source = Path(argv[8])
    (state / source.parent).mkdir(parents=True)
    for path in (source, *(source.with_name(name) for name in releases.COMPILED_ADAPTERS)):
        raw = (ROOT / path).read_bytes()
        releases.require(sha256(raw) == sources[path.name], f"{path} changed before compilation")
        (state / path).write_bytes(raw)
    path = ".chrono-harness/state/producer"
    verus = Path(shutil.which(method["tool"]) or method["tool"]).resolve(strict=True)
    command = {"program": str(verus), "args": argv, "timeout_seconds": 120, "output_limit_bytes": PROCESS_LIMIT,
               "env": {key: os.environ[key] for key in TOOL_ENV if key in os.environ}}
    compiler_digest = sha256(verus.read_bytes())

    # Use the exact registered argv in an isolated directory. The relative output
    # belongs to the host. Runner owns the process, its wait and original streams.
    with subprocess.Popen([runner, "retained-artifacts-v1"], cwd=state, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as session:
        retained_request(session, "begin-directory", producer="check-original", path=path,
                         reference="spec-release",
                         intent={"candidate": candidate, "operation": PRODUCER})
        process = retained_request(session, "execute-retained", path=path,
                                   command=command, expected_sha256=compiler_digest)
        stdout = (state / path / "stdout").read_bytes()
        original, record = observe_product(state, method, runner, candidate, sources, verus, process, stdout)
        releases.require(retained_request(session, "bounded-file-sha256", path=output, limit=LIMIT)
                         == record["artifact_sha256"], "release destination original changed after compilation")
        retained_request(session, "write-directory", path=path, name="result.json",
                         value={key: value for key, value in record.items()
                                if key not in ("library", "dependency", "verifier_stdout")})
        retained_request(session, "finish-directory", path=path, terminal=True,
                         outcome={"candidate": candidate, "operation": PRODUCER}, inputs=[])
    releases.require(session.returncode == 0, f"Runner retained session exited {session.returncode}")
    return original, record


def consume(directory, method, runner, candidate, sources):
    """Read the original compiler operation published before this registered consumer."""
    relative = Path(directory)
    releases.require(not relative.is_absolute() and ".." not in relative.parts and relative.as_posix() == directory,
                     "expected the bound relative operation directory")
    plan = json.loads((ROOT / relative / "plan.json").read_bytes())
    releases.require(plan["binding"]["operation_state"] == directory and Path(plan["root"]).resolve() == ROOT,
                     "operation directory belongs to a different plan")
    indexed = [(i, row["method"]) for i, row in enumerate(plan["operations"]) if row["method"]["operation"] == PRODUCER]
    releases.require(len(indexed) == 1, "expected exactly one registered compiler operation")
    index, scheduled = indexed[0]
    argv = compiler_query(runner, ROOT, "bind", directory=directory, argv=method["argv"])
    releases.require(scheduled["argv"] == argv and scheduled["tool"] == method["tool"]
                     and scheduled["output_contract"] == method["output_contract"]
                     and Path(argv[10]) == relative / (PRODUCER + ".so"), "managed compiler registration differs")
    operation = relative.with_name(f"{relative.name}.operation-{index}")
    result = json.loads((ROOT / operation / "result.json").read_bytes())
    receipt = result["receipt"]
    releases.require(result["schema"] == "chrono-project-operation-result/v1" and result["status"] == "passed"
                     and result["operation"] == receipt["operation"] == PRODUCER and receipt["plan"] == plan["identity"],
                     "compiler receipt belongs to a different operation or plan")
    process = receipt["process"]
    stream = operation / "stdout"
    releases.require(Path(process["cwd"]).resolve() == ROOT and process["stdout_original"]["path"] == stream.as_posix()
                     and process["stdout_original"]["sha256"] == process["stdout_sha256"], "compiler stream binding differs")
    tool = plan["tools"][method["tool"]]
    releases.require(tool["sha256"] == process["sha256"], "compiler executable differs from the checked plan")
    original, record = observe_product(ROOT, scheduled, runner, candidate, sources, Path(tool["path"]), process,
                                       (ROOT / stream).read_bytes())
    artifact = receipt["compiler_artifact"]["Ok"]
    releases.require(bytes(artifact["path"]) == os.fsencode(argv[10])
                     and bytes(artifact["sha256"]).decode() == record["artifact_sha256"]
                     and artifact["length"] == record["artifact_length"]
                     and sha256(bytes(receipt["compiler_dependency"]["Ok"])) == record["dependency_sha256"],
                     "compiler artifact differs from the Projects receipt")
    record["projects_plan"] = plan["identity"]
    record["projects_candidate"] = plan["binding"]["candidate"]
    record["projects_result"] = (operation / "result.json").as_posix()
    return original, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install-only", action="store_true")
    mode.add_argument("--producer-directory")
    args = parser.parse_args()

    def git(*argv):
        return subprocess.check_output(["git", *argv], cwd=ROOT, timeout=30)

    runner = ROOT / ".chrono-harness/bin/chrono-harness"
    if not os.path.lexists(runner):
        runner = Path(shutil.which("chrono-harness") or runner)
    runner = runner.resolve(strict=True)
    head = git("rev-parse", "HEAD").decode().strip()
    projects = (ROOT / PROJECTS).read_bytes()
    method, = (action for script in json.loads(projects)["scripts"] for action in script["actions"].values()
               if action["operation"] == PRODUCER)
    sources = releases.destination_sources(ROOT / "spec", include_tests=True)
    state = ROOT / ".chrono-harness/state/spec-release" / f"native-{uuid4().hex}"

    inputs = [PROJECTS, *(f"spec/{name}" for name in sources)]
    if not args.install_only:
        from test_query import observe_graph_query, observe_identifier_query
        from test_releases import REPLAY_COMMIT, observe_release, replay_release

        inputs.extend(("spec/catalog.json", "spec/sources.json"))
        tag_catalog = git("show", f"{REPLAY_COMMIT}:spec/catalog.json")
    input_digests = {name: sha256((ROOT / name).read_bytes()) for name in inputs}
    dirty = git("status", "--porcelain", "--untracked-files=all", "--", *inputs)
    releases.require(args.install_only or not dirty, "SPEC replay requires fixed candidate inputs")
    if not dirty:
        releases.require(all(sha256(git("show", f"{head}:{name}")) == digest for name, digest in input_digests.items()),
                         "SPEC inputs differ from the fixed candidate")
    candidate = None if dirty else head

    print(f"SPEC native originals {state}", flush=True)
    if args.producer_directory:
        state.mkdir(parents=True)
        library, record = consume(args.producer_directory, method, runner, candidate, sources)
    else:
        library, record = produce(state, method, runner, candidate, sources)
    record["inputs"] = input_digests
    data = (json.dumps(record, indent=2) + "\n").encode()
    releases.require(len(data) <= LIMIT, "release destination receipt exceeds the installation limit")

    # Stage on the destination filesystem. A failed attempt leaves the previous install intact.
    with releases.artifact_library(base64.b64decode(record["library"]), record["artifact_sha256"]) as compiled, \
            TemporaryDirectory(dir=state.parent) as staging:
        releases.check_adapter_sources(compiled, ROOT / "spec", releases.COMPILED_ADAPTERS)
        candidate_ok = releases.byte_function(compiled, "spec_producer_candidate", 3)
        releases.require(candidate_ok(args.producer_directory is not None, candidate is not None,
                                      record.get("projects_candidate") == candidate) == 1,
                         "compiler receipt belongs to a different candidate")
        stage = Path(staging)
        if not args.install_only:
            spec_dir = stage / "spec"
            spec_dir.mkdir()
            for name in (*sources, "catalog.json", "sources.json"):
                shutil.copyfile(ROOT / "spec" / name, spec_dir / name)
            (stage / PROJECTS).parent.mkdir(parents=True)
            (stage / PROJECTS).write_bytes(projects)
            (state / "tag-catalog.json").write_bytes(tag_catalog)
            observation = observe_release(state, tag_catalog, spec_dir, record, library)
            observation["spec_identifier"] = observe_identifier_query(spec_dir, record["artifact_sha256"])
            observation["spec_graph"] = observe_graph_query(spec_dir, record["artifact_sha256"])
        publish = releases.byte_function(compiled, "spec_publish_receipt", 4)
        accepted = publish(all(sha256((ROOT / name).read_bytes()) == digest for name, digest in input_digests.items()),
                           (ROOT / PROJECTS).read_bytes() == projects,
                           releases.destination_sources(ROOT / "spec", include_tests=True) == sources,
                           git("rev-parse", "HEAD").decode().strip() == head)
        releases.require(accepted == 1, "SPEC inputs changed before installation")
        receipt = stage / "producer.json"
        with receipt.open("wb") as written:
            written.write(data)
            written.flush()
            os.fsync(written.fileno())
        if INSTALLATION.exists():
            receipt.replace(INSTALLATION / receipt.name)
        else:
            # First installation publishes the directory and its receipt together.
            initial = stage / "installed"
            initial.mkdir()
            receipt.replace(initial / receipt.name)
            try:
                initial.replace(INSTALLATION)
            except OSError as exc:
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
                (initial / receipt.name).replace(INSTALLATION / receipt.name)
    if args.install_only:
        shutil.rmtree(state)
    else:
        installed, error = replay_release(None, state / "installed", tag_catalog)
        releases.require(installed == json.loads((state / "positive.json").read_bytes()) and not error,
                         "ordinary CLI did not consume the published classifier")
        observation["originals"] = str(state.relative_to(ROOT))
        observation["installed_invocation_sha256"] = sha256((state / "installed.json").read_bytes())
        if args.producer_directory:
            observation["projects_plan"] = record["projects_plan"]
            observation["projects_result"] = record["projects_result"]
        (state / "observation.json").write_text(json.dumps(observation, indent=2) + "\n")
        print(json.dumps(observation), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"spec-release: {exc}") from exc
