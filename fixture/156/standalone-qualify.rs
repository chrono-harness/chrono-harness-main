use std::env;
use std::ffi::OsStr;
use std::fs;
use std::os::unix::fs::symlink;
use std::path::{Path, PathBuf};
use std::process::{self, Command, Output};

const ENTRY: &str = ".chrono-harness/install-tools.sh";
const TOOLS: &[&str] = &[
    "uname", "mktemp", "rm", "grep", "jq", "mkdir", "ln", "cat", "mv",
];

fn mock_mise() {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.first().is_some_and(|arg| arg == "settings") {
        let signal = match env::var("QUALIFY_CASE").as_deref() {
            Ok("HUP during selection") => Some(1),
            Ok("INT during selection") => Some(2),
            Ok("TERM during selection") => Some(15),
            _ => None,
        };
        if let Some(signal) = signal {
            unsafe extern "C" {
                fn getppid() -> i32;
                fn kill(pid: i32, signal: i32) -> i32;
            }
            // The mock's direct parent is the installer waiting on mise.
            assert_eq!(unsafe { kill(getppid(), signal) }, 0);
        }
    }
    match args
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>()
        .as_slice()
    {
        ["settings", "get", "disable_tools"] => {
            println!("{}", env::var("QUALIFY_DISABLED").unwrap())
        }
        ["-C", _, "install"] if env::var("QUALIFY_CASE").as_deref() == Ok("failed install") => {
            eprintln!("mock install failed");
            process::exit(42);
        }
        ["-C", _, "install"] => {}
        ["which", name] => println!("/fixture/installed/{name}"),
        _ => panic!("unexpected mise call {args:?}"),
    }
}

fn system_command(name: &str) -> PathBuf {
    env::split_paths(&env::var_os("PATH").unwrap())
        .map(|p| p.join(name))
        .find(|p| p.is_file())
        .unwrap_or_else(|| panic!("missing qualification tool {name}"))
}

#[derive(Debug, PartialEq, Eq)]
struct Observation {
    command: Output,
    receipt: Option<Vec<u8>>,
    previous_overlay_exists: bool,
    binding: Option<PathBuf>,
    preserved_regular_file: Option<Vec<u8>>,
    scratch: usize,
}
fn observe(root: &Path, source: &Path, seeds: &Path, disabled: &str, case: &str) -> Observation {
    if root.exists() {
        fs::remove_dir_all(root).unwrap();
    }
    let host = root.join(".chrono-harness");
    let bin = host.join("bin");
    let links = root.join("restrict");
    let config_dir = root.join(".config/mise/conf.d");
    let selection = host.join("state/tool-selection");
    for dir in [&links, &selection, &config_dir, &host.join("ci")] {
        fs::create_dir_all(dir).unwrap();
    }
    let receipt = selection.join("versions.toml");
    let legacy = config_dir.join("zz-chrono-harness-resolved.toml");
    fs::write(&receipt, "original receipt\n").unwrap();
    fs::write(&legacy, "original projection\n").unwrap();
    for tool in TOOLS {
        if case == format!("missing {tool}")
            || (case == "missing grep for exact tag" && *tool == "grep")
        {
            continue;
        }
        symlink(system_command(tool), links.join(tool)).unwrap();
    }
    match case {
        "missing mise" => {}
        "mise without execute bit" => fs::write(links.join("mise"), b"").unwrap(),
        _ => symlink(env::current_exe().unwrap(), links.join("mise")).unwrap(),
    }
    let registry = match case {
        "malformed registry" => Some("{"),
        "wrong registry entry" => Some(r#"{"tools":[{"program":6}]}"#),
        "empty registry" => Some(r#"{"tools":[]}"#),
        "partial binding" => Some(
            r#"{"tools":[{"program":".chrono-harness/bin/a"},{"program":".chrono-harness/bin/x/y"}]}"#,
        ),
        "absent registry" => None,
        _ => Some(r#"{"tools":[{"program":"outside"},{"program":".chrono-harness/bin/a"}]}"#),
    };
    if let Some(text) = registry {
        fs::write(host.join("config.json"), text).unwrap();
    }
    if case == "bin symlink" {
        symlink(&links, &bin).unwrap();
    }
    if case == "existing regular binding" {
        fs::create_dir(&bin).unwrap();
        fs::write(bin.join("a"), b"keep this file").unwrap();
    }
    if case == "unexpected selection entry" {
        fs::write(selection.join("unexpected"), "keep").unwrap();
    }
    fs::copy(source.join(ENTRY), root.join(ENTRY)).unwrap();
    symlink(seeds.join("ci/seeds"), host.join("ci/seeds")).unwrap();
    fs::create_dir(host.join("installer")).unwrap();
    fs::copy(
        seeds.join("installer/request.json"),
        host.join("installer/request.json"),
    )
    .unwrap();
    let mut command = Command::new("/bin/sh");
    command
        .arg(ENTRY)
        .args(["ignored", "two words"])
        .current_dir(root)
        .env_clear()
        .env("PATH", &links)
        .env("LC_ALL", "C")
        .env("QUALIFY_DISABLED", disabled)
        .env("QUALIFY_CASE", case);
    match case {
        "unsafe channel" => {
            command.env("CHRONO_TOOL_CHANNEL", "bad name");
        }
        "invalid tag" => {
            command.env("CHRONO_TOOL_CHANNEL", "v1");
        }
        "missing grep for exact tag" => {
            command.env("CHRONO_TOOL_CHANNEL", "v1.2.3");
        }
        "missing curl for enabled tool" => {
            command.env("QUALIFY_DISABLED", "[]");
        }
        _ => {}
    }
    let command = command.output().unwrap();
    let target = bin.join("a");
    Observation {
        command,
        receipt: fs::read(receipt).ok(),
        previous_overlay_exists: legacy.exists(),
        binding: fs::read_link(&target).ok(),
        preserved_regular_file: fs::read(target).ok(),
        scratch: fs::read_dir(config_dir)
            .unwrap()
            .map(Result::unwrap)
            .filter(|entry| {
                entry
                    .file_name()
                    .as_encoded_bytes()
                    .starts_with(b".chrono-install.")
            })
            .count(),
    }
}

fn main() {
    if Path::new(&env::args_os().next().unwrap()).file_name() == Some(OsStr::new("mise")) {
        return mock_mise();
    }
    let inputs: Vec<PathBuf> = env::args_os().skip(1).map(PathBuf::from).collect();
    let [original, candidate, assets, dir, list] = inputs.as_slice() else {
        panic!("expected OLD NEW ASSETS NEW_FIXTURE DISABLED")
    };
    assert!(dir.is_absolute() && !dir.exists());
    let disabled = fs::read_to_string(list).unwrap();
    for case in [
        "healthy",
        "missing mise",
        "mise without execute bit",
        "unsafe channel",
        "invalid tag",
        "failed install",
        "unexpected selection entry",
        "bin symlink",
        "existing regular binding",
        "missing jq",
        "absent registry",
        "empty registry",
        "malformed registry",
        "wrong registry entry",
        "partial binding",
        "missing uname",
        "missing mktemp",
        "missing rm",
        "missing mkdir",
        "missing ln",
        "missing cat",
        "missing mv",
        "missing grep",
        "missing grep for exact tag",
        "missing curl for enabled tool",
        "HUP during selection",
        "INT during selection",
        "TERM during selection",
    ] {
        let baseline = observe(dir, original, assets, &disabled, case);
        let rust = observe(dir, candidate, assets, &disabled, case);
        assert_eq!(baseline, rust, "{case}");
        assert_eq!(
            rust.command.status.success(),
            matches!(
                case,
                "healthy" | "missing cat" | "missing mv" | "missing grep"
            ),
            "{case}"
        );
        if case.ends_with("during selection") {
            assert_eq!(rust.command.status.code(), Some(1));
            assert_eq!(rust.scratch, 0);
            assert_eq!(
                rust.receipt.as_deref(),
                Some(b"original receipt\n".as_slice())
            );
        }
        if case == "failed install" {
            assert_eq!(
                rust.receipt.as_deref(),
                Some(b"original receipt\n".as_slice())
            );
        }
        if case == "partial binding" {
            assert!(rust.receipt.is_none() && rust.binding.is_some());
        }
        println!("{case}: exit {}", rust.command.status);
    }
    fs::remove_dir_all(dir).unwrap();
}
