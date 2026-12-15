use theorems::{conjecture, conjecture_on_support, verify, verify_minimal, Error};

fn main() -> Result<(), Error> {
    let y = [1, -1, 0].repeat(4);
    let matrix = [vec![0, 1], vec![-1, -1]];
    let output = [1, 0];
    let initial = [1, -1];
    let short = conjecture(&y, 4)?.expect("lowest degree");
    let sparse = conjecture_on_support(&y, &[0, 3])?.expect("given support");
    assert_eq!(short, [1, 1, 1]);
    assert_eq!(sparse, [-1, 0, 0, 1]);
    println!("{{");
    for (name, taps, comma) in [
        ("minimum_degree", short, ","),
        ("supplied_powers_0_3", sparse, ""),
    ] {
        let valid = verify(&matrix, &output, &initial, &taps)?;
        let minimal = verify_minimal(&matrix, &output, &initial, &taps)?;
        assert!(valid);
        assert_eq!(minimal, taps.len() == 3);
        let terms = taps.iter().filter(|&&a| a != 0).count();
        println!(
            r#"  "{name}": {{"taps": {taps:?}, "terms": {terms}, "verified": {valid}, "minimum_degree": {minimal}}}{comma}"#
        );
    }
    println!("}}");
    Ok(())
}
