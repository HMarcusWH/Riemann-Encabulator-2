//! Host-side replay of the public, caller-workspace elimination API.
use std::fmt::Display;
use std::io::{self, BufRead};

use riemann_encabulator::elimination::{
    check_rank_certificate, determinant_2048_with_workspace, determinant_with_workspace,
    determinant_workspace_size, is_nonsingular_with_workspace, rank_with_certificate,
    rank_workspace_size, EliminationError, RankVerdict, RankWorkspace, Stage,
};
use riemann_encabulator::integer2048::Integer2048;
use riemann_encabulator::wide::{Rational128, Rational128Matrix};

fn fraction(text: &str) -> Rational128 {
    let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
    Rational128::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn csv(values: &[impl Display]) -> String {
    if values.is_empty() {
        return "-".to_owned();
    }
    values
        .iter()
        .map(ToString::to_string)
        .collect::<Vec<_>>()
        .join(",")
}

fn determinant(name: &str, matrix: Rational128Matrix<'_>) -> String {
    if matrix.rows() != matrix.cols() {
        return "-".to_owned();
    }
    let needed = determinant_workspace_size(matrix.rows()).unwrap();
    let mut limbs = vec![Integer2048::ZERO; needed];
    let determinant = determinant_2048_with_workspace(matrix, &mut limbs)
        .unwrap()
        .to_string();
    let mut integers = vec![0; needed];
    let native = determinant_with_workspace(matrix, &mut integers);
    match name {
        "separate-determinant-width" => assert_eq!(
            native,
            Err(EliminationError::Capacity(Stage::DeterminantRecovery))
        ),
        "hilbert-32" => assert!(matches!(native, Err(EliminationError::Capacity(_)))),
        _ => assert_eq!(native.unwrap().to_string(), determinant),
    }
    determinant
}

fn main() -> io::Result<()> {
    for input in io::stdin().lock().lines() {
        let input = input?;
        let fields: Vec<_> = input.split('\t').collect();
        let [name, rows, cols, values] = fields[..] else {
            panic!("wrong fixture framing")
        };
        let entries = if values == "-" {
            Vec::new()
        } else {
            values.split(',').map(fraction).collect()
        };
        let matrix =
            Rational128Matrix::new(rows.parse().unwrap(), cols.parse().unwrap(), &entries).unwrap();
        let determinant = determinant(name, matrix);
        if name == "hilbert-32" {
            println!("{name}\t{determinant}");
            continue;
        }
        let needed = rank_workspace_size(matrix.rows(), matrix.cols()).unwrap();
        let mut integers = vec![0; needed.integers];
        let mut indices = vec![0; needed.indices];
        let mut rationals = vec![Rational128::ZERO; needed.rationals];
        let rank = rank_with_certificate(
            matrix,
            RankWorkspace {
                integers: &mut integers,
                indices: &mut indices,
                rationals: &mut rationals,
            },
        )
        .unwrap();
        let exact_rank = rank.rank();
        let mut minor = vec![Rational128::ZERO; exact_rank * exact_rank];
        assert_eq!(
            check_rank_certificate(matrix, rank, &mut minor),
            Ok(RankVerdict::Verified)
        );
        println!(
            "{name}\t{determinant}\t{exact_rank}\t{}\t{}\t{}",
            csv(rank.row_indices),
            csv(rank.column_indices),
            csv(rank.coefficients)
        );
        if matrix.rows() == matrix.cols() {
            assert_eq!(
                is_nonsingular_with_workspace(matrix, &mut integers),
                Ok(exact_rank == matrix.cols())
            );
        }
    }
    Ok(())
}
