use std::{env, fs, path::PathBuf, process::Command};

fn main() {
    println!("cargo:rerun-if-env-changed=RUSTC");
    let compiler = env::var_os("RUSTC").expect("Cargo provides RUSTC");
    let identity = Command::new(compiler)
        .arg("-vV")
        .output()
        .expect("query the compiler used by Cargo");
    assert!(identity.status.success(), "rustc -vV failed");
    let out = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo provides OUT_DIR"));
    fs::write(out.join("build-rustc.txt"), identity.stdout).expect("record compiler identity");
}
