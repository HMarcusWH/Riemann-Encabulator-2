//! Compile the checkout's marked examples into a fixed dispatch table.
//! No path, source code, compiler, or command is supplied by an MCP request.
use std::collections::BTreeSet;
use std::fmt::Write;
use std::path::PathBuf;
use std::{env, fs};

fn markdown(file: &str) -> String {
    let path = PathBuf::from("../../..").join(file);
    println!("cargo:rerun-if-changed={}", path.display());
    fs::read_to_string(&path)
        .unwrap_or_else(|e| panic!("cannot read {}: {e}", path.display()))
        .replace("\r\n", "\n")
}

fn main() {
    let index = markdown("docs/COOKBOOK.md");
    let mut section = "";
    let mut ids = BTreeSet::new();
    let mut modules = String::new();
    let mut entries = String::new();
    for line in index.lines() {
        if let Some(title) = line.strip_prefix("## ") {
            section = title;
        }
        let Some(row) = line.strip_prefix("| [") else {
            continue;
        };
        let (task, rest) = row.split_once("](").expect("recipe task link");
        let (link, rest) = rest.split_once(") | `").expect("recipe column");
        let id = rest.strip_suffix("` |").expect("recipe id");
        assert!(ids.insert(id), "duplicate recipe {id}");
        let file = link.split('#').next().expect("guide path");
        let path = if file == "../README.md" {
            "README.md".to_string()
        } else {
            assert!(file.starts_with("guide/") && !file.contains(".."));
            format!("docs/{file}")
        };
        let page = markdown(&path);
        let marker = format!("<!-- recipe: {id} -->\n```rust\n");
        let (_, block) = page
            .split_once(&marker)
            .unwrap_or_else(|| panic!("missing recipe {id} in {path}"));
        let (source, rest) = block.split_once("\n```").expect("end of recipe");
        let expected = rest
            .trim_start()
            .strip_prefix("Expected output:\n\n```text\n")
            .and_then(|block| block.split_once("```"))
            .unwrap_or_else(|| panic!("missing expected output for {id}"))
            .0;

        // Keep the example's assertions, imports and error handling. Capture its
        // println! calls inside the module so native stdout remains one JSON value.
        let (imports, function) = source.split_once("fn main() -> ").expect("recipe main");
        let (returns, body) = function.split_once('{').expect("recipe body");
        let n = ids.len();
        writeln!(
            modules,
            r#"
            mod recipe{n} {{
                use enc_core as riemann_encabulator;
                {imports}
                fn main(output: &mut String) -> {returns} {{
                    use std::fmt::Write as _;
                    macro_rules! println {{
                        ($($arg:tt)*) => {{ writeln!(output, $($arg)*).expect("String write") }}
                    }}
                    {body}
                pub(super) fn replay() -> Result<String, String> {{
                    let mut output = String::new();
                    main(&mut output).map_err(|error| error.to_string())?;
                    Ok(output)
                }}
            }}"#
        )
        .unwrap();

        writeln!(
            entries,
            "Recipe {{ id: {id:?}, section: {section:?}, task: {task:?}, path: {path:?},
            source: {source:?}, expected: {expected:?}, replay: recipe{n}::replay }},"
        )
        .unwrap();
    }
    assert!(!ids.is_empty(), "cookbook index is empty");
    let out = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo build directory"));
    fs::write(
        out.join("cookbook.rs"),
        format!("{modules}\nstatic RECIPES: &[Recipe] = &[{entries}];\n"),
    )
    .expect("generated cookbook");
}
