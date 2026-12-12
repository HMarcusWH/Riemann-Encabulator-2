//! Host-only launcher used by the optional production-preview timing build.

use std::env;
use std::ffi::{OsStr, OsString};
use std::fs;
use std::path::PathBuf;
use std::process::{self, Command};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

const LOG: &str = "ENCABULATOR_PREVIEW_TIMING_LOG";
const LINKER: &str = "ENCABULATOR_PREVIEW_REAL_LINKER";
const PROXY: &str = "ENCABULATOR_PREVIEW_LINKER_PROXY";
const INVOCATION: &str = "ENCABULATOR_PREVIEW_RUSTC_INVOCATION";

fn invocation() -> String {
    let time = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();
    format!("{}-{time}", process::id())
}

fn record(filename: String, data: String) {
    if let Some(directory) = env::var_os(LOG) {
        if let Err(error) = fs::write(PathBuf::from(directory).join(filename), data) {
            eprintln!("could not record optional link timing: {error}");
        }
    }
}

fn execute(command: &mut Command) -> (i32, u128) {
    let started = Instant::now();
    let status = match command.status() {
        Ok(status) => status.code().unwrap_or(1),
        Err(error) => {
            eprintln!("could not start preview subprocess: {error}");
            1
        }
    };
    (status, started.elapsed().as_nanos())
}

fn argument<'a>(args: &'a [OsString], flag: &str) -> Option<&'a str> {
    args.iter().enumerate().find_map(|(index, arg)| {
        let arg = arg.to_str()?;
        if arg == flag {
            args.get(index + 1)?.to_str()
        } else {
            arg.strip_prefix(flag)?.strip_prefix('=')
        }
    })
}

fn bypasses_host_linker(args: &[OsString]) -> bool {
    if argument(args, "--target").is_some() {
        return true;
    }
    args.iter().enumerate().any(|(index, arg)| {
        let Some(arg) = arg.to_str() else { return true };
        let setting = if arg == "-C" || arg == "--codegen" {
            args.get(index + 1).and_then(|next| next.to_str())
        } else {
            arg.strip_prefix("-C")
                .or_else(|| arg.strip_prefix("--codegen="))
        };
        setting.is_some_and(|setting| {
            setting.starts_with("linker=")
                || setting.starts_with("linker-flavor=")
                || setting.starts_with("link-self-contained=")
        })
    })
}

fn run_compiler(compiler: OsString, args: Vec<OsString>) -> i32 {
    let mut command = Command::new(&compiler);
    command.args(&args);
    let Some(crate_name) = argument(&args, "--crate-name") else {
        return execute(&mut command).0;
    };
    let Some(emit) = argument(&args, "--emit") else {
        return execute(&mut command).0;
    };
    if argument(&args, "--print").is_some() {
        return execute(&mut command).0;
    }
    let id = invocation();
    let compiler_path = PathBuf::from(compiler);
    let compiler_name = if cfg!(windows) { "rustc.exe" } else { "rustc" };
    let proxy = env::var_os(PROXY).filter(|_| {
        compiler_path.file_name() == Some(OsStr::new(compiler_name)) && !bypasses_host_linker(&args)
    });
    let proxied = proxy.is_some();
    if let Some(proxy) = proxy {
        let mut flag = OsString::from("linker=");
        flag.push(proxy);
        command.arg("-C").arg(flag).env(INVOCATION, &id);
    }
    let (status, elapsed) = execute(&mut command);
    let role = if args.iter().any(|arg| arg == "--test") {
        "test"
    } else {
        argument(&args, "--crate-type").unwrap_or("unknown")
    };
    let needs_link = emit
        .split(',')
        .any(|kind| kind.split('=').next() == Some("link"))
        && role
            .split(',')
            .any(|kind| matches!(kind, "test" | "bin" | "dylib" | "cdylib" | "proc-macro"));
    record(
        format!("{id}.compiler"),
        format!("{crate_name}\t{role}\t{proxied}\t{needs_link}\t{status}\t{elapsed}\n"),
    );
    status
}

fn run_linker(compiler_id: OsString, args: impl Iterator<Item = OsString>) -> i32 {
    let Some(linker) = env::var_os(LINKER) else {
        eprintln!("missing original preview linker");
        return 1;
    };
    let (status, elapsed) = execute(Command::new(linker).args(args).env_remove(INVOCATION));
    record(
        format!("{}.{}.link", compiler_id.to_string_lossy(), invocation()),
        format!("{status}\t{elapsed}\n"),
    );
    status
}

fn main() {
    let mut args = env::args_os().skip(1);
    let status = if let Some(compiler_id) = env::var_os(INVOCATION) {
        run_linker(compiler_id, args)
    } else if let Some(compiler) = args.next() {
        run_compiler(compiler, args.collect())
    } else {
        1
    };
    process::exit(status);
}
