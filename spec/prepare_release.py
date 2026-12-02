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


def produce(state, method, runner, candidate, sources):
    """Use the registered Verus command inside a Runner-owned process original."""
    argv = method["argv"]
    output = argv[10]
    source = Path(argv[8])
    source_bytes = (ROOT / source).read_bytes()
    releases.require(sha256(source_bytes) == sources[source.name], "Verus source changed before compilation")
    (state / source.parent).mkdir(parents=True)
    (state / source).write_bytes(source_bytes)
    path = ".chrono-harness/state/producer"
    verus = Path(shutil.which(method["tool"]) or method["tool"]).resolve(strict=True)
    contract = method["output_contract"]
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
        releases.require(process["exit_code"] == 0 and process["failure"] is None
                         and process["owned_work_joined"] and process["stdout_complete"]
                         and process["stderr_complete"], f"Verus did not complete successfully. See {state}")
        releases.require(process["argv"] == [str(verus), *argv] and process["sha256"] == compiler_digest,
                         "retained process differs from the registered Verus invocation")
        stdout = (state / path / "stdout").read_bytes()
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
            sources=[{"path": list(os.fsencode(source)), "sha256": list(sources[source.name].encode()),
                      "length": len(source_bytes)}],
        ) is True, f"Verus dep-info does not bind the original library and source. See {state}")
        with original.open("rb") as library:
            artifact = library.read(LIMIT + 1)
        releases.require(len(artifact) <= LIMIT, "release destination library exceeds the installation limit")
        digest = sha256(artifact)
        releases.require(retained_request(session, "bounded-file-sha256", path=output, limit=LIMIT) == digest,
                         "release destination original changed after compilation")
        record = {"schema": 1, "operation": PRODUCER, "candidate": candidate, "sources": sources,
                  "runner_sha256": sha256(runner.read_bytes()),
                  "compiler_sha256": compiler_digest, "compiler_contract": contract,
                  "argv": process["argv"], "cwd": process["cwd"],
                  "artifact_sha256": digest, "artifact_length": len(artifact),
                  "library": base64.b64encode(artifact).decode(),
                  "dependency": dependency.decode(), "dependency_sha256": sha256(dependency),
                  "verifier_stdout": stdout.decode(), "verifier_stdout_sha256": sha256(stdout)}
        retained_request(session, "write-directory", path=path, name="result.json",
                         value={key: value for key, value in record.items()
                                if key not in ("library", "dependency", "verifier_stdout")})
        retained_request(session, "finish-directory", path=path, terminal=True,
                         outcome={"candidate": candidate, "operation": PRODUCER}, inputs=[])
    releases.require(session.returncode == 0, f"Runner retained session exited {session.returncode}")
    return original, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-only", action="store_true")
    args = parser.parse_args()

    def git(*argv):
        return subprocess.check_output(["git", *argv], cwd=ROOT, timeout=30)

    runner = Path(shutil.which("chrono-harness") or ROOT / ".chrono-harness/bin/chrono-harness").resolve(strict=True)
    head = git("rev-parse", "HEAD").decode().strip()
    projects = (ROOT / PROJECTS).read_bytes()
    method, = (action for script in json.loads(projects)["scripts"] for action in script["actions"].values()
               if action["operation"] == PRODUCER)
    sources = releases.destination_sources(ROOT / "spec")
    state = ROOT / ".chrono-harness/state/spec-release" / f"native-{uuid4().hex}"

    inputs = [PROJECTS, *(f"spec/{name}" for name in sources)]
    if not args.install_only:
        from test_query import observe_identifier_query
        from test_releases import REPLAY_COMMIT, observe_release, replay_release

        inputs.extend(("spec/test_query.py", "spec/test_releases.py", "spec/catalog.json", "spec/sources.json"))
        tag_catalog = git("show", f"{REPLAY_COMMIT}:spec/catalog.json")
    input_digests = {name: sha256((ROOT / name).read_bytes()) for name in inputs}
    dirty = git("status", "--porcelain", "--untracked-files=all", "--", *inputs)
    releases.require(args.install_only or not dirty, "SPEC replay requires fixed candidate inputs")
    if not dirty:
        releases.require(all(sha256(git("show", f"{head}:{name}")) == digest for name, digest in input_digests.items()),
                         "SPEC inputs differ from the fixed candidate")
    candidate = None if dirty else head

    print(f"SPEC native originals {state}", flush=True)
    library, record = produce(state, method, runner, candidate, sources)
    record["inputs"] = input_digests
    data = (json.dumps(record, indent=2) + "\n").encode()
    releases.require(len(data) <= LIMIT, "release destination receipt exceeds the installation limit")

    # Stage on the destination filesystem. A failed attempt leaves the previous install intact.
    with TemporaryDirectory(dir=state.parent) as staging:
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
        releases.require(all(sha256((ROOT / name).read_bytes()) == digest for name, digest in input_digests.items())
                         and (ROOT / PROJECTS).read_bytes() == projects
                         and releases.destination_sources(ROOT / "spec") == sources
                         and git("rev-parse", "HEAD").decode().strip() == head,
                         "SPEC inputs changed before installation")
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
        (state / "observation.json").write_text(json.dumps(observation, indent=2) + "\n")
        print(json.dumps(observation), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"spec-release: {exc}") from exc
