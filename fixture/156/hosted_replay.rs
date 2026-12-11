use std::env;
use std::ffi::OsString;
use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::os::unix::fs::symlink;
use std::path::{Path, PathBuf};
use std::process::{self, Command};

const TOOLS: &[&str] = &["mktemp","uname","curl","shasum","chmod","mise","sh","readlink","chrono-pr","chrono-ci"];
const BOOT: &str = ".chrono-harness/ci/bootstrap.sh";
const CHECK: &str = ".chrono-harness/check-installation.sh";

fn mock(name: &str, args: &[String]) {
    let root = PathBuf::from(env::var_os("REPLAY_ROOT").unwrap());
    let mut trace = OpenOptions::new().create(true).append(true).open(root.join("calls")).unwrap();
    let operation = format!("{} {}",name,args.join(" "));
    writeln!(trace, "{operation}").unwrap();
    let failure = env::var("REPLAY_FAIL").unwrap_or_default();
    if operation == failure || name == failure {
        eprintln!("fixture error in {operation}");
        process::exit(42);
    }
    match name {
        "mktemp" => {
            assert_eq!(args[0],"-d");
            let template = Path::new(&args[1]);
            assert_eq!(template.file_name().unwrap(),"chrono-mise.XXXXXXXX");
            let stage = template.with_file_name("chrono-mise.stage001");
            fs::create_dir(&stage).unwrap();
            println!("{}", stage.display());
        }
        "uname" => match args[0].as_str() {
            "-s" => println!("{}",if failure=="platform" {"UnknownOS"} else if cfg!(target_os = "macos") {"Darwin"} else {"Linux"}),
            "-m" => println!("{}",if env::consts::ARCH=="aarch64" {"arm64"} else {env::consts::ARCH}),
            _ => panic!("unexpected uname arguments"),
        },
        "curl" => {
            let file = args.last().unwrap();
            fs::copy(env::current_exe().unwrap(),file).unwrap();
        }
        "shasum" => {
            let mut input=String::new();
            std::io::stdin().read_to_string(&mut input).unwrap();
            writeln!(trace, "stdin {input:?}").unwrap();
            println!("mise: OK");
        }
        "mise" if args[0]=="bin-paths" => println!("/installed/tools"),
        "mise" if args[0]=="trust" => println!("trusted"),
        "sh" => { assert_eq!(args, &[".chrono-harness/install-tools.sh"]); println!("installed"); }
        "readlink" => { if let Ok(path) = fs::read_link(&args[0]) {println!("{}",path.display())} else {process::exit(1)} }
        "chrono-pr" => println!("reminders"),
        "chrono-ci" => println!("verified"),
        "chmod" => {},
        _ => panic!("unexpected {operation}"),
    }
}

#[derive(Debug, PartialEq)]
struct Observation {
    code: Option<i32>, stdout: Vec<u8>, stderr: Vec<u8>, calls: Vec<u8>, paths: Vec<u8>, stage: bool
}

fn observe(root: &Path, sources: &Path, assets: &Path, entry: &str, case: &str) -> Observation {
    if root.exists() { fs::remove_dir_all(root).unwrap(); }
    fs::create_dir_all(root.join(".chrono-harness/ci")).unwrap();
    let tools = root.join("tools");
    fs::create_dir(&tools).unwrap();
    for name in TOOLS {
        if case != format!("missing-{name}") { symlink(env::current_exe().unwrap(), tools.join(name)).unwrap(); }
    }
    let ci = assets.join(".chrono-harness/ci");
    for name in ["seeds","launch-hosted.sh","installation-checks.json"] {
        symlink(ci.join(name),root.join(".chrono-harness/ci").join(name)).unwrap();
    }
    fs::copy(sources.join(entry),root.join(entry)).unwrap();
    if case!="missing-link" {symlink(if case=="wrong-link" {"other"} else {"CLAUDE.md"},root.join("AGENTS.md")).unwrap();}
    let mut cmd=Command::new("/bin/sh");
    cmd.current_dir(root).arg(entry).args(["ignored","two words"]).env_clear().env("PATH",&tools)
       .env("LC_ALL","C").env("REPLAY_ROOT",root).env("REPLAY_FAIL",case);
    if case!="no-temp" {cmd.env("RUNNER_TEMP",root);}
    if case!="no-path" {cmd.env("GITHUB_PATH",if case=="path-directory" {root.to_owned()} else {root.join("paths")});}
    let out = cmd.output().unwrap();
    Observation { code:out.status.code(),stdout:out.stdout,stderr:out.stderr,
        calls:fs::read(root.join("calls")).unwrap_or_default(),paths:fs::read(root.join("paths")).unwrap_or_default(),
        stage:root.join("chrono-mise.stage001/mise").is_file() }
}

fn main() {
    let argv:Vec<OsString>=env::args_os().collect();
    let name=Path::new(&argv[0]).file_name().unwrap().to_str().unwrap();
    if TOOLS.contains(&name) {
        mock(name,&env::args().skip(1).collect::<Vec<_>>());return;
    }
    let original=PathBuf::from(&argv[1]).canonicalize().unwrap();
    let candidate=PathBuf::from(&argv[2]).canonicalize().unwrap();
    let root=PathBuf::from(&argv[3]);
    assert!(root.is_absolute() && !root.exists(), "require a new private fixture path");
    let mut count=0;
    for (entry,cases) in [(BOOT,&["ok","no-temp","platform","mktemp","missing-mktemp","curl","missing-curl","shasum","chmod","mise trust","sh","missing-sh","no-path","path-directory","mise bin-paths"][..]),
          (CHECK,&["ok","missing-link","wrong-link","readlink","missing-readlink","chrono-pr","missing-chrono-pr","chrono-ci","missing-chrono-ci"][..])] {
        for case in cases {
            let old=observe(&root,&original,&candidate,entry,case);
            let new=observe(&root,&candidate,&candidate,entry,case);
            assert_eq!(old,new,"{entry} {case}");
            assert_eq!(old.code==Some(0),*case=="ok");
            println!("{entry} {case} exit {}",new.code.unwrap());
            count+=1;
        }
    }
    fs::remove_dir_all(root).unwrap();
    println!("{count} comparisons passed");
}
