//! Independent external-crate compile-time interface probes.
//! Static instantiation checks nominal types and argument/return shapes;
//! Rustdoc retains lifetime metadata for review.
use riemann_encabulator::{Error, certificate::Verdict, gram::{Gram2, RationalGram2}, interval::Interval, matrix::{Matrix, RationalMatrix}, rational::Rational, tree::Node};

#[test]
fn exported_signatures() {
    // API_SIGNATURE riemann_encabulator::basis::check_polynomial_constraints
    let _: fn(&[Rational], &[Rational], &[usize], &[Rational]) -> Result<bool,Error> = riemann_encabulator::basis::check_polynomial_constraints;
    // API_SIGNATURE riemann_encabulator::basis::coordinate_norm_squared
    let _: fn(RationalMatrix<'static>, &[Rational]) -> Result<Rational,Error> = riemann_encabulator::basis::coordinate_norm_squared;
    // API_SIGNATURE riemann_encabulator::block::assemble
    let _: fn(RationalMatrix<'static>, RationalMatrix<'static>, RationalMatrix<'static>, RationalMatrix<'static>, &mut [Rational]) -> Result<(),Error> = riemann_encabulator::block::assemble;
    // API_SIGNATURE riemann_encabulator::block::extract_into
    let _: fn(RationalMatrix<'static>, usize, usize, usize, usize, &mut [Rational]) -> Result<(),Error> = riemann_encabulator::block::extract_into;
    // API_SIGNATURE riemann_encabulator::certificate::verify_nonpositive_witness
    let _: fn(Matrix<'static>, &[i64]) -> Result<Verdict,Error> = riemann_encabulator::certificate::verify_nonpositive_witness;
    // API_SIGNATURE riemann_encabulator::certificate::verify_positive_factor
    let _: fn(Matrix<'static>, Matrix<'static>, i64) -> Result<Verdict,Error> = riemann_encabulator::certificate::verify_positive_factor;
    // API_SIGNATURE riemann_encabulator::certificate::verify_rational_nonpositive_witness
    let _: fn(RationalMatrix<'static>, &[Rational]) -> Result<Verdict,Error> = riemann_encabulator::certificate::verify_rational_nonpositive_witness;
    // API_SIGNATURE riemann_encabulator::certificate::verify_rational_positive_factor
    let _: fn(RationalMatrix<'static>, RationalMatrix<'static>, Rational) -> Result<Verdict,Error> = riemann_encabulator::certificate::verify_rational_positive_factor;
    // API_SIGNATURE riemann_encabulator::energy::rational_signed_energy
    let _: fn(&[Rational], &[Rational], &[Rational], Rational) -> Result<Rational,Error> = riemann_encabulator::energy::rational_signed_energy;
    // API_SIGNATURE riemann_encabulator::energy::rational_weighted_positive_square_sum
    let _: fn(&[Rational], &[Rational]) -> Result<Rational,Error> = riemann_encabulator::energy::rational_weighted_positive_square_sum;
    // API_SIGNATURE riemann_encabulator::energy::rational_weighted_square_sum
    let _: fn(&[Rational], &[Rational]) -> Result<Rational,Error> = riemann_encabulator::energy::rational_weighted_square_sum;
    // API_SIGNATURE riemann_encabulator::energy::weighted_positive_square_sum
    let _: fn(&[i64], &[i64]) -> Result<i128,Error> = riemann_encabulator::energy::weighted_positive_square_sum;
    // API_SIGNATURE riemann_encabulator::energy::weighted_square_sum
    let _: fn(&[i64], &[i64]) -> Result<i128,Error> = riemann_encabulator::energy::weighted_square_sum;
    // API_SIGNATURE riemann_encabulator::gram::Gram2::determinant
    let _: fn(Gram2) -> Result<i128,Error> = riemann_encabulator::gram::Gram2::determinant;
    // API_SIGNATURE riemann_encabulator::gram::RationalGram2::determinant
    let _: fn(RationalGram2) -> Result<Rational,Error> = riemann_encabulator::gram::RationalGram2::determinant;
    // API_SIGNATURE riemann_encabulator::gram::rational_nonnegative_gram_determinant
    let _: fn(&[Rational], &[Rational], &[Rational]) -> Result<Rational,Error> = riemann_encabulator::gram::rational_nonnegative_gram_determinant;
    // API_SIGNATURE riemann_encabulator::gram::rational_ordered_minors
    let _: fn(&[Rational], &[Rational], &[Rational]) -> Result<Rational,Error> = riemann_encabulator::gram::rational_ordered_minors;
    // API_SIGNATURE riemann_encabulator::gram::rational_weighted_gram
    let _: fn(&[Rational], &[Rational], &[Rational]) -> Result<RationalGram2,Error> = riemann_encabulator::gram::rational_weighted_gram;
    // API_SIGNATURE riemann_encabulator::gram::rational_weighted_inner_product
    let _: fn(&[Rational], &[Rational], &[Rational]) -> Result<Rational,Error> = riemann_encabulator::gram::rational_weighted_inner_product;
    // API_SIGNATURE riemann_encabulator::gram::weighted_gram
    let _: fn(&[i64], &[i64], &[i64]) -> Result<Gram2,Error> = riemann_encabulator::gram::weighted_gram;
    // API_SIGNATURE riemann_encabulator::gram::weighted_inner_product
    let _: fn(&[i64], &[i64], &[i64]) -> Result<i128,Error> = riemann_encabulator::gram::weighted_inner_product;
    // API_SIGNATURE riemann_encabulator::interval::Interval::checked_add
    let _: fn(Interval, Interval) -> Result<Interval,Error> = riemann_encabulator::interval::Interval::checked_add;
    // API_SIGNATURE riemann_encabulator::interval::Interval::checked_div
    let _: fn(Interval, Interval) -> Result<Interval,Error> = riemann_encabulator::interval::Interval::checked_div;
    // API_SIGNATURE riemann_encabulator::interval::Interval::checked_mul
    let _: fn(Interval, Interval) -> Result<Interval,Error> = riemann_encabulator::interval::Interval::checked_mul;
    // API_SIGNATURE riemann_encabulator::interval::Interval::checked_sub
    let _: fn(Interval, Interval) -> Result<Interval,Error> = riemann_encabulator::interval::Interval::checked_sub;
    // API_SIGNATURE riemann_encabulator::interval::Interval::contains
    let _: fn(Interval, Rational) -> bool = riemann_encabulator::interval::Interval::contains;
    // API_SIGNATURE riemann_encabulator::interval::Interval::lower
    let _: fn(Interval) -> Rational = riemann_encabulator::interval::Interval::lower;
    // API_SIGNATURE riemann_encabulator::interval::Interval::new
    let _: fn(Rational, Rational) -> Result<Interval,Error> = riemann_encabulator::interval::Interval::new;
    // API_SIGNATURE riemann_encabulator::interval::Interval::point
    let _: fn(Rational) -> Interval = riemann_encabulator::interval::Interval::point;
    // API_SIGNATURE riemann_encabulator::interval::Interval::upper
    let _: fn(Interval) -> Rational = riemann_encabulator::interval::Interval::upper;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::cols
    let _: fn(Matrix<'static>) -> usize = riemann_encabulator::matrix::Matrix::<'static>::cols;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::get
    let _: fn(Matrix<'static>, usize, usize) -> Option<i64> = riemann_encabulator::matrix::Matrix::<'static>::get;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::is_symmetric
    let _: fn(Matrix<'static>) -> bool = riemann_encabulator::matrix::Matrix::<'static>::is_symmetric;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::new
    let _: fn(usize, usize, &'static [i64]) -> Result<Matrix<'static>,Error> = riemann_encabulator::matrix::Matrix::<'static>::new;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::quadratic
    let _: fn(Matrix<'static>, &[i64]) -> Result<i128,Error> = riemann_encabulator::matrix::Matrix::<'static>::quadratic;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::row
    let _: fn(Matrix<'static>, usize) -> Option<&'static [i64]> = riemann_encabulator::matrix::Matrix::<'static>::row;
    // API_SIGNATURE riemann_encabulator::matrix::Matrix::rows
    let _: fn(Matrix<'static>) -> usize = riemann_encabulator::matrix::Matrix::<'static>::rows;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::cols
    let _: fn(RationalMatrix<'static>) -> usize = riemann_encabulator::matrix::RationalMatrix::<'static>::cols;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::get
    let _: fn(RationalMatrix<'static>, usize, usize) -> Option<Rational> = riemann_encabulator::matrix::RationalMatrix::<'static>::get;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::is_symmetric
    let _: fn(RationalMatrix<'static>) -> bool = riemann_encabulator::matrix::RationalMatrix::<'static>::is_symmetric;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::mul_into
    let _: fn(RationalMatrix<'static>, RationalMatrix<'static>, &mut [Rational]) -> Result<(),Error> = riemann_encabulator::matrix::RationalMatrix::<'static>::mul_into;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::new
    let _: fn(usize, usize, &'static [Rational]) -> Result<RationalMatrix<'static>,Error> = riemann_encabulator::matrix::RationalMatrix::<'static>::new;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::quadratic
    let _: fn(RationalMatrix<'static>, &[Rational]) -> Result<Rational,Error> = riemann_encabulator::matrix::RationalMatrix::<'static>::quadratic;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::rows
    let _: fn(RationalMatrix<'static>) -> usize = riemann_encabulator::matrix::RationalMatrix::<'static>::rows;
    // API_SIGNATURE riemann_encabulator::matrix::RationalMatrix::transpose
    let _: fn(RationalMatrix<'static>) -> RationalMatrix<'static> = riemann_encabulator::matrix::RationalMatrix::<'static>::transpose;
    // API_SIGNATURE riemann_encabulator::numeric::add
    let _: fn(i128, i128) -> Result<i128,Error> = riemann_encabulator::numeric::add;
    // API_SIGNATURE riemann_encabulator::numeric::dot
    let _: fn(&[i64], &[i64]) -> Result<i128,Error> = riemann_encabulator::numeric::dot;
    // API_SIGNATURE riemann_encabulator::numeric::mul
    let _: fn(i128, i128) -> Result<i128,Error> = riemann_encabulator::numeric::mul;
    // API_SIGNATURE riemann_encabulator::numeric::rational_dot
    let _: fn(&[Rational], &[Rational]) -> Result<Rational,Error> = riemann_encabulator::numeric::rational_dot;
    // API_SIGNATURE riemann_encabulator::numeric::square
    let _: fn(i128) -> Result<i128,Error> = riemann_encabulator::numeric::square;
    // API_SIGNATURE riemann_encabulator::numeric::sub
    let _: fn(i128, i128) -> Result<i128,Error> = riemann_encabulator::numeric::sub;
    // API_SIGNATURE riemann_encabulator::polynomial::add_into
    let _: fn(&[Rational], &[Rational], &mut [Rational]) -> Result<(),Error> = riemann_encabulator::polynomial::add_into;
    // API_SIGNATURE riemann_encabulator::polynomial::degree
    let _: fn(&[Rational]) -> Option<usize> = riemann_encabulator::polynomial::degree;
    // API_SIGNATURE riemann_encabulator::polynomial::derivative_into
    let _: fn(&[Rational], &mut [Rational]) -> Result<(),Error> = riemann_encabulator::polynomial::derivative_into;
    // API_SIGNATURE riemann_encabulator::polynomial::evaluate
    let _: fn(&[Rational], Rational) -> Result<Rational,Error> = riemann_encabulator::polynomial::evaluate;
    // API_SIGNATURE riemann_encabulator::polynomial::evaluate_derivative
    let _: fn(&[Rational], usize, Rational) -> Result<Rational,Error> = riemann_encabulator::polynomial::evaluate_derivative;
    // API_SIGNATURE riemann_encabulator::polynomial::interpolate_into
    let _: fn(&[Rational], &[Rational], &mut [Rational], &mut [Rational]) -> Result<(),Error> = riemann_encabulator::polynomial::interpolate_into;
    // API_SIGNATURE riemann_encabulator::polynomial::multiply_into
    let _: fn(&[Rational], &[Rational], &mut [Rational]) -> Result<(),Error> = riemann_encabulator::polynomial::multiply_into;
    // API_SIGNATURE riemann_encabulator::rational::Rational::checked_add
    let _: fn(Rational, Rational) -> Result<Rational,Error> = riemann_encabulator::rational::Rational::checked_add;
    // API_SIGNATURE riemann_encabulator::rational::Rational::checked_div
    let _: fn(Rational, Rational) -> Result<Rational,Error> = riemann_encabulator::rational::Rational::checked_div;
    // API_SIGNATURE riemann_encabulator::rational::Rational::checked_mul
    let _: fn(Rational, Rational) -> Result<Rational,Error> = riemann_encabulator::rational::Rational::checked_mul;
    // API_SIGNATURE riemann_encabulator::rational::Rational::checked_neg
    let _: fn(Rational) -> Result<Rational,Error> = riemann_encabulator::rational::Rational::checked_neg;
    // API_SIGNATURE riemann_encabulator::rational::Rational::checked_sub
    let _: fn(Rational, Rational) -> Result<Rational,Error> = riemann_encabulator::rational::Rational::checked_sub;
    // API_SIGNATURE riemann_encabulator::rational::Rational::denominator
    let _: fn(Rational) -> i64 = riemann_encabulator::rational::Rational::denominator;
    // API_SIGNATURE riemann_encabulator::rational::Rational::from_integer
    let _: fn(i64) -> Rational = riemann_encabulator::rational::Rational::from_integer;
    // API_SIGNATURE riemann_encabulator::rational::Rational::new
    let _: fn(i64, i64) -> Result<Rational,Error> = riemann_encabulator::rational::Rational::new;
    // API_SIGNATURE riemann_encabulator::rational::Rational::numerator
    let _: fn(Rational) -> i64 = riemann_encabulator::rational::Rational::numerator;
    // API_SIGNATURE riemann_encabulator::schur::check_response
    let _: fn(RationalMatrix<'static>, RationalMatrix<'static>, RationalMatrix<'static>) -> Result<bool,Error> = riemann_encabulator::schur::check_response;
    // API_SIGNATURE riemann_encabulator::schur::check_schur_complement
    let _: fn(RationalMatrix<'static>, RationalMatrix<'static>, RationalMatrix<'static>, RationalMatrix<'static>, RationalMatrix<'static>) -> Result<bool,Error> = riemann_encabulator::schur::check_schur_complement;
    // API_SIGNATURE riemann_encabulator::tree::can_cover
    let _: fn(&[Node], Rational, usize, &mut [usize], &mut [Rational]) -> Result<bool,Error> = riemann_encabulator::tree::can_cover;
    // API_SIGNATURE riemann_encabulator::tree::has_high_path
    let _: fn(&[Node], Rational, usize, &mut [usize], &mut [Rational]) -> Result<bool,Error> = riemann_encabulator::tree::has_high_path;
    // API_SIGNATURE riemann_encabulator::tree::validate
    let _: fn(&[Node], &mut [usize]) -> Result<(),Error> = riemann_encabulator::tree::validate;
    // API_SIGNATURE riemann_encabulator::tree::value
    let _: fn(&[Node], usize, &mut [usize], &mut [Rational]) -> Result<Rational,Error> = riemann_encabulator::tree::value;
    let _: Rational = Rational::ZERO;
    let _: Rational = Rational::ONE;
}

#[test]
fn exported_traits() {
    // API_TRAIT riemann_encabulator::certificate::Verdict [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::certificate::Verdict>(); }
    // API_TRAIT riemann_encabulator::certificate::Verdict [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::certificate::Verdict>(); }
    // API_TRAIT riemann_encabulator::certificate::Verdict [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::certificate::Verdict>(); }
    // API_TRAIT riemann_encabulator::certificate::Verdict [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::certificate::Verdict>(); }
    // API_TRAIT riemann_encabulator::certificate::Verdict [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::certificate::Verdict>(); }
    // API_TRAIT riemann_encabulator::Error [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::Error [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::Error [core::error::Error]
    { fn check<T: core::error::Error>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::Error [core::fmt::Display]
    { fn check<T: core::fmt::Display>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::Error [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::Error [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::Error [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::Error>(); }
    // API_TRAIT riemann_encabulator::gram::Gram2 [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::gram::Gram2>(); }
    // API_TRAIT riemann_encabulator::gram::Gram2 [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::gram::Gram2>(); }
    // API_TRAIT riemann_encabulator::gram::Gram2 [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::gram::Gram2>(); }
    // API_TRAIT riemann_encabulator::gram::Gram2 [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::gram::Gram2>(); }
    // API_TRAIT riemann_encabulator::gram::Gram2 [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::gram::Gram2>(); }
    // API_TRAIT riemann_encabulator::gram::RationalGram2 [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::gram::RationalGram2>(); }
    // API_TRAIT riemann_encabulator::gram::RationalGram2 [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::gram::RationalGram2>(); }
    // API_TRAIT riemann_encabulator::gram::RationalGram2 [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::gram::RationalGram2>(); }
    // API_TRAIT riemann_encabulator::gram::RationalGram2 [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::gram::RationalGram2>(); }
    // API_TRAIT riemann_encabulator::gram::RationalGram2 [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::gram::RationalGram2>(); }
    // API_TRAIT riemann_encabulator::interval::Interval [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::interval::Interval>(); }
    // API_TRAIT riemann_encabulator::interval::Interval [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::interval::Interval>(); }
    // API_TRAIT riemann_encabulator::interval::Interval [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::interval::Interval>(); }
    // API_TRAIT riemann_encabulator::interval::Interval [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::interval::Interval>(); }
    // API_TRAIT riemann_encabulator::interval::Interval [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::interval::Interval>(); }
    // API_TRAIT riemann_encabulator::matrix::Matrix [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::matrix::Matrix<'static>>(); }
    // API_TRAIT riemann_encabulator::matrix::Matrix [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::matrix::Matrix<'static>>(); }
    // API_TRAIT riemann_encabulator::matrix::Matrix [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::matrix::Matrix<'static>>(); }
    // API_TRAIT riemann_encabulator::matrix::RationalMatrix [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::matrix::RationalMatrix<'static>>(); }
    // API_TRAIT riemann_encabulator::matrix::RationalMatrix [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::matrix::RationalMatrix<'static>>(); }
    // API_TRAIT riemann_encabulator::matrix::RationalMatrix [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::matrix::RationalMatrix<'static>>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [core::fmt::Display]
    { fn check<T: core::fmt::Display>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [Hash]
    { fn check<T: core::hash::Hash>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [Ord]
    { fn check<T: core::cmp::Ord>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::rational::Rational [PartialOrd]
    { fn check<T: core::cmp::PartialOrd>() {} check::<riemann_encabulator::rational::Rational>(); }
    // API_TRAIT riemann_encabulator::tree::Node [Clone]
    { fn check<T: core::clone::Clone>() {} check::<riemann_encabulator::tree::Node>(); }
    // API_TRAIT riemann_encabulator::tree::Node [Copy]
    { fn check<T: core::marker::Copy>() {} check::<riemann_encabulator::tree::Node>(); }
    // API_TRAIT riemann_encabulator::tree::Node [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<riemann_encabulator::tree::Node>(); }
    // API_TRAIT riemann_encabulator::tree::Node [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<riemann_encabulator::tree::Node>(); }
    // API_TRAIT riemann_encabulator::tree::Node [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<riemann_encabulator::tree::Node>(); }
}

#[test]
fn exported_fields_and_variants() {
    let Gram2 { aa, ab, bb } = Gram2 { aa: 1, ab: 2, bb: 3 };
    let _: (i128, i128, i128) = (aa, ab, bb);
    let RationalGram2 { aa, ab, bb } = RationalGram2 { aa: Rational::ONE, ab: Rational::ZERO, bb: Rational::ONE };
    let _: (Rational, Rational, Rational) = (aa, ab, bb);
    let node = Node::Fork { cost: Rational::ZERO, left: 1, right: 2 };
    match node { Node::Fork { cost, left, right } => { let _: (Rational, usize, usize) = (cost, left, right); }, Node::Leaf(cost) => { let _: Rational = cost; } }
    let _ = match Error::Overflow { Error::Overflow => 0, Error::InvalidDomain => 1, Error::DimensionMismatch => 2 };
    let _ = match Verdict::Certified { Verdict::Certified => 0, Verdict::Refuted => 1, Verdict::Inconclusive => 2 };
}

#[test]
fn non_static_borrows() {
    let a = [1_i64];
    let m = Matrix::new(1, 1, &a).unwrap();
    assert_eq!(m.row(0), Some(&a[..]));
    let a = [Rational::ONE];
    let b = [Rational::ONE];
    let mut out = [Rational::ZERO];
    let m = RationalMatrix::new(1, 1, &a).unwrap();
    m.mul_into(RationalMatrix::new(1, 1, &b).unwrap(), &mut out).unwrap();
    assert_eq!(out, a);
}

use riemann_encabulator::{
    accumulate::Rational128Accumulator,
    scaled_certificate::{verify_scaled_wide_positive_factor, verify_wide_positive_factor},
    wide::{Rational128, Rational128Matrix, WideError},
};

#[test]
fn p16_exported_signatures() {
    // API_SIGNATURE riemann_encabulator::accumulate::Rational128Accumulator::add
    let _: fn(&mut Rational128Accumulator, Rational128) -> Result<(), WideError> =
        Rational128Accumulator::add;
    // API_SIGNATURE riemann_encabulator::accumulate::Rational128Accumulator::denominator
    let _: fn(Rational128Accumulator) -> i128 = Rational128Accumulator::denominator;
    // API_SIGNATURE riemann_encabulator::accumulate::Rational128Accumulator::finish
    let _: fn(Rational128Accumulator) -> Result<Rational128, WideError> =
        Rational128Accumulator::finish;
    // API_SIGNATURE riemann_encabulator::accumulate::Rational128Accumulator::new
    let _: fn() -> Rational128Accumulator = Rational128Accumulator::new;
    // API_SIGNATURE riemann_encabulator::accumulate::Rational128Accumulator::sub
    let _: fn(&mut Rational128Accumulator, Rational128) -> Result<(), WideError> =
        Rational128Accumulator::sub;
    // API_SIGNATURE riemann_encabulator::accumulate::Rational128Accumulator::with_denominator
    let _: fn(i128) -> Result<Rational128Accumulator, WideError> =
        Rational128Accumulator::with_denominator;
    // API_SIGNATURE riemann_encabulator::scaled_certificate::verify_scaled_wide_positive_factor
    let _: fn(
        Rational128Matrix<'_>,
        Rational128Matrix<'_>,
        Rational128,
        i128,
        Rational128Matrix<'_>,
        Rational128Matrix<'_>,
        i128,
    ) -> Result<Verdict, WideError> = verify_scaled_wide_positive_factor;
    // API_SIGNATURE riemann_encabulator::scaled_certificate::verify_wide_positive_factor
    let _: fn(Rational128Matrix<'_>, Rational128Matrix<'_>, Rational128) -> Result<Verdict, WideError> =
        verify_wide_positive_factor;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::checked_add
    let _: fn(Rational128, Rational128) -> Result<Rational128, WideError> = Rational128::checked_add;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::checked_div
    let _: fn(Rational128, Rational128) -> Result<Rational128, WideError> = Rational128::checked_div;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::checked_mul
    let _: fn(Rational128, Rational128) -> Result<Rational128, WideError> = Rational128::checked_mul;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::checked_neg
    let _: fn(Rational128) -> Result<Rational128, WideError> = Rational128::checked_neg;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::checked_sub
    let _: fn(Rational128, Rational128) -> Result<Rational128, WideError> = Rational128::checked_sub;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::denominator
    let _: fn(Rational128) -> i128 = Rational128::denominator;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::from_i128
    let _: fn(i128) -> Rational128 = Rational128::from_i128;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::new
    let _: fn(i128, i128) -> Result<Rational128, WideError> = Rational128::new;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::numerator
    let _: fn(Rational128) -> i128 = Rational128::numerator;
    // API_SIGNATURE riemann_encabulator::wide::Rational128::try_into_rational
    let _: fn(Rational128) -> Result<Rational, WideError> = Rational128::try_into_rational;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::cols
    let _: fn(Rational128Matrix<'static>) -> usize = Rational128Matrix::cols;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::get
    let _: fn(Rational128Matrix<'static>, usize, usize) -> Option<Rational128> =
        Rational128Matrix::get;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::is_symmetric
    let _: fn(Rational128Matrix<'static>) -> bool = Rational128Matrix::is_symmetric;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::new
    let _: fn(usize, usize, &'static [Rational128])
        -> Result<Rational128Matrix<'static>, WideError> = Rational128Matrix::new;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::quadratic
    let _: fn(Rational128Matrix<'static>, &[Rational128]) -> Result<Rational128, WideError> =
        Rational128Matrix::quadratic;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::rows
    let _: fn(Rational128Matrix<'static>) -> usize = Rational128Matrix::rows;
    // API_SIGNATURE riemann_encabulator::wide::Rational128Matrix::transpose
    let _: fn(Rational128Matrix<'static>) -> Rational128Matrix<'static> = Rational128Matrix::transpose;
}

#[test]
fn p16_exported_traits() {
    fn clone<T: Clone>() {}
    fn copy<T: Copy>() {}
    fn debug<T: core::fmt::Debug>() {}
    fn default<T: Default>() {}
    fn display<T: core::fmt::Display>() {}
    fn eq<T: Eq>() {}
    fn error<T: core::error::Error>() {}
    fn from_legacy<T: From<Rational>>() {}
    fn ord<T: Ord>() {}
    fn partial_eq<T: PartialEq>() {}
    fn partial_ord<T: PartialOrd>() {}

    // API_TRAIT riemann_encabulator::accumulate::Rational128Accumulator [Clone]
    clone::<Rational128Accumulator>();
    // API_TRAIT riemann_encabulator::accumulate::Rational128Accumulator [Copy]
    copy::<Rational128Accumulator>();
    // API_TRAIT riemann_encabulator::accumulate::Rational128Accumulator [Debug]
    debug::<Rational128Accumulator>();
    // API_TRAIT riemann_encabulator::accumulate::Rational128Accumulator [Default]
    default::<Rational128Accumulator>();
    // API_TRAIT riemann_encabulator::accumulate::Rational128Accumulator [Eq]
    eq::<Rational128Accumulator>();
    // API_TRAIT riemann_encabulator::accumulate::Rational128Accumulator [PartialEq]
    partial_eq::<Rational128Accumulator>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [Clone]
    clone::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [Copy]
    copy::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [Debug]
    debug::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [Eq]
    eq::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [From<Rational>]
    from_legacy::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [Ord]
    ord::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [PartialEq]
    partial_eq::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [PartialOrd]
    partial_ord::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128 [core::fmt::Display]
    display::<Rational128>();
    // API_TRAIT riemann_encabulator::wide::Rational128Matrix [Clone]
    clone::<Rational128Matrix<'static>>();
    // API_TRAIT riemann_encabulator::wide::Rational128Matrix [Copy]
    copy::<Rational128Matrix<'static>>();
    // API_TRAIT riemann_encabulator::wide::Rational128Matrix [Debug]
    debug::<Rational128Matrix<'static>>();
    // API_TRAIT riemann_encabulator::wide::WideError [Clone]
    clone::<WideError>();
    // API_TRAIT riemann_encabulator::wide::WideError [Copy]
    copy::<WideError>();
    // API_TRAIT riemann_encabulator::wide::WideError [Debug]
    debug::<WideError>();
    // API_TRAIT riemann_encabulator::wide::WideError [Eq]
    eq::<WideError>();
    // API_TRAIT riemann_encabulator::wide::WideError [PartialEq]
    partial_eq::<WideError>();
    // API_TRAIT riemann_encabulator::wide::WideError [core::error::Error]
    error::<WideError>();
    // API_TRAIT riemann_encabulator::wide::WideError [core::fmt::Display]
    display::<WideError>();
}

#[test]
fn p16_exported_constants_and_variants() {
    const ZERO: Rational128 = Rational128::ZERO;
    const ONE: Rational128 = Rational128::ONE;
    const COMPONENTS: (i128, i128, i128, i128) = (
        ZERO.numerator(),
        ZERO.denominator(),
        ONE.numerator(),
        ONE.denominator(),
    );
    assert_eq!(COMPONENTS, (0, 1, 1, 1));
    let _ = match WideError::Overflow {
        WideError::DimensionMismatch => 0,
        WideError::DivisionByZero => 1,
        WideError::InvalidDomain => 2,
        WideError::InvalidScaling => 3,
        WideError::NonPositiveDenominator => 4,
        WideError::Overflow => 5,
    };
}

#[test]
fn p16_non_static_borrows() -> Result<(), WideError> {
    let entries = [Rational128::ONE, Rational128::ZERO];
    let row = Rational128Matrix::new(1, 2, &entries)?;
    let column = row.transpose();
    assert_eq!((column.rows(), column.cols()), (2, 1));
    assert_eq!(column.get(0, 0), Some(entries[0]));
    let square_entries = [Rational128::from_i128(3)];
    let square = Rational128Matrix::new(1, 1, &square_entries)?;
    assert_eq!(square.quadratic(&[Rational128::ONE])?, square_entries[0]);
    Ok(())
}

#[test]
fn p19_exported_signatures() {
    use riemann_encabulator::{
        hermite, jets, moments,
        wide::{Rational128, WideError},
    };

    // API_SIGNATURE riemann_encabulator::moments::centered_moment
    let _: fn(&[Rational128], usize) -> Result<Rational128, WideError> = moments::centered_moment;
    // API_SIGNATURE riemann_encabulator::moments::moments_into
    let _: fn(&[Rational128], &mut [Rational128]) -> Result<(), WideError> = moments::moments_into;
    // API_SIGNATURE riemann_encabulator::moments::boundary_flat_project_into
    let _: fn(&[Rational128], &mut [Rational128]) -> Result<(), WideError> = moments::boundary_flat_project_into;
    // API_SIGNATURE riemann_encabulator::moments::check_boundary_flat
    let _: fn(&[Rational128]) -> Result<bool, WideError> = moments::check_boundary_flat;
    // API_SIGNATURE riemann_encabulator::moments::check_projection_result
    let _: fn(&[Rational128], &[Rational128]) -> Result<bool, WideError> = moments::check_projection_result;
    // API_SIGNATURE riemann_encabulator::jets::normalized_jets_into
    let _: fn(&[Rational128], Rational128, &mut [Rational128]) -> Result<(), WideError> = jets::normalized_jets_into;
    // API_SIGNATURE riemann_encabulator::jets::jet_product_into
    let _: fn(&[Rational128], &[Rational128], &mut [Rational128]) -> Result<(), WideError> = jets::jet_product_into;
    // API_SIGNATURE riemann_encabulator::jets::ordinary_derivative_to_jet
    let _: fn(Rational128, usize) -> Result<Rational128, WideError> = jets::ordinary_derivative_to_jet;
    // API_SIGNATURE riemann_encabulator::hermite::hermite_interpolate_into
    let _: fn(&[Rational128], &[usize], &[Rational128], &mut [Rational128], &mut [Rational128]) -> Result<(), WideError> =
        hermite::hermite_interpolate_into;
    // API_SIGNATURE riemann_encabulator::hermite::check_hermite_interpolation
    let _: fn(&[Rational128], &[usize], &[Rational128], &[Rational128], &mut [Rational128]) -> Result<bool, WideError> =
        hermite::check_hermite_interpolation;
    // API_SIGNATURE riemann_encabulator::hermite::normalized_confluent_det
    let _: fn(&[Rational128], &[usize]) -> Result<Rational128, WideError> = hermite::normalized_confluent_det;
}

#[test]
fn p20b_exported_signatures_and_types() {
    use riemann_encabulator::{
        elimination::{EliminationError, RankCertificate},
        solve::{self, LinearSystem, SolveError, SolveOutcome},
        wide::{Rational128, Rational128Matrix, WideError},
    };

    // API_SIGNATURE riemann_encabulator::solve::prepare_linear_system
    let _: for<'a> fn(
        Rational128Matrix<'a>,
        RankCertificate<'a>,
        &'a mut [Rational128],
        &'a mut [usize],
    ) -> Result<LinearSystem<'a>, SolveError> = solve::prepare_linear_system;
    // API_SIGNATURE riemann_encabulator::solve::LinearSystem::rank
    let _: fn(&LinearSystem<'static>) -> usize = LinearSystem::rank;
    const fn rank(plan: &LinearSystem<'_>) -> usize {
        plan.rank()
    }
    let _: fn(&LinearSystem<'_>) -> usize = rank;
    // API_SIGNATURE riemann_encabulator::solve::solve_into
    let _: fn(
        &LinearSystem<'_>,
        &[Rational128],
        &mut [Rational128],
        &mut [Rational128],
        &mut [Rational128],
    ) -> Result<SolveOutcome, SolveError> = solve::solve_into;
    // API_SIGNATURE riemann_encabulator::solve::check_solution
    let _: fn(Rational128Matrix<'_>, &[Rational128], &[Rational128]) -> Result<bool, SolveError> =
        solve::check_solution;
    // API_SIGNATURE riemann_encabulator::solve::check_inconsistency_witness
    let _: fn(Rational128Matrix<'_>, &[Rational128], &[Rational128]) -> Result<bool, SolveError> =
        solve::check_inconsistency_witness;
    // API_SIGNATURE riemann_encabulator::solve::nullspace_basis_into
    let _: fn(&LinearSystem<'_>, &mut [Rational128]) -> Result<(), SolveError> =
        solve::nullspace_basis_into;
    // API_SIGNATURE riemann_encabulator::solve::check_kernel_basis
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &mut [Rational128],
        &mut [usize],
    ) -> Result<bool, SolveError> = solve::check_kernel_basis;

    // API_TRAIT riemann_encabulator::solve::SolveError [Clone]
    { fn check<T: Clone>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [Copy]
    { fn check<T: Copy>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [Eq]
    { fn check<T: Eq>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [PartialEq]
    { fn check<T: PartialEq>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [core::error::Error]
    { fn check<T: core::error::Error>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [core::fmt::Display]
    { fn check<T: core::fmt::Display>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [From<WideError>]
    { fn check<T: From<WideError>>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveError [From<EliminationError>]
    { fn check<T: From<EliminationError>>() {} check::<SolveError>(); }
    // API_TRAIT riemann_encabulator::solve::SolveOutcome [Clone]
    { fn check<T: Clone>() {} check::<SolveOutcome>(); }
    // API_TRAIT riemann_encabulator::solve::SolveOutcome [Copy]
    { fn check<T: Copy>() {} check::<SolveOutcome>(); }
    // API_TRAIT riemann_encabulator::solve::SolveOutcome [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<SolveOutcome>(); }
    // API_TRAIT riemann_encabulator::solve::SolveOutcome [Eq]
    { fn check<T: Eq>() {} check::<SolveOutcome>(); }
    // API_TRAIT riemann_encabulator::solve::SolveOutcome [PartialEq]
    { fn check<T: PartialEq>() {} check::<SolveOutcome>(); }

    let _: SolveOutcome = SolveOutcome::Consistent;
    let _: SolveOutcome = SolveOutcome::Inconsistent;
    let _: SolveError = SolveError::DimensionMismatch;
    let _: SolveError = SolveError::RankCertificateRejected;
    let _: fn(WideError) -> SolveError = SolveError::Arithmetic;
    let _: fn(EliminationError) -> SolveError = SolveError::Elimination;
}

#[test]
fn p20a_exported_signatures() {
    use riemann_encabulator::{
        elimination::{
            self, Determinant2048, EliminationError, RankCertificate, RankVerdict, RankWorkspace,
            RankWorkspaceSize,
        },
        integer2048::Integer2048,
        wide::{Rational128, Rational128Matrix},
    };
    // API_SIGNATURE riemann_encabulator::elimination::determinant_workspace_size
    let _: fn(usize) -> Result<usize, EliminationError> = elimination::determinant_workspace_size;
    // API_SIGNATURE riemann_encabulator::elimination::determinant_with_workspace
    let _: fn(Rational128Matrix<'_>, &mut [i128]) -> Result<Rational128, EliminationError> =
        elimination::determinant_with_workspace;
    // API_SIGNATURE riemann_encabulator::elimination::determinant_2048_with_workspace
    let _: fn(
        Rational128Matrix<'_>,
        &mut [Integer2048],
    ) -> Result<Determinant2048, EliminationError> = elimination::determinant_2048_with_workspace;
    // API_SIGNATURE riemann_encabulator::elimination::is_nonsingular_with_workspace
    let _: fn(Rational128Matrix<'_>, &mut [i128]) -> Result<bool, EliminationError> =
        elimination::is_nonsingular_with_workspace;
    // API_SIGNATURE riemann_encabulator::elimination::rank_workspace_size
    let _: fn(usize, usize) -> Result<RankWorkspaceSize, EliminationError> =
        elimination::rank_workspace_size;
    // API_SIGNATURE riemann_encabulator::elimination::rank_with_certificate
    let _: for<'a, 'b> fn(
        Rational128Matrix<'a>,
        RankWorkspace<'b>,
    ) -> Result<RankCertificate<'b>, EliminationError> = elimination::rank_with_certificate;
    // API_SIGNATURE riemann_encabulator::elimination::check_rank_certificate
    let _: fn(
        Rational128Matrix<'_>,
        RankCertificate<'_>,
        &mut [Rational128],
    ) -> Result<RankVerdict, EliminationError> = elimination::check_rank_certificate;
    // API_SIGNATURE riemann_encabulator::elimination::RankCertificate::rank
    let _: fn(RankCertificate<'static>) -> usize = RankCertificate::rank;
    // API_SIGNATURE riemann_encabulator::elimination::Determinant2048::denominator
    let _: fn(&Determinant2048) -> &Integer2048 = Determinant2048::denominator;
    // API_SIGNATURE riemann_encabulator::elimination::Determinant2048::numerator
    let _: fn(&Determinant2048) -> &Integer2048 = Determinant2048::numerator;
    // API_SIGNATURE riemann_encabulator::integer2048::Integer2048::bits
    let _: fn(&Integer2048) -> usize = Integer2048::bits;
    // API_SIGNATURE riemann_encabulator::integer2048::Integer2048::from_i128
    let _: fn(i128) -> Integer2048 = Integer2048::from_i128;
    // API_SIGNATURE riemann_encabulator::integer2048::Integer2048::is_negative
    let _: fn(&Integer2048) -> bool = Integer2048::is_negative;
    // API_SIGNATURE riemann_encabulator::integer2048::Integer2048::is_zero
    let _: fn(&Integer2048) -> bool = Integer2048::is_zero;
    // API_SIGNATURE riemann_encabulator::integer2048::Integer2048::magnitude_words
    let _: fn(&Integer2048) -> &[u64] = Integer2048::magnitude_words;
    // API_SIGNATURE riemann_encabulator::integer2048::Integer2048::to_i128
    let _: fn(&Integer2048) -> Option<i128> = Integer2048::to_i128;
}

#[test]
fn p20a_non_static_fields_and_constants() {
    use riemann_encabulator::{
        elimination::{
            self, EliminationError, RankCertificate, RankRejection, RankVerdict, RankWorkspace,
            RankWorkspaceSize, Scratch,
        },
        integer2048::Integer2048,
        wide::{Rational128, Rational128Matrix},
    };
    const BITS: usize = Integer2048::BITS;
    const ZERO: Integer2048 = Integer2048::ZERO;
    const ONE: Integer2048 = Integer2048::ONE;
    const MIN: Integer2048 = Integer2048::from_i128(i128::MIN);
    assert_eq!(BITS, 2048);
    assert!(MIN.is_negative() && ZERO.is_zero());
    assert_eq!(ONE.to_i128(), Some(1));
    let input = [Rational128::ONE];
    let matrix = Rational128Matrix::new(1, 1, &input).unwrap();
    let RankWorkspaceSize {
        integers,
        indices,
        rationals,
    } = elimination::rank_workspace_size(1, 1).unwrap();
    let _: (usize, usize, usize) = (integers, indices, rationals);
    let mut ints = [0_i128];
    let mut rows = [0_usize; 2];
    let mut values = [Rational128::ZERO];
    let cert = elimination::rank_with_certificate(
        matrix,
        RankWorkspace {
            integers: &mut ints,
            indices: &mut rows,
            rationals: &mut values,
        },
    )
    .unwrap();
    let RankCertificate {
        row_indices,
        column_indices,
        coefficients,
    } = cert;
    let _: (&[usize], &[usize], &[Rational128]) = (row_indices, column_indices, coefficients);
    let err = EliminationError::InsufficientWorkspace {
        scratch: Scratch::Rational,
        required: 1,
        available: 0,
    };
    if let EliminationError::InsufficientWorkspace {
        scratch,
        required,
        available,
    } = err
    {
        let _: (Scratch, usize, usize) = (scratch, required, available);
    }
    let err = RankVerdict::Rejected(RankRejection::ColumnSpan { row: 0, column: 0 });
    if let RankVerdict::Rejected(RankRejection::ColumnSpan { row, column }) = err {
        let _: (usize, usize) = (row, column);
    }
}

#[test]
fn p20a_exported_traits() {
    fn require_clone<T: Clone>() {}
    fn require_copy<T: Copy>() {}
    fn require_debug<T: core::fmt::Debug>() {}
    fn require_eq<T: Eq>() {}
    fn require_partial_eq<T: PartialEq>() {}
    fn require_display<T: core::fmt::Display>() {}
    fn require_error<T: core::error::Error>() {}
    // API_TRAIT riemann_encabulator::elimination::Stage [Clone]
    require_clone::<riemann_encabulator::elimination::Stage>();
    // API_TRAIT riemann_encabulator::elimination::Stage [Copy]
    require_copy::<riemann_encabulator::elimination::Stage>();
    // API_TRAIT riemann_encabulator::elimination::Stage [Debug]
    require_debug::<riemann_encabulator::elimination::Stage>();
    // API_TRAIT riemann_encabulator::elimination::Stage [Eq]
    require_eq::<riemann_encabulator::elimination::Stage>();
    // API_TRAIT riemann_encabulator::elimination::Stage [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::Stage>();
    // API_TRAIT riemann_encabulator::elimination::Scratch [Clone]
    require_clone::<riemann_encabulator::elimination::Scratch>();
    // API_TRAIT riemann_encabulator::elimination::Scratch [Copy]
    require_copy::<riemann_encabulator::elimination::Scratch>();
    // API_TRAIT riemann_encabulator::elimination::Scratch [Debug]
    require_debug::<riemann_encabulator::elimination::Scratch>();
    // API_TRAIT riemann_encabulator::elimination::Scratch [Eq]
    require_eq::<riemann_encabulator::elimination::Scratch>();
    // API_TRAIT riemann_encabulator::elimination::Scratch [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::Scratch>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [Clone]
    require_clone::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [Copy]
    require_copy::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [Debug]
    require_debug::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [Eq]
    require_eq::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [core::fmt::Display]
    require_display::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::EliminationError [core::error::Error]
    require_error::<riemann_encabulator::elimination::EliminationError>();
    // API_TRAIT riemann_encabulator::elimination::Determinant2048 [Clone]
    require_clone::<riemann_encabulator::elimination::Determinant2048>();
    // API_TRAIT riemann_encabulator::elimination::Determinant2048 [Debug]
    require_debug::<riemann_encabulator::elimination::Determinant2048>();
    // API_TRAIT riemann_encabulator::elimination::Determinant2048 [Eq]
    require_eq::<riemann_encabulator::elimination::Determinant2048>();
    // API_TRAIT riemann_encabulator::elimination::Determinant2048 [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::Determinant2048>();
    // API_TRAIT riemann_encabulator::elimination::Determinant2048 [core::fmt::Display]
    require_display::<riemann_encabulator::elimination::Determinant2048>();
    // API_TRAIT riemann_encabulator::elimination::RankWorkspaceSize [Clone]
    require_clone::<riemann_encabulator::elimination::RankWorkspaceSize>();
    // API_TRAIT riemann_encabulator::elimination::RankWorkspaceSize [Copy]
    require_copy::<riemann_encabulator::elimination::RankWorkspaceSize>();
    // API_TRAIT riemann_encabulator::elimination::RankWorkspaceSize [Debug]
    require_debug::<riemann_encabulator::elimination::RankWorkspaceSize>();
    // API_TRAIT riemann_encabulator::elimination::RankWorkspaceSize [Eq]
    require_eq::<riemann_encabulator::elimination::RankWorkspaceSize>();
    // API_TRAIT riemann_encabulator::elimination::RankWorkspaceSize [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::RankWorkspaceSize>();
    // API_TRAIT riemann_encabulator::elimination::RankCertificate [Clone]
    require_clone::<riemann_encabulator::elimination::RankCertificate<'static>>();
    // API_TRAIT riemann_encabulator::elimination::RankCertificate [Copy]
    require_copy::<riemann_encabulator::elimination::RankCertificate<'static>>();
    // API_TRAIT riemann_encabulator::elimination::RankCertificate [Debug]
    require_debug::<riemann_encabulator::elimination::RankCertificate<'static>>();
    // API_TRAIT riemann_encabulator::elimination::RankCertificate [Eq]
    require_eq::<riemann_encabulator::elimination::RankCertificate<'static>>();
    // API_TRAIT riemann_encabulator::elimination::RankCertificate [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::RankCertificate<'static>>();
    // API_TRAIT riemann_encabulator::elimination::RankRejection [Clone]
    require_clone::<riemann_encabulator::elimination::RankRejection>();
    // API_TRAIT riemann_encabulator::elimination::RankRejection [Copy]
    require_copy::<riemann_encabulator::elimination::RankRejection>();
    // API_TRAIT riemann_encabulator::elimination::RankRejection [Debug]
    require_debug::<riemann_encabulator::elimination::RankRejection>();
    // API_TRAIT riemann_encabulator::elimination::RankRejection [Eq]
    require_eq::<riemann_encabulator::elimination::RankRejection>();
    // API_TRAIT riemann_encabulator::elimination::RankRejection [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::RankRejection>();
    // API_TRAIT riemann_encabulator::elimination::RankVerdict [Clone]
    require_clone::<riemann_encabulator::elimination::RankVerdict>();
    // API_TRAIT riemann_encabulator::elimination::RankVerdict [Copy]
    require_copy::<riemann_encabulator::elimination::RankVerdict>();
    // API_TRAIT riemann_encabulator::elimination::RankVerdict [Debug]
    require_debug::<riemann_encabulator::elimination::RankVerdict>();
    // API_TRAIT riemann_encabulator::elimination::RankVerdict [Eq]
    require_eq::<riemann_encabulator::elimination::RankVerdict>();
    // API_TRAIT riemann_encabulator::elimination::RankVerdict [PartialEq]
    require_partial_eq::<riemann_encabulator::elimination::RankVerdict>();
    // API_TRAIT riemann_encabulator::integer2048::Integer2048 [Clone]
    require_clone::<riemann_encabulator::integer2048::Integer2048>();
    // API_TRAIT riemann_encabulator::integer2048::Integer2048 [Debug]
    require_debug::<riemann_encabulator::integer2048::Integer2048>();
    // API_TRAIT riemann_encabulator::integer2048::Integer2048 [Eq]
    require_eq::<riemann_encabulator::integer2048::Integer2048>();
    // API_TRAIT riemann_encabulator::integer2048::Integer2048 [PartialEq]
    require_partial_eq::<riemann_encabulator::integer2048::Integer2048>();
    // API_TRAIT riemann_encabulator::integer2048::Integer2048 [core::fmt::Display]
    require_display::<riemann_encabulator::integer2048::Integer2048>();
}

#[test]
fn x02_moment_filtration_signatures() {
    use riemann_encabulator::moment_filtration::{self as x, CubicShellOutput, FiltrationError,
        FiltrationWorkspace, FiltrationWorkspaceSize, MomentFiltration, MomentRows};
    use riemann_encabulator::moment_space::Parity;
    use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError};

    // API_SIGNATURE riemann_encabulator::moment_filtration::filtration_workspace_size
    let _: fn(usize, Option<Parity>, MomentRows<'_>) -> Result<FiltrationWorkspaceSize, FiltrationError> = x::filtration_workspace_size;
    // API_SIGNATURE riemann_encabulator::moment_filtration::moment_filtration_into
    let _: for<'a, 'b, 'c> fn(usize, Option<Parity>, MomentRows<'a>, &'b mut [Q], FiltrationWorkspace<'c>)
        -> Result<MomentFiltration<'b>, FiltrationError> = x::moment_filtration_into;
    // API_SIGNATURE riemann_encabulator::moment_filtration::centered_zero_extend
    let _: fn(&[Q], &mut [Q]) -> Result<(), WideError> = x::centered_zero_extend;
    // API_SIGNATURE riemann_encabulator::moment_filtration::check_centered_principal_block
    let _: fn(Matrix<'_>, Matrix<'_>) -> Result<bool, WideError> = x::check_centered_principal_block;
    // API_SIGNATURE riemann_encabulator::moment_filtration::check_centered_energy_embedding
    let _: fn(Matrix<'_>, Matrix<'_>, Option<(Matrix<'_>, Matrix<'_>)>) -> Result<bool, WideError> = x::check_centered_energy_embedding;
    // API_SIGNATURE riemann_encabulator::moment_filtration::cubic_chart_into
    let _: fn(usize, &mut [Q]) -> Result<Q, WideError> = x::cubic_chart_into;
    // API_SIGNATURE riemann_encabulator::moment_filtration::check_cubic_chart
    let _: fn(usize, &[Q]) -> Result<bool, WideError> = x::check_cubic_chart;
    // API_SIGNATURE riemann_encabulator::moment_filtration::cubic_shell_corrections_into
    let _: fn(usize, CubicShellOutput<'_>) -> Result<Q, WideError> = x::cubic_shell_corrections_into;
}

#[test]
fn x02_moment_filtration_traits() {
    use riemann_encabulator::elimination::EliminationError;
    use riemann_encabulator::moment_filtration::{FiltrationError, FiltrationWorkspaceSize, MomentFiltration, MomentRows};
    use riemann_encabulator::solve::SolveError;
    use riemann_encabulator::wide::WideError;

    fn require_clone<T: Clone>() {}
    fn require_copy<T: Copy>() {}
    fn require_debug<T: core::fmt::Debug>() {}
    fn require_display<T: core::fmt::Display>() {}
    fn require_eq<T: Eq>() {}
    fn require_error<T: core::error::Error>() {}
    fn require_from<T: From<E>, E>() {}
    fn require_partial_eq<T: PartialEq>() {}

    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [Clone]
    require_clone::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [Copy]
    require_copy::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [Debug]
    require_debug::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [Eq]
    require_eq::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [From<EliminationError>]
    require_from::<FiltrationError, EliminationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [From<SolveError>]
    require_from::<FiltrationError, SolveError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [From<WideError>]
    require_from::<FiltrationError, WideError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [PartialEq]
    require_partial_eq::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [core::fmt::Display]
    require_display::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationError [core::error::Error]
    require_error::<FiltrationError>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationWorkspaceSize [Clone]
    require_clone::<FiltrationWorkspaceSize>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationWorkspaceSize [Copy]
    require_copy::<FiltrationWorkspaceSize>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationWorkspaceSize [Debug]
    require_debug::<FiltrationWorkspaceSize>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationWorkspaceSize [Eq]
    require_eq::<FiltrationWorkspaceSize>();
    // API_TRAIT riemann_encabulator::moment_filtration::FiltrationWorkspaceSize [PartialEq]
    require_partial_eq::<FiltrationWorkspaceSize>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentFiltration [Clone]
    require_clone::<MomentFiltration<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentFiltration [Copy]
    require_copy::<MomentFiltration<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentFiltration [Debug]
    require_debug::<MomentFiltration<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentRows [Clone]
    require_clone::<MomentRows<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentRows [Copy]
    require_copy::<MomentRows<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentRows [Debug]
    require_debug::<MomentRows<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentRows [Eq]
    require_eq::<MomentRows<'static>>();
    // API_TRAIT riemann_encabulator::moment_filtration::MomentRows [PartialEq]
    require_partial_eq::<MomentRows<'static>>();
}

#[test]
fn bounded_schur_and_inertia_signatures() {
    use riemann_encabulator::{
        canonical_response::{self, CanonicalWorkspace},
        elimination::{EliminationError, RankWorkspace},
        inertia::{
            self, CertifiedCongruence, CongruenceCertificate, CongruenceOutput,
            CongruenceRejection, CongruenceScratch, CongruenceVerdict, CongruenceWorkspaceSize,
            Inertia, InertiaError, PivotBlock,
        },
        schur_classify::{
            self, RegularShellEntry, ShellBranch, ShellClassification, ShellError, ShellEvidence,
            ShellOutput,
        },
        schur_construct,
        solve::{LinearSystem, SolveError, SolveOutcome},
        wide::{Rational128, Rational128Matrix, WideError},
    };
    // API_SIGNATURE riemann_encabulator::canonical_response::canonical_response_into
    let _: fn(
        &LinearSystem<'_>,
        &[Rational128],
        &mut [Rational128],
        &mut [Rational128],
        &mut [Rational128],
        CanonicalWorkspace<'_>,
    ) -> Result<SolveOutcome, SolveError> = canonical_response::canonical_response_into;
    // API_SIGNATURE riemann_encabulator::canonical_response::canonical_workspace_size
    let _: fn(usize, usize) -> Result<(usize, usize), SolveError> =
        canonical_response::canonical_workspace_size;
    // API_SIGNATURE riemann_encabulator::canonical_response::check_canonical_response
    let _: fn(
        &LinearSystem<'_>,
        &[Rational128],
        &[Rational128],
        &[Rational128],
    ) -> Result<bool, SolveError> = canonical_response::check_canonical_response;
    // API_SIGNATURE riemann_encabulator::schur_construct::check_negative_witness
    let _: fn(Rational128Matrix<'_>, &[Rational128]) -> Result<bool, SolveError> =
        schur_construct::check_negative_witness;
    // API_SIGNATURE riemann_encabulator::schur_construct::regular_witness_into
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &[Rational128],
        &[Rational128],
        &[Rational128],
        &mut [Rational128],
    ) -> Result<Option<Rational128>, SolveError> = schur_construct::regular_witness_into;
    // API_SIGNATURE riemann_encabulator::schur_construct::resonant_witness_into
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &[Rational128],
        &[Rational128],
        &mut [Rational128],
    ) -> Result<Rational128, SolveError> = schur_construct::resonant_witness_into;
    // API_SIGNATURE riemann_encabulator::schur_construct::schur_complement_into
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &[Rational128],
        &[Rational128],
        &[Rational128],
        &mut [Rational128],
    ) -> Result<(), SolveError> = schur_construct::schur_complement_into;
    // API_SIGNATURE riemann_encabulator::schur_construct::schur_scalar
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &[Rational128],
        &[Rational128],
        &[Rational128],
    ) -> Result<Rational128, SolveError> = schur_construct::schur_scalar;
    // API_SIGNATURE riemann_encabulator::inertia::CertifiedCongruence::certificate
    let _: fn(CertifiedCongruence<'static>) -> CongruenceCertificate<'static> =
        inertia::CertifiedCongruence::certificate;
    const fn certificate(value: CertifiedCongruence<'_>) -> CongruenceCertificate<'_> {
        value.certificate()
    }
    let _: fn(CertifiedCongruence<'_>) -> CongruenceCertificate<'_> = certificate;
    // API_SIGNATURE riemann_encabulator::inertia::CertifiedCongruence::inertia
    let _: fn(CertifiedCongruence<'static>) -> Inertia = inertia::CertifiedCongruence::inertia;
    const fn inertia(value: CertifiedCongruence<'_>) -> Inertia {
        value.inertia()
    }
    let _: fn(CertifiedCongruence<'_>) -> Inertia = inertia;
    // API_SIGNATURE riemann_encabulator::inertia::check_congruence
    let _: fn(
        Rational128Matrix<'_>,
        CongruenceCertificate<'_>,
        RankWorkspace<'_>,
    ) -> Result<CongruenceVerdict, InertiaError> = inertia::check_congruence;
    // API_SIGNATURE riemann_encabulator::inertia::congruence_workspace_size
    let _: fn(usize) -> Result<CongruenceWorkspaceSize, InertiaError> =
        inertia::congruence_workspace_size;
    // API_SIGNATURE riemann_encabulator::inertia::inertia_from_certificate
    let _: fn(
        Rational128Matrix<'_>,
        CongruenceCertificate<'_>,
        RankWorkspace<'_>,
    ) -> Result<Inertia, InertiaError> = inertia::inertia_from_certificate;
    // API_SIGNATURE riemann_encabulator::inertia::symmetric_congruence_into
    let _: for<'a, 'b, 'c> fn(
        Rational128Matrix<'a>,
        CongruenceOutput<'b>,
        RankWorkspace<'c>,
    ) -> Result<CertifiedCongruence<'b>, InertiaError> = inertia::symmetric_congruence_into;
    // API_TRAIT riemann_encabulator::inertia::CertifiedCongruence [Clone]
    {
        fn check<T: Clone>() {}
        check::<CertifiedCongruence<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CertifiedCongruence [Copy]
    {
        fn check<T: Copy>() {}
        check::<CertifiedCongruence<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CertifiedCongruence [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CertifiedCongruence<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CertifiedCongruence [Eq]
    {
        fn check<T: Eq>() {}
        check::<CertifiedCongruence<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CertifiedCongruence [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CertifiedCongruence<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceCertificate [Clone]
    {
        fn check<T: Clone>() {}
        check::<CongruenceCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceCertificate [Copy]
    {
        fn check<T: Copy>() {}
        check::<CongruenceCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceCertificate [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CongruenceCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceCertificate [Eq]
    {
        fn check<T: Eq>() {}
        check::<CongruenceCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceCertificate [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CongruenceCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceRejection [Clone]
    {
        fn check<T: Clone>() {}
        check::<CongruenceRejection>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceRejection [Copy]
    {
        fn check<T: Copy>() {}
        check::<CongruenceRejection>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceRejection [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CongruenceRejection>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceRejection [Eq]
    {
        fn check<T: Eq>() {}
        check::<CongruenceRejection>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceRejection [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CongruenceRejection>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceScratch [Clone]
    {
        fn check<T: Clone>() {}
        check::<CongruenceScratch>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceScratch [Copy]
    {
        fn check<T: Copy>() {}
        check::<CongruenceScratch>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceScratch [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CongruenceScratch>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceScratch [Eq]
    {
        fn check<T: Eq>() {}
        check::<CongruenceScratch>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceScratch [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CongruenceScratch>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceVerdict [Clone]
    {
        fn check<T: Clone>() {}
        check::<CongruenceVerdict>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceVerdict [Copy]
    {
        fn check<T: Copy>() {}
        check::<CongruenceVerdict>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceVerdict [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CongruenceVerdict>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceVerdict [Eq]
    {
        fn check<T: Eq>() {}
        check::<CongruenceVerdict>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceVerdict [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CongruenceVerdict>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceWorkspaceSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<CongruenceWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceWorkspaceSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<CongruenceWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceWorkspaceSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CongruenceWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceWorkspaceSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<CongruenceWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::inertia::CongruenceWorkspaceSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CongruenceWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::inertia::Inertia [Clone]
    {
        fn check<T: Clone>() {}
        check::<Inertia>();
    }
    // API_TRAIT riemann_encabulator::inertia::Inertia [Copy]
    {
        fn check<T: Copy>() {}
        check::<Inertia>();
    }
    // API_TRAIT riemann_encabulator::inertia::Inertia [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<Inertia>();
    }
    // API_TRAIT riemann_encabulator::inertia::Inertia [Eq]
    {
        fn check<T: Eq>() {}
        check::<Inertia>();
    }
    // API_TRAIT riemann_encabulator::inertia::Inertia [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<Inertia>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [Clone]
    {
        fn check<T: Clone>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [Copy]
    {
        fn check<T: Copy>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [Eq]
    {
        fn check<T: Eq>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [From<EliminationError>]
    {
        fn check<T: From<EliminationError>>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::InertiaError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<InertiaError>();
    }
    // API_TRAIT riemann_encabulator::inertia::PivotBlock [Clone]
    {
        fn check<T: Clone>() {}
        check::<PivotBlock>();
    }
    // API_TRAIT riemann_encabulator::inertia::PivotBlock [Copy]
    {
        fn check<T: Copy>() {}
        check::<PivotBlock>();
    }
    // API_TRAIT riemann_encabulator::inertia::PivotBlock [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<PivotBlock>();
    }
    // API_TRAIT riemann_encabulator::inertia::PivotBlock [Eq]
    {
        fn check<T: Eq>() {}
        check::<PivotBlock>();
    }
    // API_TRAIT riemann_encabulator::inertia::PivotBlock [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<PivotBlock>();
    }
    // API_SIGNATURE riemann_encabulator::schur_classify::check_regular_shell_ledger
    let _: fn(
        Rational128Matrix<'_>,
        &[RegularShellEntry],
        &mut [Rational128],
    ) -> Result<bool, ShellError> = schur_classify::check_regular_shell_ledger;
    // API_SIGNATURE riemann_encabulator::schur_classify::check_shell_classification
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &[Rational128],
        CongruenceCertificate<'_>,
        RankWorkspace<'_>,
        ShellEvidence<'_>,
    ) -> Result<Option<ShellClassification>, ShellError> =
        schur_classify::check_shell_classification;
    // API_SIGNATURE riemann_encabulator::schur_classify::classify_psd_shell
    let _: fn(
        &LinearSystem<'_>,
        Rational128Matrix<'_>,
        &[Rational128],
        CongruenceCertificate<'_>,
        RankWorkspace<'_>,
        ShellOutput<'_>,
        CanonicalWorkspace<'_>,
    ) -> Result<ShellClassification, ShellError> = schur_classify::classify_psd_shell;
    // API_SIGNATURE riemann_encabulator::schur_classify::regular_shell_ledger
    let _: fn(
        Rational128Matrix<'_>,
        &mut [RegularShellEntry],
        &mut [Rational128],
    ) -> Result<(), ShellError> = schur_classify::regular_shell_ledger;
    // API_SIGNATURE riemann_encabulator::schur_classify::regular_shell_workspace_size
    let _: fn(usize) -> Result<usize, ShellError> = schur_classify::regular_shell_workspace_size;
    // API_TRAIT riemann_encabulator::schur_classify::RegularShellEntry [Clone]
    {
        fn check<T: Clone>() {}
        check::<RegularShellEntry>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::RegularShellEntry [Copy]
    {
        fn check<T: Copy>() {}
        check::<RegularShellEntry>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::RegularShellEntry [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<RegularShellEntry>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::RegularShellEntry [Eq]
    {
        fn check<T: Eq>() {}
        check::<RegularShellEntry>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::RegularShellEntry [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<RegularShellEntry>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellBranch [Clone]
    {
        fn check<T: Clone>() {}
        check::<ShellBranch>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellBranch [Copy]
    {
        fn check<T: Copy>() {}
        check::<ShellBranch>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellBranch [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ShellBranch>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellBranch [Eq]
    {
        fn check<T: Eq>() {}
        check::<ShellBranch>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellBranch [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ShellBranch>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellClassification [Clone]
    {
        fn check<T: Clone>() {}
        check::<ShellClassification>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellClassification [Copy]
    {
        fn check<T: Copy>() {}
        check::<ShellClassification>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellClassification [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ShellClassification>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellClassification [Eq]
    {
        fn check<T: Eq>() {}
        check::<ShellClassification>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellClassification [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ShellClassification>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [Clone]
    {
        fn check<T: Clone>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [Copy]
    {
        fn check<T: Copy>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [Eq]
    {
        fn check<T: Eq>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [From<InertiaError>]
    {
        fn check<T: From<InertiaError>>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [From<SolveError>]
    {
        fn check<T: From<SolveError>>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<ShellError>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellEvidence [Clone]
    {
        fn check<T: Clone>() {}
        check::<ShellEvidence<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellEvidence [Copy]
    {
        fn check<T: Copy>() {}
        check::<ShellEvidence<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellEvidence [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ShellEvidence<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellEvidence [Eq]
    {
        fn check<T: Eq>() {}
        check::<ShellEvidence<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_classify::ShellEvidence [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ShellEvidence<'static>>();
    }
}

#[test]
fn s06_spectral_source_signatures() {
    use riemann_encabulator::{
        ground::CertifiedGround,
        spectral_bounds::{SpectralBoundError, SpectralPencil, SpectralWorkspace},
        spectral_source::{
            self, CenteredParityGap, CenteredParityMaps, OneNegativeLevel, ParityGap,
            ParityTransport, ShiftedGramClaim, ShiftedGramRadius,
        },
        wide::Rational128,
    };

    // API_SIGNATURE riemann_encabulator::spectral_source::one_negative_level
    let _: fn(
        CertifiedGround<'_>,
        Rational128,
        &[Rational128],
        &[Rational128],
        &mut SpectralWorkspace<'_>,
    ) -> Result<Option<OneNegativeLevel>, SpectralBoundError> = spectral_source::one_negative_level;
    // API_SIGNATURE riemann_encabulator::spectral_source::parity_gap_source
    let _: fn(
        CertifiedGround<'_>,
        SpectralPencil<'_>,
        Rational128,
        ParityTransport<'_>,
        &mut SpectralWorkspace<'_>,
    ) -> Result<Option<ParityGap>, SpectralBoundError> = spectral_source::parity_gap_source;
    // API_SIGNATURE riemann_encabulator::spectral_source::centered_parity_gap_source
    let _: fn(
        CertifiedGround<'_>,
        SpectralPencil<'_>,
        Rational128,
        ParityTransport<'_>,
        CenteredParityMaps<'_>,
        &mut [Rational128],
        &mut SpectralWorkspace<'_>,
    ) -> Result<Option<CenteredParityGap>, SpectralBoundError> =
        spectral_source::centered_parity_gap_source;
    // API_SIGNATURE riemann_encabulator::spectral_source::shifted_gram_radius
    let _: fn(
        ShiftedGramClaim<'_>,
        &mut SpectralWorkspace<'_>,
    ) -> Result<Option<ShiftedGramRadius>, SpectralBoundError> = spectral_source::shifted_gram_radius;

    fn borrowed<T: Clone + Copy + core::fmt::Debug>() {}
    fn outcome<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityMaps [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityMaps [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityMaps [Debug]
    borrowed::<CenteredParityMaps<'_>>();
    // API_TRAIT riemann_encabulator::spectral_source::ParityTransport [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::ParityTransport [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::ParityTransport [Debug]
    borrowed::<ParityTransport<'_>>();
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramClaim [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramClaim [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramClaim [Debug]
    borrowed::<ShiftedGramClaim<'_>>();
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityGap [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityGap [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityGap [Debug]
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityGap [Eq]
    // API_TRAIT riemann_encabulator::spectral_source::CenteredParityGap [PartialEq]
    outcome::<CenteredParityGap>();
    // API_TRAIT riemann_encabulator::spectral_source::OneNegativeLevel [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::OneNegativeLevel [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::OneNegativeLevel [Debug]
    // API_TRAIT riemann_encabulator::spectral_source::OneNegativeLevel [Eq]
    // API_TRAIT riemann_encabulator::spectral_source::OneNegativeLevel [PartialEq]
    outcome::<OneNegativeLevel>();
    // API_TRAIT riemann_encabulator::spectral_source::ParityGap [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::ParityGap [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::ParityGap [Debug]
    // API_TRAIT riemann_encabulator::spectral_source::ParityGap [Eq]
    // API_TRAIT riemann_encabulator::spectral_source::ParityGap [PartialEq]
    outcome::<ParityGap>();
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramRadius [Clone]
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramRadius [Copy]
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramRadius [Debug]
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramRadius [Eq]
    // API_TRAIT riemann_encabulator::spectral_source::ShiftedGramRadius [PartialEq]
    outcome::<ShiftedGramRadius>();
}

#[test]
fn bounded_signed_exchange_signatures() {
    use riemann_encabulator::{
        energy_exchange::{
            self, CertifiedExchange, ClassifiedExchange, ExchangeCertificationWorkspace,
            ExchangeComponents, ExchangeError, ExchangeIndex, ExchangeInventory,
            ExchangeMixedBound, ExchangeNormBound, ExchangeRegime, ExchangeWindows,
            ExchangeWorkspaceSize, OldLateExchangeBudget, WeightedExchange, WeightedExchangeBudget,
        },
        inertia::InertiaError,
        metric::{MetricError, PreparedMetric},
        wide::{Rational128, Rational128Matrix, WideError},
    };
    // API_SIGNATURE riemann_encabulator::energy_exchange::CertifiedExchange::constant
    let _: fn(CertifiedExchange<'static>) -> Rational128 =
        energy_exchange::CertifiedExchange::constant;
    const fn constant(value: CertifiedExchange<'_>) -> Rational128 {
        value.constant()
    }
    let _: fn(CertifiedExchange<'_>) -> Rational128 = constant;
    // API_SIGNATURE riemann_encabulator::energy_exchange::ExchangeWindows::codomain_size
    let _: fn(ExchangeWindows<'static>) -> usize = energy_exchange::ExchangeWindows::codomain_size;
    const fn codomain_size(value: ExchangeWindows<'_>) -> usize {
        value.codomain_size()
    }
    let _: fn(ExchangeWindows<'_>) -> usize = codomain_size;
    // API_SIGNATURE riemann_encabulator::energy_exchange::ExchangeWindows::domain_size
    let _: fn(ExchangeWindows<'static>) -> usize = energy_exchange::ExchangeWindows::domain_size;
    const fn domain_size(value: ExchangeWindows<'_>) -> usize {
        value.domain_size()
    }
    let _: fn(ExchangeWindows<'_>) -> usize = domain_size;
    // API_SIGNATURE riemann_encabulator::energy_exchange::ExchangeWindows::new
    let _: fn(
        Rational128Matrix<'static>,
        Rational128Matrix<'static>,
        PreparedMetric<'static>,
    ) -> Result<ExchangeWindows<'static>, WideError> = energy_exchange::ExchangeWindows::new;
    // API_SIGNATURE riemann_encabulator::energy_exchange::certify_exchange
    let _: for<'a, 'b> fn(
        ExchangeWindows<'a>,
        PreparedMetric<'a>,
        Rational128,
        ExchangeCertificationWorkspace<'b>,
    ) -> Result<CertifiedExchange<'a>, ExchangeError> = energy_exchange::certify_exchange;
    // API_SIGNATURE riemann_encabulator::energy_exchange::exchange_components
    let _: fn(
        ExchangeWindows<'_>,
        &[Rational128],
        &mut [Rational128],
    ) -> Result<ExchangeComponents, ExchangeError> = energy_exchange::exchange_components;
    // API_SIGNATURE riemann_encabulator::energy_exchange::exchange_mixed_bound
    let _: fn(
        ExchangeWindows<'_>,
        &[Rational128],
        &[Rational128],
        &mut [Rational128],
    ) -> Result<ExchangeMixedBound, ExchangeError> = energy_exchange::exchange_mixed_bound;
    // API_SIGNATURE riemann_encabulator::energy_exchange::exchange_norm_bound
    let _: fn(
        CertifiedExchange<'_>,
        &[Rational128],
        &mut [Rational128],
        &mut [Rational128],
    ) -> Result<ExchangeNormBound, ExchangeError> = energy_exchange::exchange_norm_bound;
    // API_SIGNATURE riemann_encabulator::energy_exchange::exchange_workspace_size
    let _: fn(ExchangeWindows<'_>) -> Result<ExchangeWorkspaceSize, ExchangeError> =
        energy_exchange::exchange_workspace_size;
    // API_SIGNATURE riemann_encabulator::energy_exchange::old_late_exchange_budget
    let _: fn(
        ExchangeInventory<'_>,
        &[ClassifiedExchange<'_>],
        PreparedMetric<'_>,
        PreparedMetric<'_>,
    ) -> Result<OldLateExchangeBudget, ExchangeError> = energy_exchange::old_late_exchange_budget;
    // API_SIGNATURE riemann_encabulator::energy_exchange::weighted_exchange_budget
    let _: fn(
        &[WeightedExchange<'_>],
        PreparedMetric<'_>,
        PreparedMetric<'_>,
        &[Rational128],
        &[Rational128],
        &mut [Rational128],
        &mut [Rational128],
    ) -> Result<WeightedExchangeBudget, ExchangeError> = energy_exchange::weighted_exchange_budget;
    // API_TRAIT riemann_encabulator::energy_exchange::CertifiedExchange [Clone]
    {
        fn check<T: Clone>() {}
        check::<CertifiedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::CertifiedExchange [Copy]
    {
        fn check<T: Copy>() {}
        check::<CertifiedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::CertifiedExchange [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CertifiedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ClassifiedExchange [Clone]
    {
        fn check<T: Clone>() {}
        check::<ClassifiedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ClassifiedExchange [Copy]
    {
        fn check<T: Copy>() {}
        check::<ClassifiedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ClassifiedExchange [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ClassifiedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeComponents [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeComponents>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeComponents [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeComponents>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeComponents [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeComponents>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeComponents [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeComponents>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeComponents [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeComponents>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [From<InertiaError>]
    {
        fn check<T: From<InertiaError>>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [From<MetricError>]
    {
        fn check<T: From<MetricError>>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<ExchangeError>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeIndex [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeIndex>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeIndex [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeIndex>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeIndex [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeIndex>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeIndex [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeIndex>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeIndex [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeIndex>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeMixedBound [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeMixedBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeMixedBound [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeMixedBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeMixedBound [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeMixedBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeMixedBound [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeMixedBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeMixedBound [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeMixedBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeNormBound [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeNormBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeNormBound [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeNormBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeNormBound [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeNormBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeNormBound [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeNormBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeNormBound [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeNormBound>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeRegime [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeRegime>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeRegime [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeRegime>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeRegime [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeRegime>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeRegime [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeRegime>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeRegime [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeRegime>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWindows [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeWindows<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWindows [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeWindows<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWindows [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeWindows<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWorkspaceSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<ExchangeWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWorkspaceSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<ExchangeWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWorkspaceSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ExchangeWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWorkspaceSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<ExchangeWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::ExchangeWorkspaceSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ExchangeWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::OldLateExchangeBudget [Clone]
    {
        fn check<T: Clone>() {}
        check::<OldLateExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::OldLateExchangeBudget [Copy]
    {
        fn check<T: Copy>() {}
        check::<OldLateExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::OldLateExchangeBudget [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<OldLateExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::OldLateExchangeBudget [Eq]
    {
        fn check<T: Eq>() {}
        check::<OldLateExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::OldLateExchangeBudget [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<OldLateExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchange [Clone]
    {
        fn check<T: Clone>() {}
        check::<WeightedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchange [Copy]
    {
        fn check<T: Copy>() {}
        check::<WeightedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchange [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<WeightedExchange<'static>>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchangeBudget [Clone]
    {
        fn check<T: Clone>() {}
        check::<WeightedExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchangeBudget [Copy]
    {
        fn check<T: Copy>() {}
        check::<WeightedExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchangeBudget [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<WeightedExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchangeBudget [Eq]
    {
        fn check<T: Eq>() {}
        check::<WeightedExchangeBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_exchange::WeightedExchangeBudget [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<WeightedExchangeBudget>();
    }
}

#[test]
fn finite_p22_signatures_and_traits() {
    use riemann_encabulator::{
        core_certificate::*,
        elimination::{EliminationError, RankCertificate, RankWorkspace},
        inertia::{CongruenceOutput, Inertia, InertiaError},
        metric::*,
        moment_space::*,
        pencil::*,
        schur_jets::*,
        sylvester::*,
        wide::{Rational128, Rational128Matrix, WideError},
    };
    // API_SIGNATURE riemann_encabulator::metric::PreparedMetric::original
    let _: fn(PreparedMetric<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::metric::PreparedMetric::original;
    // API_SIGNATURE riemann_encabulator::metric::chart_norm_bounds
    let _: fn(usize, Rational128, Rational128) -> Result<(Rational128, Rational128), WideError> =
        riemann_encabulator::metric::chart_norm_bounds;
    // API_SIGNATURE riemann_encabulator::metric::check_metric_adjoint
    let _: fn(
        Rational128Matrix<'static>,
        PreparedMetric<'static>,
        PreparedMetric<'static>,
        Rational128Matrix<'static>,
    ) -> Result<bool, WideError> = riemann_encabulator::metric::check_metric_adjoint;
    // API_SIGNATURE riemann_encabulator::metric::compress_form_into
    let _: fn(
        MomentBasis<'static>,
        Rational128,
        Rational128Matrix<'static>,
        &'static mut [Rational128],
    ) -> Result<(), WideError> = riemann_encabulator::metric::compress_form_into;
    // API_SIGNATURE riemann_encabulator::metric::metric_adjoint_into
    let _: fn(
        Rational128Matrix<'static>,
        PreparedMetric<'static>,
        PreparedMetric<'static>,
        &'static mut [Rational128],
        &'static mut [Rational128],
    ) -> Result<(), MetricError> = riemann_encabulator::metric::metric_adjoint_into;
    // API_SIGNATURE riemann_encabulator::metric::physical_gram_apply_into
    let _: fn(
        MomentBasis<'static>,
        Rational128,
        &'static [Rational128],
        &'static mut [Rational128],
    ) -> Result<(), WideError> = riemann_encabulator::metric::physical_gram_apply_into;
    // API_SIGNATURE riemann_encabulator::metric::physical_gram_into
    let _: fn(
        MomentBasis<'static>,
        Rational128,
        &'static mut [Rational128],
    ) -> Result<(), WideError> = riemann_encabulator::metric::physical_gram_into;
    // API_SIGNATURE riemann_encabulator::metric::physical_lower_bound_into
    let _: fn(
        MomentBasis<'static>,
        Rational128,
        Rational128Matrix<'static>,
        Rational128,
        PhysicalBoundWorkspace<'static>,
    ) -> Result<bool, MetricError> = riemann_encabulator::metric::physical_lower_bound_into;
    // API_SIGNATURE riemann_encabulator::metric::physical_to_seed_tolerance
    let _: fn(usize, Rational128, Rational128) -> Result<Rational128, WideError> =
        riemann_encabulator::metric::physical_to_seed_tolerance;
    // API_SIGNATURE riemann_encabulator::metric::prepare_metric
    let _: fn(
        Rational128Matrix<'static>,
        CongruenceOutput<'static>,
        RankWorkspace<'static>,
    ) -> Result<PreparedMetric<'static>, MetricError> = riemann_encabulator::metric::prepare_metric;
    // API_SIGNATURE riemann_encabulator::metric::seed_to_physical_tolerance
    let _: fn(Rational128, Rational128) -> Result<Rational128, WideError> =
        riemann_encabulator::metric::seed_to_physical_tolerance;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::ambient_len
    let _: fn(MomentBasis<'static>) -> usize =
        riemann_encabulator::moment_space::MomentBasis::ambient_len;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::anchor_coefficients
    let _: fn(MomentBasis<'static>, usize) -> Option<[Rational128; 4]> =
        riemann_encabulator::moment_space::MomentBasis::anchor_coefficients;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::column_into
    let _: fn(MomentBasis<'static>, usize, &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::moment_space::MomentBasis::column_into;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::cutoff
    let _: fn(MomentBasis<'static>) -> usize =
        riemann_encabulator::moment_space::MomentBasis::cutoff;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::dimension
    let _: fn(MomentBasis<'static>) -> usize =
        riemann_encabulator::moment_space::MomentBasis::dimension;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::free_node
    let _: fn(MomentBasis<'static>, usize) -> Option<usize> =
        riemann_encabulator::moment_space::MomentBasis::free_node;
    // API_SIGNATURE riemann_encabulator::moment_space::MomentBasis::parity
    let _: fn(MomentBasis<'static>) -> Parity =
        riemann_encabulator::moment_space::MomentBasis::parity;
    // API_SIGNATURE riemann_encabulator::moment_space::apply_parity_shift
    let _: fn(&'static [Rational128], &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::moment_space::apply_parity_shift;
    // API_SIGNATURE riemann_encabulator::moment_space::apply_seed_chart
    let _: fn(
        &'static [Rational128],
        Rational128,
        &'static mut [Rational128],
    ) -> Result<(), WideError> = riemann_encabulator::moment_space::apply_seed_chart;
    // API_SIGNATURE riemann_encabulator::moment_space::basis_dimension
    let _: fn(usize, Parity) -> Result<usize, WideError> =
        riemann_encabulator::moment_space::basis_dimension;
    // API_SIGNATURE riemann_encabulator::moment_space::build_moment_basis_into
    let _: fn(
        usize,
        Parity,
        &'static mut [[Rational128; 4]],
    ) -> Result<MomentBasis<'static>, WideError> =
        riemann_encabulator::moment_space::build_moment_basis_into;
    // API_SIGNATURE riemann_encabulator::moment_space::centered_len
    let _: fn(usize) -> Result<usize, WideError> = riemann_encabulator::moment_space::centered_len;
    // API_SIGNATURE riemann_encabulator::moment_space::check_parity_sequence
    let _: fn(MomentBasis<'static>, MomentBasis<'static>) -> Result<bool, WideError> =
        riemann_encabulator::moment_space::check_parity_sequence;
    // API_SIGNATURE riemann_encabulator::moment_space::check_seed_vector
    let _: fn(&'static [Rational128], Parity) -> Result<bool, WideError> =
        riemann_encabulator::moment_space::check_seed_vector;
    // API_SIGNATURE riemann_encabulator::moment_space::invert_parity_shift
    let _: fn(&'static [Rational128], &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::moment_space::invert_parity_shift;
    // API_SIGNATURE riemann_encabulator::moment_space::invert_seed_chart
    let _: fn(
        &'static [Rational128],
        Rational128,
        &'static mut [Rational128],
    ) -> Result<(), WideError> = riemann_encabulator::moment_space::invert_seed_chart;
    // API_TRAIT riemann_encabulator::metric::MetricError [Clone]
    {
        fn check<T: Clone>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [Copy]
    {
        fn check<T: Copy>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [Eq]
    {
        fn check<T: Eq>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [From<InertiaError>]
    {
        fn check<T: From<InertiaError>>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::MetricError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<MetricError>();
    }
    // API_TRAIT riemann_encabulator::metric::PreparedMetric [Clone]
    {
        fn check<T: Clone>() {}
        check::<PreparedMetric<'static>>();
    }
    // API_TRAIT riemann_encabulator::metric::PreparedMetric [Copy]
    {
        fn check<T: Copy>() {}
        check::<PreparedMetric<'static>>();
    }
    // API_TRAIT riemann_encabulator::metric::PreparedMetric [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<PreparedMetric<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_space::MomentBasis [Clone]
    {
        fn check<T: Clone>() {}
        check::<MomentBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_space::MomentBasis [Copy]
    {
        fn check<T: Copy>() {}
        check::<MomentBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_space::MomentBasis [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<MomentBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_space::MomentBasis [Eq]
    {
        fn check<T: Eq>() {}
        check::<MomentBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_space::MomentBasis [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<MomentBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_space::Parity [Clone]
    {
        fn check<T: Clone>() {}
        check::<Parity>();
    }
    // API_TRAIT riemann_encabulator::moment_space::Parity [Copy]
    {
        fn check<T: Copy>() {}
        check::<Parity>();
    }
    // API_TRAIT riemann_encabulator::moment_space::Parity [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<Parity>();
    }
    // API_TRAIT riemann_encabulator::moment_space::Parity [Eq]
    {
        fn check<T: Eq>() {}
        check::<Parity>();
    }
    // API_TRAIT riemann_encabulator::moment_space::Parity [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<Parity>();
    }
    // API_SIGNATURE riemann_encabulator::pencil::GeneralizedPair::dimension
    let _: fn(GeneralizedPair<'static>) -> usize =
        riemann_encabulator::pencil::GeneralizedPair::dimension;
    // API_SIGNATURE riemann_encabulator::pencil::GeneralizedPair::form
    let _: fn(GeneralizedPair<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::pencil::GeneralizedPair::form;
    // API_SIGNATURE riemann_encabulator::pencil::GeneralizedPair::metric
    let _: fn(GeneralizedPair<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::pencil::GeneralizedPair::metric;
    // API_SIGNATURE riemann_encabulator::pencil::check_generalized_pair
    let _: fn(
        Rational128Matrix<'static>,
        Rational128Matrix<'static>,
        CongruenceOutput<'static>,
        RankWorkspace<'static>,
    ) -> Result<GeneralizedPair<'static>, PencilError> =
        riemann_encabulator::pencil::check_generalized_pair;
    // API_SIGNATURE riemann_encabulator::sylvester::check_separation_certificate
    let _: fn(
        GeneralizedPair<'static>,
        GeneralizedPair<'static>,
        usize,
        RankCertificate<'static>,
        &'static mut [Rational128],
        &'static mut [Rational128],
    ) -> Result<bool, SylvesterError> =
        riemann_encabulator::sylvester::check_separation_certificate;
    // API_SIGNATURE riemann_encabulator::sylvester::check_sylvester_kernel_witness
    let _: fn(
        GeneralizedPair<'static>,
        GeneralizedPair<'static>,
        Rational128Matrix<'static>,
    ) -> Result<KernelVerdict, SylvesterError> =
        riemann_encabulator::sylvester::check_sylvester_kernel_witness;
    // API_SIGNATURE riemann_encabulator::sylvester::separation_certificate
    let _: fn(
        GeneralizedPair<'static>,
        GeneralizedPair<'static>,
        usize,
        SeparationWorkspace<'static>,
    ) -> Result<SeparationCertificate<'static>, SylvesterError> =
        riemann_encabulator::sylvester::separation_certificate;
    // API_SIGNATURE riemann_encabulator::sylvester::separation_workspace_size
    let _: fn(usize, usize, usize) -> Result<SeparationWorkspaceSize, SylvesterError> =
        riemann_encabulator::sylvester::separation_workspace_size;
    // API_SIGNATURE riemann_encabulator::sylvester::sylvester_apply_into
    let _: fn(
        GeneralizedPair<'static>,
        GeneralizedPair<'static>,
        Rational128Matrix<'static>,
        &'static mut [Rational128],
        &'static mut [Rational128],
    ) -> Result<(), SylvesterError> = riemann_encabulator::sylvester::sylvester_apply_into;
    // API_SIGNATURE riemann_encabulator::sylvester::sylvester_matrix_into
    let _: fn(
        GeneralizedPair<'static>,
        GeneralizedPair<'static>,
        usize,
        &'static mut [Rational128],
    ) -> Result<Rational128Matrix<'static>, SylvesterError> =
        riemann_encabulator::sylvester::sylvester_matrix_into;
    // API_TRAIT riemann_encabulator::pencil::GeneralizedPair [Clone]
    {
        fn check<T: Clone>() {}
        check::<GeneralizedPair<'static>>();
    }
    // API_TRAIT riemann_encabulator::pencil::GeneralizedPair [Copy]
    {
        fn check<T: Copy>() {}
        check::<GeneralizedPair<'static>>();
    }
    // API_TRAIT riemann_encabulator::pencil::GeneralizedPair [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<GeneralizedPair<'static>>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [Clone]
    {
        fn check<T: Clone>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [Copy]
    {
        fn check<T: Copy>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [Eq]
    {
        fn check<T: Eq>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::pencil::PencilError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<PencilError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::KernelVerdict [Clone]
    {
        fn check<T: Clone>() {}
        check::<KernelVerdict>();
    }
    // API_TRAIT riemann_encabulator::sylvester::KernelVerdict [Copy]
    {
        fn check<T: Copy>() {}
        check::<KernelVerdict>();
    }
    // API_TRAIT riemann_encabulator::sylvester::KernelVerdict [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<KernelVerdict>();
    }
    // API_TRAIT riemann_encabulator::sylvester::KernelVerdict [Eq]
    {
        fn check<T: Eq>() {}
        check::<KernelVerdict>();
    }
    // API_TRAIT riemann_encabulator::sylvester::KernelVerdict [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<KernelVerdict>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationCertificate [Clone]
    {
        fn check<T: Clone>() {}
        check::<SeparationCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationCertificate [Copy]
    {
        fn check<T: Copy>() {}
        check::<SeparationCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationCertificate [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SeparationCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationWorkspaceSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<SeparationWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationWorkspaceSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<SeparationWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationWorkspaceSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SeparationWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationWorkspaceSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<SeparationWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SeparationWorkspaceSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SeparationWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [Clone]
    {
        fn check<T: Clone>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [Copy]
    {
        fn check<T: Copy>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [Eq]
    {
        fn check<T: Eq>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [From<EliminationError>]
    {
        fn check<T: From<EliminationError>>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<SylvesterError>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterScratch [Clone]
    {
        fn check<T: Clone>() {}
        check::<SylvesterScratch>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterScratch [Copy]
    {
        fn check<T: Copy>() {}
        check::<SylvesterScratch>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterScratch [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SylvesterScratch>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterScratch [Eq]
    {
        fn check<T: Eq>() {}
        check::<SylvesterScratch>();
    }
    // API_TRAIT riemann_encabulator::sylvester::SylvesterScratch [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SylvesterScratch>();
    }
    // API_SIGNATURE riemann_encabulator::core_certificate::CoreShiftEvidence::core_inertia
    let _: fn(CoreShiftEvidence) -> Inertia =
        riemann_encabulator::core_certificate::CoreShiftEvidence::core_inertia;
    // API_SIGNATURE riemann_encabulator::core_certificate::CoreShiftEvidence::leakage_squared
    let _: fn(CoreShiftEvidence) -> Rational128 =
        riemann_encabulator::core_certificate::CoreShiftEvidence::leakage_squared;
    // API_SIGNATURE riemann_encabulator::core_certificate::core_shift_certificate
    let _: fn(
        CoreShiftInput<'static>,
        CoreShiftWorkspace<'static>,
    ) -> Result<CoreShiftVerdict, CoreShiftError> =
        riemann_encabulator::core_certificate::core_shift_certificate;
    // API_SIGNATURE riemann_encabulator::core_certificate::core_shift_workspace_size
    let _: fn(usize, usize) -> Result<CoreShiftWorkspaceSize, CoreShiftError> =
        riemann_encabulator::core_certificate::core_shift_workspace_size;
    // API_SIGNATURE riemann_encabulator::schur_jets::check_schur_series
    let _: fn(
        SchurSeries<'static>,
        &'static [Rational128],
        &'static [Rational128],
        &'static mut [Rational128],
        &'static mut [usize],
    ) -> Result<bool, SchurSeriesError> = riemann_encabulator::schur_jets::check_schur_series;
    // API_SIGNATURE riemann_encabulator::schur_jets::cubic_schur_response
    let _: fn(
        Rational128Matrix<'static>,
        Rational128Matrix<'static>,
        &'static [Rational128],
        &'static [Rational128],
        &'static [Rational128],
        Rational128,
        SchurSeriesWorkspace<'static>,
    ) -> Result<Rational128, SchurSeriesError> =
        riemann_encabulator::schur_jets::cubic_schur_response;
    // API_SIGNATURE riemann_encabulator::schur_jets::schur_series_into
    let _: fn(
        SchurSeries<'static>,
        &'static mut [Rational128],
        &'static mut [Rational128],
        SchurSeriesWorkspace<'static>,
    ) -> Result<(), SchurSeriesError> = riemann_encabulator::schur_jets::schur_series_into;
    // API_SIGNATURE riemann_encabulator::schur_jets::schur_series_workspace_size
    let _: fn(usize) -> Result<SchurSeriesWorkspaceSize, SchurSeriesError> =
        riemann_encabulator::schur_jets::schur_series_workspace_size;
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [Eq]
    {
        fn check<T: Eq>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [From<InertiaError>]
    {
        fn check<T: From<InertiaError>>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<CoreShiftError>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftEvidence [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftEvidence>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftEvidence [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftEvidence>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftEvidence [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftEvidence>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftEvidence [Eq]
    {
        fn check<T: Eq>() {}
        check::<CoreShiftEvidence>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftEvidence [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CoreShiftEvidence>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftInput [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftInput [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftInput [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftRejection [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftRejection>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftRejection [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftRejection>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftRejection [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftRejection>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftRejection [Eq]
    {
        fn check<T: Eq>() {}
        check::<CoreShiftRejection>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftRejection [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CoreShiftRejection>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftScratch [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftScratch>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftScratch [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftScratch>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftScratch [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftScratch>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftScratch [Eq]
    {
        fn check<T: Eq>() {}
        check::<CoreShiftScratch>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftScratch [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CoreShiftScratch>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftVerdict [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftVerdict>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftVerdict [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftVerdict>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftVerdict [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftVerdict>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftVerdict [Eq]
    {
        fn check<T: Eq>() {}
        check::<CoreShiftVerdict>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftVerdict [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CoreShiftVerdict>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftWorkspaceSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<CoreShiftWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftWorkspaceSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<CoreShiftWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftWorkspaceSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CoreShiftWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftWorkspaceSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<CoreShiftWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::core_certificate::CoreShiftWorkspaceSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CoreShiftWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeries [Clone]
    {
        fn check<T: Clone>() {}
        check::<SchurSeries<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeries [Copy]
    {
        fn check<T: Copy>() {}
        check::<SchurSeries<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeries [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SchurSeries<'static>>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [Clone]
    {
        fn check<T: Clone>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [Copy]
    {
        fn check<T: Copy>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [Eq]
    {
        fn check<T: Eq>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<SchurSeriesError>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesWorkspaceSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<SchurSeriesWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesWorkspaceSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<SchurSeriesWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesWorkspaceSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SchurSeriesWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesWorkspaceSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<SchurSeriesWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::schur_jets::SchurSeriesWorkspaceSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SchurSeriesWorkspaceSize>();
    }
}

#[test]
fn p23b_signed_spectral_abel_signatures() {
    use riemann_encabulator::{
        abel::{self, AbelSum},
        signed_spectral::{self, GapBudget, SpectralAtom, SpectralError},
        wide::{Rational128, WideError},
    };

    // API_SIGNATURE riemann_encabulator::abel::prefix_abel
    let _: fn(&[Rational128], &[Rational128]) -> Result<AbelSum, WideError> = abel::prefix_abel;
    // API_SIGNATURE riemann_encabulator::signed_spectral::group_residues_into
    let _: fn(&[SpectralAtom], &mut [SpectralAtom]) -> Result<usize, SpectralError> =
        signed_spectral::group_residues_into;
    // API_SIGNATURE riemann_encabulator::signed_spectral::response
    let _: fn(&[SpectralAtom], Rational128) -> Result<Rational128, SpectralError> =
        signed_spectral::response;
    // API_SIGNATURE riemann_encabulator::signed_spectral::response_derivative
    let _: fn(&[SpectralAtom], Rational128) -> Result<Rational128, SpectralError> =
        signed_spectral::response_derivative;
    // API_SIGNATURE riemann_encabulator::signed_spectral::signed_gap_budget
    let _: fn(&[SpectralAtom], Rational128, Rational128) -> Result<GapBudget, SpectralError> =
        signed_spectral::signed_gap_budget;

    fn record<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
    fn error<T: core::error::Error + core::fmt::Display + From<WideError>>() {}
    // API_TRAIT riemann_encabulator::abel::AbelSum [Clone]
    // API_TRAIT riemann_encabulator::abel::AbelSum [Copy]
    // API_TRAIT riemann_encabulator::abel::AbelSum [Debug]
    // API_TRAIT riemann_encabulator::abel::AbelSum [Eq]
    // API_TRAIT riemann_encabulator::abel::AbelSum [PartialEq]
    record::<AbelSum>();
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralAtom [Clone]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralAtom [Copy]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralAtom [Debug]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralAtom [Eq]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralAtom [PartialEq]
    record::<SpectralAtom>();
    // API_TRAIT riemann_encabulator::signed_spectral::GapBudget [Clone]
    // API_TRAIT riemann_encabulator::signed_spectral::GapBudget [Copy]
    // API_TRAIT riemann_encabulator::signed_spectral::GapBudget [Debug]
    // API_TRAIT riemann_encabulator::signed_spectral::GapBudget [Eq]
    // API_TRAIT riemann_encabulator::signed_spectral::GapBudget [PartialEq]
    record::<GapBudget>();
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [Clone]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [Copy]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [Debug]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [Eq]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [PartialEq]
    record::<SpectralError>();
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [core::error::Error]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [core::fmt::Display]
    // API_TRAIT riemann_encabulator::signed_spectral::SpectralError [From<WideError>]
    error::<SpectralError>();
}

#[test]
fn finite_laguerre_signatures() {
    use riemann_encabulator::{
        orthogonal_poly,
        wide::{Rational128, WideError},
    };
    // API_SIGNATURE riemann_encabulator::orthogonal_poly::factorial_moment
    let _: fn(usize) -> Result<Rational128, WideError> = orthogonal_poly::factorial_moment;
    // API_SIGNATURE riemann_encabulator::orthogonal_poly::monic_laguerre_into
    let _: fn(&mut [Rational128], &mut [Rational128]) -> Result<(), WideError> =
        orthogonal_poly::monic_laguerre_into;
    // API_SIGNATURE riemann_encabulator::orthogonal_poly::check_monic_laguerre
    let _: fn(&[Rational128]) -> Result<bool, WideError> = orthogonal_poly::check_monic_laguerre;
    // API_SIGNATURE riemann_encabulator::orthogonal_poly::factorial_inner_product
    let _: fn(&[Rational128], &[Rational128]) -> Result<Rational128, WideError> =
        orthogonal_poly::factorial_inner_product;
    // API_SIGNATURE riemann_encabulator::orthogonal_poly::scaled_monic_norm_squared
    let _: fn(usize, Rational128) -> Result<Rational128, WideError> =
        orthogonal_poly::scaled_monic_norm_squared;
}

#[test]
fn bounded_filtered_half_and_minor_signatures() {
    use riemann_encabulator::{
        elimination::{EliminationError, RankWorkspace},
        filtered_half::{self, FilteredHalfBasis, FilteredHalfSize, Poincare},
        inertia::{CongruenceOutput, Inertia, InertiaError},
        moment_space::Parity,
        structured_minors::{
            self, CauchyBinet, CauchyBinetWorkspace, Jacobi, JacobiOutput, StructuredError,
        },
        wide::{Rational128, Rational128Matrix, WideError},
    };
    // API_SIGNATURE riemann_encabulator::filtered_half::FilteredHalfBasis::cutoff
    let _: fn(FilteredHalfBasis<'static>) -> usize = filtered_half::FilteredHalfBasis::cutoff;
    const fn cutoff(value: FilteredHalfBasis<'_>) -> usize {
        value.cutoff()
    }
    let _: fn(FilteredHalfBasis<'_>) -> usize = cutoff;
    // API_SIGNATURE riemann_encabulator::filtered_half::FilteredHalfBasis::expected_inertia
    let _: fn(FilteredHalfBasis<'static>) -> Inertia =
        filtered_half::FilteredHalfBasis::expected_inertia;
    const fn expected_inertia(value: FilteredHalfBasis<'_>) -> Inertia {
        value.expected_inertia()
    }
    let _: fn(FilteredHalfBasis<'_>) -> Inertia = expected_inertia;
    // API_SIGNATURE riemann_encabulator::filtered_half::FilteredHalfBasis::matrix
    let _: fn(FilteredHalfBasis<'static>) -> Rational128Matrix<'static> =
        filtered_half::FilteredHalfBasis::matrix;
    const fn matrix(value: FilteredHalfBasis<'_>) -> Rational128Matrix<'_> {
        value.matrix()
    }
    let _: fn(FilteredHalfBasis<'_>) -> Rational128Matrix<'_> = matrix;
    // API_SIGNATURE riemann_encabulator::filtered_half::centered_index_poincare
    let _: fn(&[Rational128]) -> Result<Poincare, WideError> =
        filtered_half::centered_index_poincare;
    // API_SIGNATURE riemann_encabulator::filtered_half::filtered_half_basis_into
    let _: for<'a, 'b> fn(
        usize,
        usize,
        Parity,
        &'a mut [Rational128],
        &'b mut [Rational128],
    ) -> Result<FilteredHalfBasis<'a>, StructuredError> = filtered_half::filtered_half_basis_into;
    // API_SIGNATURE riemann_encabulator::filtered_half::filtered_half_workspace_size
    let _: fn(usize, usize, Parity) -> Result<FilteredHalfSize, WideError> =
        filtered_half::filtered_half_workspace_size;
    // API_SIGNATURE riemann_encabulator::filtered_half::half_aperture_form_into
    let _: fn(FilteredHalfBasis<'_>, &mut [Rational128]) -> Result<(), WideError> =
        filtered_half::half_aperture_form_into;
    // API_SIGNATURE riemann_encabulator::filtered_half::half_aperture_inertia_into
    let _: fn(
        FilteredHalfBasis<'_>,
        &mut [Rational128],
        CongruenceOutput<'_>,
        RankWorkspace<'_>,
    ) -> Result<Inertia, StructuredError> = filtered_half::half_aperture_inertia_into;
    // API_SIGNATURE riemann_encabulator::structured_minors::diagonal_cauchy_binet
    let _: fn(
        Rational128Matrix<'_>,
        &[Rational128],
        usize,
        CauchyBinetWorkspace<'_>,
    ) -> Result<CauchyBinet, StructuredError> = structured_minors::diagonal_cauchy_binet;
    // API_SIGNATURE riemann_encabulator::structured_minors::jacobi_split_into
    let _: fn(
        Rational128Matrix<'_>,
        JacobiOutput<'_>,
        CongruenceOutput<'_>,
        RankWorkspace<'_>,
    ) -> Result<Jacobi, StructuredError> = structured_minors::jacobi_split_into;
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfBasis [Clone]
    {
        fn check<T: Clone>() {}
        check::<FilteredHalfBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfBasis [Copy]
    {
        fn check<T: Copy>() {}
        check::<FilteredHalfBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfBasis [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<FilteredHalfBasis<'static>>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<FilteredHalfSize>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<FilteredHalfSize>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<FilteredHalfSize>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<FilteredHalfSize>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::FilteredHalfSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<FilteredHalfSize>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::Poincare [Clone]
    {
        fn check<T: Clone>() {}
        check::<Poincare>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::Poincare [Copy]
    {
        fn check<T: Copy>() {}
        check::<Poincare>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::Poincare [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<Poincare>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::Poincare [Eq]
    {
        fn check<T: Eq>() {}
        check::<Poincare>();
    }
    // API_TRAIT riemann_encabulator::filtered_half::Poincare [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<Poincare>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::CauchyBinet [Clone]
    {
        fn check<T: Clone>() {}
        check::<CauchyBinet>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::CauchyBinet [Copy]
    {
        fn check<T: Copy>() {}
        check::<CauchyBinet>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::CauchyBinet [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CauchyBinet>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::CauchyBinet [Eq]
    {
        fn check<T: Eq>() {}
        check::<CauchyBinet>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::CauchyBinet [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<CauchyBinet>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::Jacobi [Clone]
    {
        fn check<T: Clone>() {}
        check::<Jacobi>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::Jacobi [Copy]
    {
        fn check<T: Copy>() {}
        check::<Jacobi>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::Jacobi [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<Jacobi>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::Jacobi [Eq]
    {
        fn check<T: Eq>() {}
        check::<Jacobi>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::Jacobi [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<Jacobi>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [Clone]
    {
        fn check<T: Clone>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [Copy]
    {
        fn check<T: Copy>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [Eq]
    {
        fn check<T: Eq>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [From<EliminationError>]
    {
        fn check<T: From<EliminationError>>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [From<InertiaError>]
    {
        fn check<T: From<InertiaError>>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<StructuredError>();
    }
    // API_TRAIT riemann_encabulator::structured_minors::StructuredError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<StructuredError>();
    }
}

#[test]
fn x07_residual_and_transport_signatures() {
    use riemann_encabulator::{metric::PreparedMetric, residual_bounds::*, transport_budget::*, wide::{Rational128, Rational128Matrix, WideError}};
    // API_SIGNATURE riemann_encabulator::residual_bounds::VerifiedCoercivity::lower
    let _: fn(VerifiedCoercivity<'static>) -> Rational128 = riemann_encabulator::residual_bounds::VerifiedCoercivity::lower;
    // API_SIGNATURE riemann_encabulator::residual_bounds::VerifiedCoercivity::original
    let _: fn(VerifiedCoercivity<'static>) -> Rational128Matrix<'static> = riemann_encabulator::residual_bounds::VerifiedCoercivity::original;
    // API_SIGNATURE riemann_encabulator::residual_bounds::check_data_error_bounds
    let _: fn(EnergyProblem<'static>, EnergyProblem<'static>, DataErrorBounds) -> Result<bool,WideError> = riemann_encabulator::residual_bounds::check_data_error_bounds;
    // API_SIGNATURE riemann_encabulator::residual_bounds::checked_perturbed_energy_interval
    let _: fn(EnergyProblem<'static>, EnergyProblem<'static>, &'static [Rational128], DataErrorBounds, Rational128) -> Result<EnergyBounds,ResidualBoundError> = riemann_encabulator::residual_bounds::checked_perturbed_energy_interval;
    // API_SIGNATURE riemann_encabulator::residual_bounds::checked_perturbed_optimum_interval
    let _: fn(EnergyProblem<'static>, EnergyProblem<'static>, VerifiedCoercivity<'static>, &'static [Rational128], NominalResidualBounds) -> Result<EnergyBounds,ResidualBoundError> = riemann_encabulator::residual_bounds::checked_perturbed_optimum_interval;
    // API_SIGNATURE riemann_encabulator::residual_bounds::conditional_energy_interval
    let _: fn(EnergyProblem<'static>, &'static [Rational128], DataErrorBounds, Rational128) -> Result<EnergyBounds,ResidualBoundError> = riemann_encabulator::residual_bounds::conditional_energy_interval;
    // API_SIGNATURE riemann_encabulator::residual_bounds::conditional_optimum_interval
    let _: fn(EnergyProblem<'static>, &'static [Rational128], NominalResidualBounds, Rational128) -> Result<EnergyBounds,ResidualBoundError> = riemann_encabulator::residual_bounds::conditional_optimum_interval;
    // API_SIGNATURE riemann_encabulator::residual_bounds::conditional_true_lower
    let _: fn(VerifiedCoercivity<'static>, Rational128) -> Result<Rational128,ResidualBoundError> = riemann_encabulator::residual_bounds::conditional_true_lower;
    // API_SIGNATURE riemann_encabulator::residual_bounds::exact_energy
    let _: fn(EnergyProblem<'static>, &'static [Rational128]) -> Result<Rational128,WideError> = riemann_encabulator::residual_bounds::exact_energy;
    // API_SIGNATURE riemann_encabulator::residual_bounds::true_optimum_gap_upper
    let _: fn(EnergyProblem<'static>, VerifiedCoercivity<'static>, &'static [Rational128]) -> Result<Rational128,ResidualBoundError> = riemann_encabulator::residual_bounds::true_optimum_gap_upper;
    // API_SIGNATURE riemann_encabulator::residual_bounds::true_optimum_interval
    let _: fn(EnergyProblem<'static>, VerifiedCoercivity<'static>, &'static [Rational128]) -> Result<EnergyBounds,ResidualBoundError> = riemann_encabulator::residual_bounds::true_optimum_interval;
    // API_SIGNATURE riemann_encabulator::residual_bounds::verify_coercivity
    let _: fn(Rational128Matrix<'static>, Rational128, CoercivityWorkspace<'static>) -> Result<VerifiedCoercivity<'static>,ResidualBoundError> = riemann_encabulator::residual_bounds::verify_coercivity;
    // API_SIGNATURE riemann_encabulator::transport_budget::VerifiedTransportOperator::norm_upper
    let _: fn(VerifiedTransportOperator<'static>) -> Rational128 = riemann_encabulator::transport_budget::VerifiedTransportOperator::norm_upper;
    // API_SIGNATURE riemann_encabulator::transport_budget::VerifiedTransportOperator::original
    let _: fn(VerifiedTransportOperator<'static>) -> Rational128Matrix<'static> = riemann_encabulator::transport_budget::VerifiedTransportOperator::original;
    // API_SIGNATURE riemann_encabulator::transport_budget::verify_transport_budget
    let _: fn(TransportSide<'static>, TransportSide<'static>, VerifiedTransportOperator<'static>, PreparedMetric<'static>, TransportAllowances, &'static mut [Rational128]) -> Result<TransportBudget,ResidualBoundError> = riemann_encabulator::transport_budget::verify_transport_budget;
    // API_SIGNATURE riemann_encabulator::transport_budget::verify_transport_inverse
    let _: fn(Rational128Matrix<'static>, Rational128Matrix<'static>, Rational128) -> Result<VerifiedTransportOperator<'static>,ResidualBoundError> = riemann_encabulator::transport_budget::verify_transport_inverse;
    // API_SIGNATURE riemann_encabulator::transport_budget::verify_transport_operator
    let _: fn(Rational128Matrix<'static>, Rational128) -> Result<VerifiedTransportOperator<'static>,ResidualBoundError> = riemann_encabulator::transport_budget::verify_transport_operator;
}

#[test]
fn x07_residual_and_transport_traits() {
    use riemann_encabulator::{inertia::InertiaError, residual_bounds::*, transport_budget::*, wide::WideError};
    fn require_clone<T: Clone>() {}
    fn require_copy<T: Copy>() {}
    fn require_debug<T: core::fmt::Debug>() {}
    fn require_eq<T: Eq>() {}
    fn require_partial_eq<T: PartialEq>() {}
    fn require_display<T: core::fmt::Display>() {}
    fn require_error<T: core::error::Error>() {}
    fn require_from<T: From<E>, E>() {}
    // API_TRAIT riemann_encabulator::residual_bounds::DataErrorBounds [Clone]
    require_clone::<DataErrorBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::DataErrorBounds [Copy]
    require_copy::<DataErrorBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::DataErrorBounds [Debug]
    require_debug::<DataErrorBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::DataErrorBounds [Eq]
    require_eq::<DataErrorBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::DataErrorBounds [PartialEq]
    require_partial_eq::<DataErrorBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyBounds [Clone]
    require_clone::<EnergyBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyBounds [Copy]
    require_copy::<EnergyBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyBounds [Debug]
    require_debug::<EnergyBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyBounds [Eq]
    require_eq::<EnergyBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyBounds [PartialEq]
    require_partial_eq::<EnergyBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyProblem [Clone]
    require_clone::<EnergyProblem<'static>>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyProblem [Copy]
    require_copy::<EnergyProblem<'static>>();
    // API_TRAIT riemann_encabulator::residual_bounds::EnergyProblem [Debug]
    require_debug::<EnergyProblem<'static>>();
    // API_TRAIT riemann_encabulator::residual_bounds::NominalResidualBounds [Clone]
    require_clone::<NominalResidualBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::NominalResidualBounds [Copy]
    require_copy::<NominalResidualBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::NominalResidualBounds [Debug]
    require_debug::<NominalResidualBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::NominalResidualBounds [Eq]
    require_eq::<NominalResidualBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::NominalResidualBounds [PartialEq]
    require_partial_eq::<NominalResidualBounds>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [Clone]
    require_clone::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [Copy]
    require_copy::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [Debug]
    require_debug::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [Eq]
    require_eq::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [From<InertiaError>]
    require_from::<ResidualBoundError, InertiaError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [From<WideError>]
    require_from::<ResidualBoundError, WideError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [PartialEq]
    require_partial_eq::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [core::error::Error]
    require_error::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::ResidualBoundError [core::fmt::Display]
    require_display::<ResidualBoundError>();
    // API_TRAIT riemann_encabulator::residual_bounds::VerifiedCoercivity [Clone]
    require_clone::<VerifiedCoercivity<'static>>();
    // API_TRAIT riemann_encabulator::residual_bounds::VerifiedCoercivity [Copy]
    require_copy::<VerifiedCoercivity<'static>>();
    // API_TRAIT riemann_encabulator::residual_bounds::VerifiedCoercivity [Debug]
    require_debug::<VerifiedCoercivity<'static>>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportAllowances [Clone]
    require_clone::<TransportAllowances>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportAllowances [Copy]
    require_copy::<TransportAllowances>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportAllowances [Debug]
    require_debug::<TransportAllowances>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportAllowances [Eq]
    require_eq::<TransportAllowances>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportAllowances [PartialEq]
    require_partial_eq::<TransportAllowances>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportBudget [Clone]
    require_clone::<TransportBudget>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportBudget [Copy]
    require_copy::<TransportBudget>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportBudget [Debug]
    require_debug::<TransportBudget>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportBudget [Eq]
    require_eq::<TransportBudget>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportBudget [PartialEq]
    require_partial_eq::<TransportBudget>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportSide [Clone]
    require_clone::<TransportSide<'static>>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportSide [Copy]
    require_copy::<TransportSide<'static>>();
    // API_TRAIT riemann_encabulator::transport_budget::TransportSide [Debug]
    require_debug::<TransportSide<'static>>();
    // API_TRAIT riemann_encabulator::transport_budget::VerifiedTransportOperator [Clone]
    require_clone::<VerifiedTransportOperator<'static>>();
    // API_TRAIT riemann_encabulator::transport_budget::VerifiedTransportOperator [Copy]
    require_copy::<VerifiedTransportOperator<'static>>();
    // API_TRAIT riemann_encabulator::transport_budget::VerifiedTransportOperator [Debug]
    require_debug::<VerifiedTransportOperator<'static>>();
}

#[test]
fn x06_projection_and_gram_signatures() {
    use riemann_encabulator::{elimination::RankCertificate, metric::PreparedMetric, projection::*, least_squares::*, wide::{Rational128, Rational128Matrix, WideError}};
    // API_SIGNATURE riemann_encabulator::projection::PreparedProjection::rank
    let _: fn(&'static PreparedProjection<'static>) -> usize = riemann_encabulator::projection::PreparedProjection::rank;
    // API_SIGNATURE riemann_encabulator::projection::check_least_squares
    let _: fn(Rational128Matrix<'static>, PreparedMetric<'static>, &'static [Rational128], &'static [Rational128], &'static [Rational128], Rational128, &'static mut [Rational128]) -> Result<bool,WideError> = riemann_encabulator::projection::check_least_squares;
    // API_SIGNATURE riemann_encabulator::projection::least_squares_into
    let _: fn(&'static PreparedProjection<'static>, &'static [Rational128], &'static mut [Rational128], &'static mut [Rational128], &'static mut [Rational128]) -> Result<Rational128,ProjectionError> = riemann_encabulator::projection::least_squares_into;
    // API_SIGNATURE riemann_encabulator::projection::prepare_projection
    let _: fn(Rational128Matrix<'static>, PreparedMetric<'static>, RankCertificate<'static>, &'static mut [Rational128], &'static mut [usize], &'static mut [Rational128]) -> Result<PreparedProjection<'static>,ProjectionError> = riemann_encabulator::projection::prepare_projection;
    // API_SIGNATURE riemann_encabulator::projection::project_into
    let _: fn(&'static PreparedProjection<'static>, &'static [Rational128], &'static mut [Rational128], &'static mut [Rational128]) -> Result<(),ProjectionError> = riemann_encabulator::projection::project_into;
    // API_SIGNATURE riemann_encabulator::projection::projection_workspace_size
    let _: fn(usize, usize) -> Result<ProjectionWorkspaceSize,WideError> = riemann_encabulator::projection::projection_workspace_size;
    // API_SIGNATURE riemann_encabulator::least_squares::check_gram_innovation
    let _: fn(PreparedMetric<'static>, GramTarget<'static>, GramColumn<'static>, &'static [Rational128], &'static [Rational128], GramInnovation) -> Result<bool,GramFitError> = riemann_encabulator::least_squares::check_gram_innovation;
    // API_SIGNATURE riemann_encabulator::least_squares::check_gram_least_squares
    let _: fn(PreparedMetric<'static>, GramTarget<'static>, &'static [Rational128], Rational128) -> Result<bool,GramFitError> = riemann_encabulator::least_squares::check_gram_least_squares;
    // API_SIGNATURE riemann_encabulator::least_squares::gram_innovation_into
    let _: fn(PreparedMetric<'static>, GramTarget<'static>, GramColumn<'static>, &'static mut [Rational128], &'static mut [Rational128], &'static mut [Rational128]) -> Result<GramInnovation,GramFitError> = riemann_encabulator::least_squares::gram_innovation_into;
    // API_SIGNATURE riemann_encabulator::least_squares::gram_least_squares_into
    let _: fn(PreparedMetric<'static>, GramTarget<'static>, &'static mut [Rational128], &'static mut [Rational128]) -> Result<Rational128,GramFitError> = riemann_encabulator::least_squares::gram_least_squares_into;
}

#[test]
fn x06_projection_and_gram_traits() {
    use riemann_encabulator::{elimination::EliminationError, metric::MetricError, projection::*, least_squares::*, wide::WideError};
    fn require_clone<T: Clone>() {}
    fn require_copy<T: Copy>() {}
    fn require_debug<T: core::fmt::Debug>() {}
    fn require_eq<T: Eq>() {}
    fn require_partial_eq<T: PartialEq>() {}
    fn require_display<T: core::fmt::Display>() {}
    fn require_error<T: core::error::Error>() {}
    fn require_from<T: From<E>, E>() {}
    // API_TRAIT riemann_encabulator::projection::ProjectionError [Clone]
    require_clone::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [Copy]
    require_copy::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [Debug]
    require_debug::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [Eq]
    require_eq::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [From<EliminationError>]
    require_from::<ProjectionError, EliminationError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [From<WideError>]
    require_from::<ProjectionError, WideError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [PartialEq]
    require_partial_eq::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [core::error::Error]
    require_error::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionError [core::fmt::Display]
    require_display::<ProjectionError>();
    // API_TRAIT riemann_encabulator::projection::ProjectionWorkspaceSize [Clone]
    require_clone::<ProjectionWorkspaceSize>();
    // API_TRAIT riemann_encabulator::projection::ProjectionWorkspaceSize [Copy]
    require_copy::<ProjectionWorkspaceSize>();
    // API_TRAIT riemann_encabulator::projection::ProjectionWorkspaceSize [Debug]
    require_debug::<ProjectionWorkspaceSize>();
    // API_TRAIT riemann_encabulator::projection::ProjectionWorkspaceSize [Eq]
    require_eq::<ProjectionWorkspaceSize>();
    // API_TRAIT riemann_encabulator::projection::ProjectionWorkspaceSize [PartialEq]
    require_partial_eq::<ProjectionWorkspaceSize>();
    // API_TRAIT riemann_encabulator::least_squares::GramColumn [Clone]
    require_clone::<GramColumn<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramColumn [Copy]
    require_copy::<GramColumn<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramColumn [Debug]
    require_debug::<GramColumn<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramColumn [Eq]
    require_eq::<GramColumn<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramColumn [PartialEq]
    require_partial_eq::<GramColumn<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [Clone]
    require_clone::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [Copy]
    require_copy::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [Debug]
    require_debug::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [Eq]
    require_eq::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [From<MetricError>]
    require_from::<GramFitError, MetricError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [From<WideError>]
    require_from::<GramFitError, WideError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [PartialEq]
    require_partial_eq::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [core::error::Error]
    require_error::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramFitError [core::fmt::Display]
    require_display::<GramFitError>();
    // API_TRAIT riemann_encabulator::least_squares::GramInnovation [Clone]
    require_clone::<GramInnovation>();
    // API_TRAIT riemann_encabulator::least_squares::GramInnovation [Copy]
    require_copy::<GramInnovation>();
    // API_TRAIT riemann_encabulator::least_squares::GramInnovation [Debug]
    require_debug::<GramInnovation>();
    // API_TRAIT riemann_encabulator::least_squares::GramInnovation [Eq]
    require_eq::<GramInnovation>();
    // API_TRAIT riemann_encabulator::least_squares::GramInnovation [PartialEq]
    require_partial_eq::<GramInnovation>();
    // API_TRAIT riemann_encabulator::least_squares::GramTarget [Clone]
    require_clone::<GramTarget<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramTarget [Copy]
    require_copy::<GramTarget<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramTarget [Debug]
    require_debug::<GramTarget<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramTarget [Eq]
    require_eq::<GramTarget<'static>>();
    // API_TRAIT riemann_encabulator::least_squares::GramTarget [PartialEq]
    require_partial_eq::<GramTarget<'static>>();
}

#[test]
fn x15_s07_atomic_spectral_signatures() {
    use riemann_encabulator::{
        atomic_spectral::{
            self, AtomicError, GroupedPoleTerms, Isolation, IsolationDisk, IsolationRequest,
            PickInertia, PoleError, PolePoint, PoleTerm, RealPoleTable,
        },
        elimination::RankWorkspace,
        inertia::{CongruenceCertificate, InertiaError},
        signed_spectral::{SpectralAtom, SpectralError},
        wide::{Rational128, Rational128Matrix, WideError},
    };

    fn new_table(atoms: &[SpectralAtom]) -> Result<RealPoleTable<'_>, AtomicError> {
        RealPoleTable::new(atoms)
    }
    const fn table_atoms<'a>(table: &RealPoleTable<'a>) -> &'a [SpectralAtom] {
        table.atoms()
    }
    const fn original_terms(terms: GroupedPoleTerms<'_>) -> &[PoleTerm] {
        terms.original()
    }
    const fn grouped_terms(terms: GroupedPoleTerms<'_>) -> &[PoleTerm] {
        terms.groups()
    }
    // API_SIGNATURE riemann_encabulator::atomic_spectral::RealPoleTable::new
    let _: for<'a> fn(&'a [SpectralAtom]) -> Result<RealPoleTable<'a>, AtomicError> = new_table;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::RealPoleTable::atoms
    let _: for<'a, 'b> fn(&'b RealPoleTable<'a>) -> &'a [SpectralAtom] = table_atoms;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::stieltjes_response
    let _: fn(&RealPoleTable<'_>, Rational128) -> Result<Rational128, AtomicError> =
        atomic_spectral::stieltjes_response;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::signed_divided_difference
    let _: fn(&RealPoleTable<'_>, Rational128, Rational128) -> Result<Rational128, AtomicError> =
        atomic_spectral::signed_divided_difference;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::cauchy_samples_into
    let _: fn(&RealPoleTable<'_>, &[Rational128], &mut [Rational128]) -> Result<(), AtomicError> =
        atomic_spectral::cauchy_samples_into;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::signed_pick_gram_into
    let _: fn(
        &RealPoleTable<'_>,
        &[Rational128],
        &mut [Rational128],
        &mut [Rational128],
    ) -> Result<(), AtomicError> = atomic_spectral::signed_pick_gram_into;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::check_signed_pick_gram
    let _: fn(
        &RealPoleTable<'_>,
        &[Rational128],
        Rational128Matrix<'_>,
    ) -> Result<bool, AtomicError> = atomic_spectral::check_signed_pick_gram;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::check_pick_inertia
    let _: fn(
        &RealPoleTable<'_>,
        &[Rational128],
        Rational128Matrix<'_>,
        CongruenceCertificate<'_>,
        RankWorkspace<'_>,
    ) -> Result<Option<PickInertia>, AtomicError> = atomic_spectral::check_pick_inertia;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::GroupedPoleTerms::original
    let _: for<'a> fn(GroupedPoleTerms<'a>) -> &'a [PoleTerm] = original_terms;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::GroupedPoleTerms::groups
    let _: for<'a> fn(GroupedPoleTerms<'a>) -> &'a [PoleTerm] = grouped_terms;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::group_pole_terms_into
    let _: for<'a> fn(
        &'a [PoleTerm],
        &'a mut [PoleTerm],
    ) -> Result<GroupedPoleTerms<'a>, PoleError> = atomic_spectral::group_pole_terms_into;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::rational_pole_jets
    let _: fn(GroupedPoleTerms<'_>, Rational128, &mut [Rational128]) -> Result<(), PoleError> =
        atomic_spectral::rational_pole_jets;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::ordinary_pole_derivative
    let _: fn(Rational128, usize) -> Result<Rational128, PoleError> =
        atomic_spectral::ordinary_pole_derivative;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::signed_laplace_coefficient
    let _: fn(Rational128, usize) -> Result<Rational128, PoleError> =
        atomic_spectral::signed_laplace_coefficient;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::isolated_pole
    let _: fn(&[PolePoint], IsolationRequest) -> Result<Isolation, PoleError> =
        atomic_spectral::isolated_pole;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::verify_isolation
    let _: fn(&[PolePoint], IsolationRequest, Isolation) -> Result<bool, PoleError> =
        atomic_spectral::verify_isolation;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::verify_isolation_radius
    let _: fn(
        &[PolePoint],
        IsolationRequest,
        usize,
        Rational128,
        Rational128,
    ) -> Result<bool, PoleError> = atomic_spectral::verify_isolation_radius;
    // API_SIGNATURE riemann_encabulator::atomic_spectral::rational_isolation_radius
    let _: fn(
        &[PolePoint],
        IsolationRequest,
        IsolationDisk,
        usize,
    ) -> Result<Option<Rational128>, PoleError> = atomic_spectral::rational_isolation_radius;

    fn record<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
    fn error<T: core::error::Error + core::fmt::Display>() {}
    fn converts<F, T: From<F>>() {}
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [PartialEq]
    record::<AtomicError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [core::error::Error]
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [core::fmt::Display]
    error::<AtomicError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [From<InertiaError>]
    converts::<InertiaError, AtomicError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [From<SpectralError>]
    converts::<SpectralError, AtomicError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::AtomicError [From<WideError>]
    converts::<WideError, AtomicError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::GroupedPoleTerms [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::GroupedPoleTerms [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::GroupedPoleTerms [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::GroupedPoleTerms [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::GroupedPoleTerms [PartialEq]
    record::<GroupedPoleTerms<'_>>();
    // API_TRAIT riemann_encabulator::atomic_spectral::Isolation [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::Isolation [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::Isolation [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::Isolation [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::Isolation [PartialEq]
    record::<Isolation>();
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationDisk [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationDisk [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationDisk [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationDisk [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationDisk [PartialEq]
    record::<IsolationDisk>();
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationRequest [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationRequest [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationRequest [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationRequest [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::IsolationRequest [PartialEq]
    record::<IsolationRequest>();
    // API_TRAIT riemann_encabulator::atomic_spectral::PickInertia [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::PickInertia [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::PickInertia [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::PickInertia [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::PickInertia [PartialEq]
    record::<PickInertia>();
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [PartialEq]
    record::<PoleError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [core::error::Error]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [core::fmt::Display]
    error::<PoleError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleError [From<WideError>]
    converts::<WideError, PoleError>();
    // API_TRAIT riemann_encabulator::atomic_spectral::PolePoint [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::PolePoint [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::PolePoint [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::PolePoint [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::PolePoint [PartialEq]
    record::<PolePoint>();
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleTerm [Clone]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleTerm [Copy]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleTerm [Debug]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleTerm [Eq]
    // API_TRAIT riemann_encabulator::atomic_spectral::PoleTerm [PartialEq]
    record::<PoleTerm>();
}

#[test]
fn finite_x10_x11_signatures_and_traits() {
    use riemann_encabulator::{
        elimination::{EliminationError, RankWorkspace},
        ground::*,
        inertia::{CongruenceCertificate, Inertia, InertiaError},
        metric::PreparedMetric,
        projection::ProjectionError,
        spectral_bounds::*,
        spectral_transport::*,
        wide::{Rational128, Rational128Matrix, WideError},
    };
    // API_SIGNATURE riemann_encabulator::ground::CertifiedGround::evidence
    let _: fn(CertifiedGround<'static>) -> GroundClaim<'static> =
        riemann_encabulator::ground::CertifiedGround::evidence;
    // API_SIGNATURE riemann_encabulator::ground::CertifiedGround::multiplicity
    let _: fn(CertifiedGround<'static>) -> usize =
        riemann_encabulator::ground::CertifiedGround::multiplicity;
    // API_SIGNATURE riemann_encabulator::ground::CertifiedGround::pencil
    let _: fn(CertifiedGround<'static>) -> SpectralPencil<'static> =
        riemann_encabulator::ground::CertifiedGround::pencil;
    // API_SIGNATURE riemann_encabulator::ground::FirstBirth::negative_index
    let _: fn(FirstBirth<'static>) -> usize =
        riemann_encabulator::ground::FirstBirth::negative_index;
    // API_SIGNATURE riemann_encabulator::ground::FirstBirth::successor
    let _: fn(FirstBirth<'static>) -> SpectralPencil<'static> =
        riemann_encabulator::ground::FirstBirth::successor;
    // API_SIGNATURE riemann_encabulator::ground::FirstBirth::witness
    let _: fn(FirstBirth<'static>) -> &'static [Rational128] =
        riemann_encabulator::ground::FirstBirth::witness;
    // API_SIGNATURE riemann_encabulator::ground::FirstBirth::witness_energy
    let _: fn(FirstBirth<'static>) -> Rational128 =
        riemann_encabulator::ground::FirstBirth::witness_energy;
    // API_SIGNATURE riemann_encabulator::ground::check_first_birth
    let _: fn(
        SpectralPencil<'static>,
        SpectralPencil<'static>,
        Rational128Matrix<'static>,
        &'static [Rational128],
        &'static mut SpectralWorkspace,
    ) -> Result<Option<FirstBirth<'static>>, SpectralBoundError> =
        riemann_encabulator::ground::check_first_birth;
    // API_SIGNATURE riemann_encabulator::ground::check_ground
    let _: fn(
        SpectralPencil<'static>,
        GroundClaim<'static>,
        &'static mut SpectralWorkspace,
    ) -> Result<Option<CertifiedGround<'static>>, SpectralBoundError> =
        riemann_encabulator::ground::check_ground;
    // API_SIGNATURE riemann_encabulator::ground::check_kernel_step
    let _: fn(
        SpectralPencil<'static>,
        SpectralPencil<'static>,
        Rational128Matrix<'static>,
        Rational128Matrix<'static>,
        &'static mut SpectralWorkspace,
    ) -> Result<Option<KernelStep>, SpectralBoundError> =
        riemann_encabulator::ground::check_kernel_step;
    // API_SIGNATURE riemann_encabulator::ground::check_negative_complement
    let _: fn(
        SpectralPencil<'static>,
        ComplementLine<'static>,
        Rational128Matrix<'static>,
        &'static mut SpectralWorkspace,
    ) -> Result<bool, SpectralBoundError> = riemann_encabulator::ground::check_negative_complement;
    // API_SIGNATURE riemann_encabulator::ground::check_negative_two_plane
    let _: fn(
        SpectralPencil<'static>,
        Rational128Matrix<'static>,
        Rational128,
        &'static mut [Rational128],
    ) -> Result<Option<NegativePlane>, SpectralBoundError> =
        riemann_encabulator::ground::check_negative_two_plane;
    // API_SIGNATURE riemann_encabulator::ground::metric_normalized_shell_scalar
    let _: fn(
        SpectralPencil<'static>,
        SpectralPencil<'static>,
        Rational128Matrix<'static>,
        &'static mut SpectralWorkspace,
    ) -> Result<Option<Rational128>, SpectralBoundError> =
        riemann_encabulator::ground::metric_normalized_shell_scalar;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::ShiftedInertia::inertia
    let _: fn(ShiftedInertia) -> Inertia =
        riemann_encabulator::spectral_bounds::ShiftedInertia::inertia;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::ShiftedInertia::position
    let _: fn(ShiftedInertia, usize) -> Result<EigenvaluePosition, SpectralBoundError> =
        riemann_encabulator::spectral_bounds::ShiftedInertia::position;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::ShiftedInertia::threshold
    let _: fn(ShiftedInertia) -> Rational128 =
        riemann_encabulator::spectral_bounds::ShiftedInertia::threshold;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::SpectralPencil::form
    let _: fn(SpectralPencil<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::spectral_bounds::SpectralPencil::form;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::SpectralPencil::metric
    let _: fn(SpectralPencil<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::spectral_bounds::SpectralPencil::metric;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::SpectralPencil::new
    let _: fn(
        Rational128Matrix<'static>,
        PreparedMetric<'static>,
    ) -> Result<SpectralPencil<'static>, SpectralBoundError> =
        riemann_encabulator::spectral_bounds::SpectralPencil::new;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::SpectralPencil::order
    let _: fn(SpectralPencil<'static>) -> usize =
        riemann_encabulator::spectral_bounds::SpectralPencil::order;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::bracket_eigenvalue
    let _: fn(
        SpectralPencil<'static>,
        usize,
        Rational128,
        Rational128,
        usize,
        &'static mut SpectralWorkspace,
    ) -> Result<EigenvalueBracket, SpectralBoundError> =
        riemann_encabulator::spectral_bounds::bracket_eigenvalue;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::check_shifted_inertia
    let _: fn(
        SpectralPencil<'static>,
        Rational128,
        CongruenceCertificate<'static>,
        &'static mut [Rational128],
        RankWorkspace<'static>,
    ) -> Result<ShiftedInertia, SpectralBoundError> =
        riemann_encabulator::spectral_bounds::check_shifted_inertia;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::shifted_inertia
    let _: fn(
        SpectralPencil<'static>,
        Rational128,
        &'static mut SpectralWorkspace,
    ) -> Result<ShiftedInertia, SpectralBoundError> =
        riemann_encabulator::spectral_bounds::shifted_inertia;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::spectral_workspace_size
    let _: fn(usize) -> Result<SpectralWorkspaceSize, SpectralBoundError> =
        riemann_encabulator::spectral_bounds::spectral_workspace_size;
    // API_TRAIT riemann_encabulator::ground::CertifiedGround [Clone]
    {
        fn check<T: Clone>() {}
        check::<CertifiedGround<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::CertifiedGround [Copy]
    {
        fn check<T: Copy>() {}
        check::<CertifiedGround<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::CertifiedGround [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CertifiedGround<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::ComplementLine [Clone]
    {
        fn check<T: Clone>() {}
        check::<ComplementLine<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::ComplementLine [Copy]
    {
        fn check<T: Copy>() {}
        check::<ComplementLine<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::ComplementLine [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ComplementLine<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::FirstBirth [Clone]
    {
        fn check<T: Clone>() {}
        check::<FirstBirth<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::FirstBirth [Copy]
    {
        fn check<T: Copy>() {}
        check::<FirstBirth<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::FirstBirth [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<FirstBirth<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::GroundClaim [Clone]
    {
        fn check<T: Clone>() {}
        check::<GroundClaim<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::GroundClaim [Copy]
    {
        fn check<T: Copy>() {}
        check::<GroundClaim<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::GroundClaim [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<GroundClaim<'static>>();
    }
    // API_TRAIT riemann_encabulator::ground::KernelStep [Clone]
    {
        fn check<T: Clone>() {}
        check::<KernelStep>();
    }
    // API_TRAIT riemann_encabulator::ground::KernelStep [Copy]
    {
        fn check<T: Copy>() {}
        check::<KernelStep>();
    }
    // API_TRAIT riemann_encabulator::ground::KernelStep [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<KernelStep>();
    }
    // API_TRAIT riemann_encabulator::ground::KernelStep [Eq]
    {
        fn check<T: Eq>() {}
        check::<KernelStep>();
    }
    // API_TRAIT riemann_encabulator::ground::KernelStep [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<KernelStep>();
    }
    // API_TRAIT riemann_encabulator::ground::NegativePlane [Clone]
    {
        fn check<T: Clone>() {}
        check::<NegativePlane>();
    }
    // API_TRAIT riemann_encabulator::ground::NegativePlane [Copy]
    {
        fn check<T: Copy>() {}
        check::<NegativePlane>();
    }
    // API_TRAIT riemann_encabulator::ground::NegativePlane [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<NegativePlane>();
    }
    // API_TRAIT riemann_encabulator::ground::NegativePlane [Eq]
    {
        fn check<T: Eq>() {}
        check::<NegativePlane>();
    }
    // API_TRAIT riemann_encabulator::ground::NegativePlane [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<NegativePlane>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueBracket [Clone]
    {
        fn check<T: Clone>() {}
        check::<EigenvalueBracket>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueBracket [Copy]
    {
        fn check<T: Copy>() {}
        check::<EigenvalueBracket>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueBracket [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<EigenvalueBracket>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueBracket [Eq]
    {
        fn check<T: Eq>() {}
        check::<EigenvalueBracket>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueBracket [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<EigenvalueBracket>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvaluePosition [Clone]
    {
        fn check<T: Clone>() {}
        check::<EigenvaluePosition>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvaluePosition [Copy]
    {
        fn check<T: Copy>() {}
        check::<EigenvaluePosition>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvaluePosition [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<EigenvaluePosition>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvaluePosition [Eq]
    {
        fn check<T: Eq>() {}
        check::<EigenvaluePosition>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvaluePosition [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<EigenvaluePosition>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueTie [Clone]
    {
        fn check<T: Clone>() {}
        check::<EigenvalueTie>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueTie [Copy]
    {
        fn check<T: Copy>() {}
        check::<EigenvalueTie>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueTie [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<EigenvalueTie>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueTie [Eq]
    {
        fn check<T: Eq>() {}
        check::<EigenvalueTie>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::EigenvalueTie [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<EigenvalueTie>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::ShiftedInertia [Clone]
    {
        fn check<T: Clone>() {}
        check::<ShiftedInertia>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::ShiftedInertia [Copy]
    {
        fn check<T: Copy>() {}
        check::<ShiftedInertia>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::ShiftedInertia [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<ShiftedInertia>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::ShiftedInertia [Eq]
    {
        fn check<T: Eq>() {}
        check::<ShiftedInertia>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::ShiftedInertia [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<ShiftedInertia>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [Clone]
    {
        fn check<T: Clone>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [Copy]
    {
        fn check<T: Copy>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [Eq]
    {
        fn check<T: Eq>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [From<EliminationError>]
    {
        fn check<T: From<EliminationError>>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [From<InertiaError>]
    {
        fn check<T: From<InertiaError>>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralBoundError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<SpectralBoundError>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralPencil [Clone]
    {
        fn check<T: Clone>() {}
        check::<SpectralPencil<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralPencil [Copy]
    {
        fn check<T: Copy>() {}
        check::<SpectralPencil<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralPencil [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SpectralPencil<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralWorkspaceSize [Clone]
    {
        fn check<T: Clone>() {}
        check::<SpectralWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralWorkspaceSize [Copy]
    {
        fn check<T: Copy>() {}
        check::<SpectralWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralWorkspaceSize [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SpectralWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralWorkspaceSize [Eq]
    {
        fn check<T: Eq>() {}
        check::<SpectralWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::spectral_bounds::SpectralWorkspaceSize [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<SpectralWorkspaceSize>();
    }
    // API_SIGNATURE riemann_encabulator::spectral_transport::RankOneTransport::defect_rank
    let _: fn(RankOneTransport<'static>) -> usize =
        riemann_encabulator::spectral_transport::RankOneTransport::defect_rank;
    // API_SIGNATURE riemann_encabulator::spectral_transport::RankOneTransport::input
    let _: fn(RankOneTransport<'static>) -> RankOneTransportInput<'static> =
        riemann_encabulator::spectral_transport::RankOneTransport::input;
    // API_SIGNATURE riemann_encabulator::spectral_transport::SelfAdjointOperator::metric
    let _: fn(SelfAdjointOperator<'static>) -> PreparedMetric<'static> =
        riemann_encabulator::spectral_transport::SelfAdjointOperator::metric;
    // API_SIGNATURE riemann_encabulator::spectral_transport::SelfAdjointOperator::operator
    let _: fn(SelfAdjointOperator<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::spectral_transport::SelfAdjointOperator::operator;
    // API_SIGNATURE riemann_encabulator::spectral_transport::SpectralInventory::levels
    let _: fn(SpectralInventory<'static>) -> &'static [Eigenspace<'static>] =
        riemann_encabulator::spectral_transport::SpectralInventory::levels;
    // API_SIGNATURE riemann_encabulator::spectral_transport::TransportResidues::groups
    let _: fn(TransportResidues<'static>) -> &'static [GroupedResidue] =
        riemann_encabulator::spectral_transport::TransportResidues::groups;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_below_spectrum_response
    let _: fn(
        RankOneTransport<'static>,
        SpectralInventory<'static>,
        Rational128,
        &'static [Rational128],
        &'static mut [Rational128],
        &'static mut [i128],
    ) -> Result<TransportResolvent, TransportError> =
        riemann_encabulator::spectral_transport::check_below_spectrum_response;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_complementary_transport
    let _: fn(
        RankOneTransport<'static>,
        RankOneTransport<'static>,
    ) -> Result<bool, TransportError> =
        riemann_encabulator::spectral_transport::check_complementary_transport;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_rank_one_transport
    let _: fn(
        RankOneTransportInput<'static>,
        &'static mut [i128],
    ) -> Result<RankOneTransport<'static>, TransportError> =
        riemann_encabulator::spectral_transport::check_rank_one_transport;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_self_adjoint_operator
    let _: fn(
        Rational128Matrix<'static>,
        PreparedMetric<'static>,
    ) -> Result<SelfAdjointOperator<'static>, TransportError> =
        riemann_encabulator::spectral_transport::check_self_adjoint_operator;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_spectral_inventory
    let _: fn(
        SelfAdjointOperator<'static>,
        &'static [Eigenspace<'static>],
        RankWorkspace<'static>,
    ) -> Result<SpectralInventory<'static>, TransportError> =
        riemann_encabulator::spectral_transport::check_spectral_inventory;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_transport_determinants
    let _: fn(
        RankOneTransport<'static>,
        Rational128,
        &'static mut [Rational128],
        &'static mut [i128],
    ) -> Result<TransportDeterminants, TransportError> =
        riemann_encabulator::spectral_transport::check_transport_determinants;
    // API_SIGNATURE riemann_encabulator::spectral_transport::check_transport_resolvent
    let _: fn(
        RankOneTransport<'static>,
        Rational128,
        &'static [Rational128],
        &'static mut [Rational128],
        &'static mut [i128],
    ) -> Result<TransportResolvent, TransportError> =
        riemann_encabulator::spectral_transport::check_transport_resolvent;
    // API_SIGNATURE riemann_encabulator::spectral_transport::evaluate_transport_residues
    let _: fn(TransportResidues<'static>, Rational128) -> Result<Rational128, TransportError> =
        riemann_encabulator::spectral_transport::evaluate_transport_residues;
    // API_SIGNATURE riemann_encabulator::spectral_transport::grouped_transport_residues_into
    let _: fn(
        RankOneTransport<'static>,
        SpectralInventory<'static>,
        &'static mut [GroupedResidue],
        &'static mut [Rational128],
        SpectralProjectionWorkspace<'static>,
    ) -> Result<TransportResidues<'static>, TransportError> =
        riemann_encabulator::spectral_transport::grouped_transport_residues_into;
    // API_SIGNATURE riemann_encabulator::spectral_transport::normalized_affine_transfer
    let _: fn(
        usize,
        &'static [Rational128],
        &'static [Rational128],
        &'static [Rational128],
    ) -> Result<Option<AffineTransferCoefficients>, TransportError> =
        riemann_encabulator::spectral_transport::normalized_affine_transfer;
    // API_SIGNATURE riemann_encabulator::spectral_transport::project_eigenspace_into
    let _: fn(
        SpectralInventory<'static>,
        usize,
        &'static [Rational128],
        &'static mut [Rational128],
        SpectralProjectionWorkspace<'static>,
    ) -> Result<(), TransportError> =
        riemann_encabulator::spectral_transport::project_eigenspace_into;
    // API_SIGNATURE riemann_encabulator::spectral_transport::transport_resolvent_into
    let _: fn(
        RankOneTransport<'static>,
        Rational128,
        &'static mut [Rational128],
        &'static mut [Rational128],
        &'static mut [i128],
        &'static mut [usize],
    ) -> Result<TransportResolvent, TransportError> =
        riemann_encabulator::spectral_transport::transport_resolvent_into;
    // API_TRAIT riemann_encabulator::spectral_transport::AffineTransferCoefficients [Clone]
    {
        fn check<T: Clone>() {}
        check::<AffineTransferCoefficients>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::AffineTransferCoefficients [Copy]
    {
        fn check<T: Copy>() {}
        check::<AffineTransferCoefficients>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::AffineTransferCoefficients [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<AffineTransferCoefficients>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::AffineTransferCoefficients [Eq]
    {
        fn check<T: Eq>() {}
        check::<AffineTransferCoefficients>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::AffineTransferCoefficients [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<AffineTransferCoefficients>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::Eigenspace [Clone]
    {
        fn check<T: Clone>() {}
        check::<Eigenspace<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::Eigenspace [Copy]
    {
        fn check<T: Copy>() {}
        check::<Eigenspace<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::Eigenspace [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<Eigenspace<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::GroupedResidue [Clone]
    {
        fn check<T: Clone>() {}
        check::<GroupedResidue>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::GroupedResidue [Copy]
    {
        fn check<T: Copy>() {}
        check::<GroupedResidue>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::GroupedResidue [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<GroupedResidue>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::GroupedResidue [Eq]
    {
        fn check<T: Eq>() {}
        check::<GroupedResidue>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::GroupedResidue [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<GroupedResidue>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::RankOneTransport [Clone]
    {
        fn check<T: Clone>() {}
        check::<RankOneTransport<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::RankOneTransport [Copy]
    {
        fn check<T: Copy>() {}
        check::<RankOneTransport<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::RankOneTransport [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<RankOneTransport<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::RankOneTransportInput [Clone]
    {
        fn check<T: Clone>() {}
        check::<RankOneTransportInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::RankOneTransportInput [Copy]
    {
        fn check<T: Copy>() {}
        check::<RankOneTransportInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::RankOneTransportInput [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<RankOneTransportInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::SelfAdjointOperator [Clone]
    {
        fn check<T: Clone>() {}
        check::<SelfAdjointOperator<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::SelfAdjointOperator [Copy]
    {
        fn check<T: Copy>() {}
        check::<SelfAdjointOperator<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::SelfAdjointOperator [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SelfAdjointOperator<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::SpectralInventory [Clone]
    {
        fn check<T: Clone>() {}
        check::<SpectralInventory<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::SpectralInventory [Copy]
    {
        fn check<T: Copy>() {}
        check::<SpectralInventory<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::SpectralInventory [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<SpectralInventory<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportDeterminants [Clone]
    {
        fn check<T: Clone>() {}
        check::<TransportDeterminants>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportDeterminants [Copy]
    {
        fn check<T: Copy>() {}
        check::<TransportDeterminants>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportDeterminants [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<TransportDeterminants>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportDeterminants [Eq]
    {
        fn check<T: Eq>() {}
        check::<TransportDeterminants>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportDeterminants [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<TransportDeterminants>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [Clone]
    {
        fn check<T: Clone>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [Copy]
    {
        fn check<T: Copy>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [Eq]
    {
        fn check<T: Eq>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [From<EliminationError>]
    {
        fn check<T: From<EliminationError>>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [From<ProjectionError>]
    {
        fn check<T: From<ProjectionError>>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [From<WideError>]
    {
        fn check<T: From<WideError>>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [core::error::Error]
    {
        fn check<T: core::error::Error>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportError [core::fmt::Display]
    {
        fn check<T: core::fmt::Display>() {}
        check::<TransportError>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportRejection [Clone]
    {
        fn check<T: Clone>() {}
        check::<TransportRejection>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportRejection [Copy]
    {
        fn check<T: Copy>() {}
        check::<TransportRejection>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportRejection [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<TransportRejection>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportRejection [Eq]
    {
        fn check<T: Eq>() {}
        check::<TransportRejection>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportRejection [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<TransportRejection>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResidues [Clone]
    {
        fn check<T: Clone>() {}
        check::<TransportResidues<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResidues [Copy]
    {
        fn check<T: Copy>() {}
        check::<TransportResidues<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResidues [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<TransportResidues<'static>>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResolvent [Clone]
    {
        fn check<T: Clone>() {}
        check::<TransportResolvent>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResolvent [Copy]
    {
        fn check<T: Copy>() {}
        check::<TransportResolvent>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResolvent [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<TransportResolvent>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResolvent [Eq]
    {
        fn check<T: Eq>() {}
        check::<TransportResolvent>();
    }
    // API_TRAIT riemann_encabulator::spectral_transport::TransportResolvent [PartialEq]
    {
        fn check<T: PartialEq>() {}
        check::<TransportResolvent>();
    }
}

// Remaining selected P24 interfaces, compiled from the external consumer crate.
// Static instantiations check nominal function shapes. The earlier borrowed-value
// probes and the independent compiler audit also exercise lifetime information.

#[test]
fn p24_calibration_interface() {
    use riemann_encabulator::calibration::TwoShellSample;
    use riemann_encabulator::calibration::WeightedTwoShellSample;
    use riemann_encabulator::selector::Bound;
    use riemann_encabulator::selector::Failure;
    use riemann_encabulator::wide::Rational128;

    // API_SIGNATURE riemann_encabulator::calibration::two_shell_bound
    let _: fn([[Rational128; 2]; 2], TwoShellSample) -> Result<Bound, Failure> =
        riemann_encabulator::calibration::two_shell_bound;
    // API_SIGNATURE riemann_encabulator::calibration::weighted_two_shell_bound
    let _: fn([[Rational128; 2]; 2], &'static [WeightedTwoShellSample]) -> Result<Bound, Failure> =
        riemann_encabulator::calibration::weighted_two_shell_bound;
    // API_TRAIT riemann_encabulator::calibration::TwoShellSample [Clone]
    // API_TRAIT riemann_encabulator::calibration::TwoShellSample [Copy]
    // API_TRAIT riemann_encabulator::calibration::TwoShellSample [Debug]
    // API_TRAIT riemann_encabulator::calibration::TwoShellSample [Eq]
    // API_TRAIT riemann_encabulator::calibration::TwoShellSample [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<TwoShellSample>();
    }
    // API_TRAIT riemann_encabulator::calibration::WeightedTwoShellSample [Clone]
    // API_TRAIT riemann_encabulator::calibration::WeightedTwoShellSample [Copy]
    // API_TRAIT riemann_encabulator::calibration::WeightedTwoShellSample [Debug]
    // API_TRAIT riemann_encabulator::calibration::WeightedTwoShellSample [Eq]
    // API_TRAIT riemann_encabulator::calibration::WeightedTwoShellSample [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<WeightedTwoShellSample>();
    }
}

#[test]
fn p24_charges_interface() {
    use riemann_encabulator::Error;
    use riemann_encabulator::charges::ChargeError;
    use riemann_encabulator::charges::ChargeNode;

    // API_SIGNATURE riemann_encabulator::charges::charge_branch_into
    let _: fn(&'static [ChargeNode], i128, usize, &'static mut [usize], &'static mut [i128], &'static mut [usize]) -> Result<usize, ChargeError> =
        riemann_encabulator::charges::charge_branch_into;
    // API_SIGNATURE riemann_encabulator::charges::check_charge_branch
    let _: fn(&'static [ChargeNode], i128, usize, &'static [usize], &'static mut [usize], &'static mut [i128]) -> Result<bool, ChargeError> =
        riemann_encabulator::charges::check_charge_branch;
    // API_TRAIT riemann_encabulator::charges::ChargeError [Clone]
    // API_TRAIT riemann_encabulator::charges::ChargeError [Copy]
    // API_TRAIT riemann_encabulator::charges::ChargeError [Debug]
    // API_TRAIT riemann_encabulator::charges::ChargeError [Eq]
    // API_TRAIT riemann_encabulator::charges::ChargeError [From<Error>]
    // API_TRAIT riemann_encabulator::charges::ChargeError [PartialEq]
    // API_TRAIT riemann_encabulator::charges::ChargeError [core::error::Error]
    // API_TRAIT riemann_encabulator::charges::ChargeError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<Error> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<ChargeError>();
    }
    // API_TRAIT riemann_encabulator::charges::ChargeNode [Clone]
    // API_TRAIT riemann_encabulator::charges::ChargeNode [Copy]
    // API_TRAIT riemann_encabulator::charges::ChargeNode [Debug]
    // API_TRAIT riemann_encabulator::charges::ChargeNode [Eq]
    // API_TRAIT riemann_encabulator::charges::ChargeNode [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ChargeNode>();
    }
}

#[test]
fn p24_charpoly_interface() {
    use riemann_encabulator::charpoly::CharacteristicWorkspace;
    use riemann_encabulator::charpoly::CharacteristicWorkspaceSize;
    use riemann_encabulator::charpoly::RegularShift;
    use riemann_encabulator::charpoly::ShiftError;
    use riemann_encabulator::charpoly::ShiftedForm;
    use riemann_encabulator::charpoly::VerifiedCharacteristic;
    use riemann_encabulator::elimination::EliminationError;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::charpoly::characteristic_polynomial_into
    let _: fn(ShiftedForm<'static>, &'static [Rational128], &'static mut [Rational128], CharacteristicWorkspace<'static>) -> Result<VerifiedCharacteristic<'static>, ShiftError> =
        riemann_encabulator::charpoly::characteristic_polynomial_into;
    // API_SIGNATURE riemann_encabulator::charpoly::characteristic_workspace_size
    let _: fn(usize) -> Result<CharacteristicWorkspaceSize, ShiftError> =
        riemann_encabulator::charpoly::characteristic_workspace_size;
    // API_SIGNATURE riemann_encabulator::charpoly::check_characteristic_bezout
    let _: fn(VerifiedCharacteristic<'static>, VerifiedCharacteristic<'static>, &'static [Rational128], &'static [Rational128], Rational128) -> Result<bool, ShiftError> =
        riemann_encabulator::charpoly::check_characteristic_bezout;
    // API_SIGNATURE riemann_encabulator::charpoly::check_characteristic_polynomial
    let _: fn(ShiftedForm<'static>, &'static [Rational128], &'static [Rational128], &'static mut [Rational128], &'static mut [usize]) -> Result<Option<VerifiedCharacteristic<'static>>, ShiftError> =
        riemann_encabulator::charpoly::check_characteristic_polynomial;
    // API_SIGNATURE riemann_encabulator::charpoly::check_regular_shift
    let _: fn(ShiftedForm<'static>, Rational128, &'static mut [Rational128], &'static mut [usize]) -> Result<bool, ShiftError> =
        riemann_encabulator::charpoly::check_regular_shift;
    // API_SIGNATURE riemann_encabulator::charpoly::select_regular_shift
    let _: fn(ShiftedForm<'static>, &'static [Rational128], &'static mut [Rational128], &'static mut [i128], &'static mut [usize]) -> Result<RegularShift, ShiftError> =
        riemann_encabulator::charpoly::select_regular_shift;
    // API_SIGNATURE riemann_encabulator::charpoly::VerifiedCharacteristic::coefficients
    let _: fn(VerifiedCharacteristic<'static>) -> &'static [Rational128] =
        riemann_encabulator::charpoly::VerifiedCharacteristic::coefficients;
    // API_TRAIT riemann_encabulator::charpoly::CharacteristicWorkspaceSize [Clone]
    // API_TRAIT riemann_encabulator::charpoly::CharacteristicWorkspaceSize [Copy]
    // API_TRAIT riemann_encabulator::charpoly::CharacteristicWorkspaceSize [Debug]
    // API_TRAIT riemann_encabulator::charpoly::CharacteristicWorkspaceSize [Eq]
    // API_TRAIT riemann_encabulator::charpoly::CharacteristicWorkspaceSize [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<CharacteristicWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::charpoly::RegularShift [Clone]
    // API_TRAIT riemann_encabulator::charpoly::RegularShift [Copy]
    // API_TRAIT riemann_encabulator::charpoly::RegularShift [Debug]
    // API_TRAIT riemann_encabulator::charpoly::RegularShift [Eq]
    // API_TRAIT riemann_encabulator::charpoly::RegularShift [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RegularShift>();
    }
    // API_TRAIT riemann_encabulator::charpoly::ShiftedForm [Clone]
    // API_TRAIT riemann_encabulator::charpoly::ShiftedForm [Copy]
    // API_TRAIT riemann_encabulator::charpoly::ShiftedForm [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<ShiftedForm<'static>>();
    }
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [Clone]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [Copy]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [Debug]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [Eq]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [From<EliminationError>]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [From<WideError>]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [PartialEq]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [core::error::Error]
    // API_TRAIT riemann_encabulator::charpoly::ShiftError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<EliminationError> + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<ShiftError>();
    }
    // API_TRAIT riemann_encabulator::charpoly::VerifiedCharacteristic [Clone]
    // API_TRAIT riemann_encabulator::charpoly::VerifiedCharacteristic [Copy]
    // API_TRAIT riemann_encabulator::charpoly::VerifiedCharacteristic [Debug]
    // API_TRAIT riemann_encabulator::charpoly::VerifiedCharacteristic [Eq]
    // API_TRAIT riemann_encabulator::charpoly::VerifiedCharacteristic [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<VerifiedCharacteristic<'static>>();
    }
}

#[test]
fn p24_completion_interface() {
    use riemann_encabulator::completion::CertifiedCompletion;
    use riemann_encabulator::completion::Completion;
    use riemann_encabulator::completion::CompletionError;
    use riemann_encabulator::completion::CompletionRankBound;
    use riemann_encabulator::completion::NonzeroPairing;
    use riemann_encabulator::completion::Restriction;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::completion::CertifiedCompletion::quadratic
    let _: fn(CertifiedCompletion<'static>, &'static [Rational128]) -> Result<Rational128, CompletionError> =
        riemann_encabulator::completion::CertifiedCompletion::quadratic;
    // API_SIGNATURE riemann_encabulator::completion::CertifiedCompletion::rank_bound
    let _: fn(CertifiedCompletion<'static>) -> CompletionRankBound =
        riemann_encabulator::completion::CertifiedCompletion::rank_bound;
    // API_SIGNATURE riemann_encabulator::completion::CertifiedCompletion::vector
    let _: fn(CertifiedCompletion<'static>) -> &'static [Rational128] =
        riemann_encabulator::completion::CertifiedCompletion::vector;
    // API_SIGNATURE riemann_encabulator::completion::check_completion
    let _: fn(Rational128Matrix<'static>, &'static [Rational128]) -> Result<Option<CertifiedCompletion<'static>>, CompletionError> =
        riemann_encabulator::completion::check_completion;
    // API_SIGNATURE riemann_encabulator::completion::check_zero_sum_restriction
    let _: fn(Rational128Matrix<'static>, usize) -> Result<Restriction, CompletionError> =
        riemann_encabulator::completion::check_zero_sum_restriction;
    // API_SIGNATURE riemann_encabulator::completion::completion_vector_into
    let _: fn(Rational128Matrix<'static>, usize, &'static mut [Rational128], &'static mut [Rational128]) -> Result<Completion<'static>, CompletionError> =
        riemann_encabulator::completion::completion_vector_into;
    // API_TRAIT riemann_encabulator::completion::CertifiedCompletion [Clone]
    // API_TRAIT riemann_encabulator::completion::CertifiedCompletion [Copy]
    // API_TRAIT riemann_encabulator::completion::CertifiedCompletion [Debug]
    // API_TRAIT riemann_encabulator::completion::CertifiedCompletion [Eq]
    // API_TRAIT riemann_encabulator::completion::CertifiedCompletion [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<CertifiedCompletion<'static>>();
    }
    // API_TRAIT riemann_encabulator::completion::Completion [Clone]
    // API_TRAIT riemann_encabulator::completion::Completion [Copy]
    // API_TRAIT riemann_encabulator::completion::Completion [Debug]
    // API_TRAIT riemann_encabulator::completion::Completion [Eq]
    // API_TRAIT riemann_encabulator::completion::Completion [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Completion<'static>>();
    }
    // API_TRAIT riemann_encabulator::completion::CompletionError [Clone]
    // API_TRAIT riemann_encabulator::completion::CompletionError [Copy]
    // API_TRAIT riemann_encabulator::completion::CompletionError [Debug]
    // API_TRAIT riemann_encabulator::completion::CompletionError [Eq]
    // API_TRAIT riemann_encabulator::completion::CompletionError [From<WideError>]
    // API_TRAIT riemann_encabulator::completion::CompletionError [PartialEq]
    // API_TRAIT riemann_encabulator::completion::CompletionError [core::error::Error]
    // API_TRAIT riemann_encabulator::completion::CompletionError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<CompletionError>();
    }
    // API_TRAIT riemann_encabulator::completion::CompletionRankBound [Clone]
    // API_TRAIT riemann_encabulator::completion::CompletionRankBound [Copy]
    // API_TRAIT riemann_encabulator::completion::CompletionRankBound [Debug]
    // API_TRAIT riemann_encabulator::completion::CompletionRankBound [Eq]
    // API_TRAIT riemann_encabulator::completion::CompletionRankBound [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<CompletionRankBound>();
    }
    // API_TRAIT riemann_encabulator::completion::NonzeroPairing [Clone]
    // API_TRAIT riemann_encabulator::completion::NonzeroPairing [Copy]
    // API_TRAIT riemann_encabulator::completion::NonzeroPairing [Debug]
    // API_TRAIT riemann_encabulator::completion::NonzeroPairing [Eq]
    // API_TRAIT riemann_encabulator::completion::NonzeroPairing [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<NonzeroPairing>();
    }
    // API_TRAIT riemann_encabulator::completion::Restriction [Clone]
    // API_TRAIT riemann_encabulator::completion::Restriction [Copy]
    // API_TRAIT riemann_encabulator::completion::Restriction [Debug]
    // API_TRAIT riemann_encabulator::completion::Restriction [Eq]
    // API_TRAIT riemann_encabulator::completion::Restriction [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Restriction>();
    }
}

#[test]
fn p24_contact_interface() {
    use riemann_encabulator::contact::ContactError;
    use riemann_encabulator::contact::ContactRejection;
    use riemann_encabulator::contact::StationaryCurvature;
    use riemann_encabulator::contact::StationaryJet;
    use riemann_encabulator::elimination::RankWorkspace;
    use riemann_encabulator::inertia::CongruenceCertificate;
    use riemann_encabulator::inertia::InertiaError;
    use riemann_encabulator::solve::LinearSystem;
    use riemann_encabulator::solve::SolveError;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::contact::check_inherited_first_jet
    let _: fn(&'static LinearSystem<'static>, Rational128Matrix<'static>, Rational128Matrix<'static>, &'static mut [Rational128], &'static mut [usize]) -> Result<bool, ContactError> =
        riemann_encabulator::contact::check_inherited_first_jet;
    // API_SIGNATURE riemann_encabulator::contact::check_mixed_polarization
    let _: fn(Rational128Matrix<'static>, &'static [Rational128], &'static [Rational128], Rational128, &'static mut [Rational128]) -> Result<bool, ContactError> =
        riemann_encabulator::contact::check_mixed_polarization;
    // API_SIGNATURE riemann_encabulator::contact::check_stationary_response
    let _: fn(Rational128Matrix<'static>, StationaryJet<'static>, CongruenceCertificate<'static>, &'static [Rational128], RankWorkspace<'static>) -> Result<StationaryCurvature, ContactError> =
        riemann_encabulator::contact::check_stationary_response;
    // API_SIGNATURE riemann_encabulator::contact::stationary_curvature_into
    let _: fn(&'static LinearSystem<'static>, StationaryJet<'static>, CongruenceCertificate<'static>, &'static mut [Rational128], &'static mut [Rational128], RankWorkspace<'static>) -> Result<StationaryCurvature, ContactError> =
        riemann_encabulator::contact::stationary_curvature_into;
    // API_SIGNATURE riemann_encabulator::contact::stationary_curvature_workspace_size
    let _: fn(usize) -> Result<usize, ContactError> =
        riemann_encabulator::contact::stationary_curvature_workspace_size;
    // API_TRAIT riemann_encabulator::contact::ContactError [Clone]
    // API_TRAIT riemann_encabulator::contact::ContactError [Copy]
    // API_TRAIT riemann_encabulator::contact::ContactError [Debug]
    // API_TRAIT riemann_encabulator::contact::ContactError [Eq]
    // API_TRAIT riemann_encabulator::contact::ContactError [From<InertiaError>]
    // API_TRAIT riemann_encabulator::contact::ContactError [From<SolveError>]
    // API_TRAIT riemann_encabulator::contact::ContactError [From<WideError>]
    // API_TRAIT riemann_encabulator::contact::ContactError [PartialEq]
    // API_TRAIT riemann_encabulator::contact::ContactError [core::error::Error]
    // API_TRAIT riemann_encabulator::contact::ContactError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<InertiaError> + From<SolveError> + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<ContactError>();
    }
    // API_TRAIT riemann_encabulator::contact::ContactRejection [Clone]
    // API_TRAIT riemann_encabulator::contact::ContactRejection [Copy]
    // API_TRAIT riemann_encabulator::contact::ContactRejection [Debug]
    // API_TRAIT riemann_encabulator::contact::ContactRejection [Eq]
    // API_TRAIT riemann_encabulator::contact::ContactRejection [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ContactRejection>();
    }
    // API_TRAIT riemann_encabulator::contact::StationaryCurvature [Clone]
    // API_TRAIT riemann_encabulator::contact::StationaryCurvature [Copy]
    // API_TRAIT riemann_encabulator::contact::StationaryCurvature [Debug]
    // API_TRAIT riemann_encabulator::contact::StationaryCurvature [Eq]
    // API_TRAIT riemann_encabulator::contact::StationaryCurvature [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<StationaryCurvature>();
    }
    // API_TRAIT riemann_encabulator::contact::StationaryJet [Clone]
    // API_TRAIT riemann_encabulator::contact::StationaryJet [Copy]
    // API_TRAIT riemann_encabulator::contact::StationaryJet [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<StationaryJet<'static>>();
    }
}

#[test]
fn p24_dirichlet_interface() {
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::dirichlet::convolve_into
    let _: fn(&'static [Rational128], &'static [Rational128], &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::dirichlet::convolve_into;
    // API_SIGNATURE riemann_encabulator::dirichlet::dirichlet_inverse
    let _: fn(&'static [Rational128], &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::dirichlet::dirichlet_inverse;
    // API_SIGNATURE riemann_encabulator::dirichlet::verify_inverse
    let _: fn(&'static [Rational128], &'static [Rational128]) -> Result<bool, WideError> =
        riemann_encabulator::dirichlet::verify_inverse;
    // API_SIGNATURE riemann_encabulator::dirichlet::weighted_convolution
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128]) -> Result<Rational128, WideError> =
        riemann_encabulator::dirichlet::weighted_convolution;
}

#[test]
fn p24_divisor_defect_interface() {
    use riemann_encabulator::divisor_defect::OmissionCertificate;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::divisor_defect::check_divisor_defects
    let _: fn(&'static [Rational128], &'static [Rational128], &'static mut [i8], &'static mut [Rational128]) -> Result<bool, WideError> =
        riemann_encabulator::divisor_defect::check_divisor_defects;
    // API_SIGNATURE riemann_encabulator::divisor_defect::conditional_raw_residual_lower_bound
    let _: fn(Rational128, Rational128) -> Result<Rational128, WideError> =
        riemann_encabulator::divisor_defect::conditional_raw_residual_lower_bound;
    // API_SIGNATURE riemann_encabulator::divisor_defect::divisor_defect_energy
    let _: fn(&'static [Rational128], &'static [usize], &'static mut [bool]) -> Result<Rational128, WideError> =
        riemann_encabulator::divisor_defect::divisor_defect_energy;
    // API_SIGNATURE riemann_encabulator::divisor_defect::divisor_defects_into
    let _: fn(&'static [Rational128], &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::divisor_defect::divisor_defects_into;
    // API_SIGNATURE riemann_encabulator::divisor_defect::squarefree_omission_certificate
    let _: fn(&'static [Rational128], usize, &'static [usize], &'static mut [Rational128], &'static mut [i8], &'static mut [bool]) -> Result<OmissionCertificate, WideError> =
        riemann_encabulator::divisor_defect::squarefree_omission_certificate;
    // API_TRAIT riemann_encabulator::divisor_defect::OmissionCertificate [Clone]
    // API_TRAIT riemann_encabulator::divisor_defect::OmissionCertificate [Copy]
    // API_TRAIT riemann_encabulator::divisor_defect::OmissionCertificate [Debug]
    // API_TRAIT riemann_encabulator::divisor_defect::OmissionCertificate [Eq]
    // API_TRAIT riemann_encabulator::divisor_defect::OmissionCertificate [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<OmissionCertificate>();
    }
}

#[test]
fn p24_energy_bounds_interface() {
    use riemann_encabulator::energy_bounds::Allocation;
    use riemann_encabulator::energy_bounds::BipolarTransfer;
    use riemann_encabulator::energy_bounds::BudgetIdentity;
    use riemann_encabulator::energy_bounds::HorizonBudget;
    use riemann_encabulator::energy_bounds::JensenBudget;
    use riemann_encabulator::energy_bounds::MomentInterpolation;
    use riemann_encabulator::energy_bounds::NormRatio;
    use riemann_encabulator::energy_bounds::SampleMode;
    use riemann_encabulator::energy_bounds::SelectedPower;
    use riemann_encabulator::energy_bounds::Tradeoff;
    use riemann_encabulator::metric::PreparedMetric;
    use riemann_encabulator::selector::Bound;
    use riemann_encabulator::selector::Failure;
    use riemann_encabulator::survivor::TransferCell;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::energy_bounds::allocation
    let _: fn(PreparedMetric<'static>, &'static [Rational128], &'static [Rational128], &'static [Rational128], Rational128, Rational128) -> Result<Allocation, WideError> =
        riemann_encabulator::energy_bounds::allocation;
    // API_SIGNATURE riemann_encabulator::energy_bounds::balanced_tradeoff
    let _: fn(Tradeoff, Rational128, u64) -> Result<Option<Rational128>, WideError> =
        riemann_encabulator::energy_bounds::balanced_tradeoff;
    // API_SIGNATURE riemann_encabulator::energy_bounds::bipolar_transfer
    let _: fn(&'static [TransferCell]) -> Result<BipolarTransfer, Failure> =
        riemann_encabulator::energy_bounds::bipolar_transfer;
    // API_SIGNATURE riemann_encabulator::energy_bounds::check_horizon_transfer
    let _: fn(HorizonBudget, HorizonBudget) -> Result<bool, WideError> =
        riemann_encabulator::energy_bounds::check_horizon_transfer;
    // API_SIGNATURE riemann_encabulator::energy_bounds::disk_support_bound
    let _: fn(Rational128, Rational128, Rational128, Rational128, Rational128) -> Result<Bound, WideError> =
        riemann_encabulator::energy_bounds::disk_support_bound;
    // API_SIGNATURE riemann_encabulator::energy_bounds::moment_interpolate
    let _: fn(&'static [Rational128], &'static [Rational128], [u64; 3]) -> Result<MomentInterpolation, WideError> =
        riemann_encabulator::energy_bounds::moment_interpolate;
    // API_SIGNATURE riemann_encabulator::energy_bounds::norm_ratio
    let _: fn(PreparedMetric<'static>, &'static [Rational128], &'static [Rational128], &'static [Rational128], Rational128, Rational128) -> Result<NormRatio, WideError> =
        riemann_encabulator::energy_bounds::norm_ratio;
    // API_SIGNATURE riemann_encabulator::energy_bounds::power_guard_holds
    let _: fn(Tradeoff, u64) -> Result<bool, WideError> =
        riemann_encabulator::energy_bounds::power_guard_holds;
    // API_SIGNATURE riemann_encabulator::energy_bounds::selected_young
    let _: fn(SelectedPower, SelectedPower, u64) -> Result<Bound, WideError> =
        riemann_encabulator::energy_bounds::selected_young;
    // API_SIGNATURE riemann_encabulator::energy_bounds::terminal_barrier
    let _: fn(Rational128, Rational128, Rational128, Rational128, Rational128) -> Result<Bound, WideError> =
        riemann_encabulator::energy_bounds::terminal_barrier;
    // API_SIGNATURE riemann_encabulator::energy_bounds::weighted_jensen
    let _: fn(&'static [Rational128], &'static [Rational128], SampleMode, u64) -> Result<JensenBudget, WideError> =
        riemann_encabulator::energy_bounds::weighted_jensen;
    // API_TRAIT riemann_encabulator::energy_bounds::Allocation [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::Allocation [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::Allocation [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::Allocation [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::Allocation [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Allocation>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::BipolarTransfer [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::BipolarTransfer [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::BipolarTransfer [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::BipolarTransfer [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::BipolarTransfer [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<BipolarTransfer>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::BudgetIdentity [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::BudgetIdentity [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::BudgetIdentity [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::BudgetIdentity [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::BudgetIdentity [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<BudgetIdentity>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::HorizonBudget [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::HorizonBudget [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::HorizonBudget [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::HorizonBudget [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::HorizonBudget [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<HorizonBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::JensenBudget [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::JensenBudget [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::JensenBudget [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::JensenBudget [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::JensenBudget [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<JensenBudget>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::MomentInterpolation [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::MomentInterpolation [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::MomentInterpolation [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::MomentInterpolation [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::MomentInterpolation [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<MomentInterpolation>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::NormRatio [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::NormRatio [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::NormRatio [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::NormRatio [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::NormRatio [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<NormRatio>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::SampleMode [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::SampleMode [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::SampleMode [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::SampleMode [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::SampleMode [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<SampleMode>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::SelectedPower [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::SelectedPower [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::SelectedPower [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::SelectedPower [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::SelectedPower [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<SelectedPower>();
    }
    // API_TRAIT riemann_encabulator::energy_bounds::Tradeoff [Clone]
    // API_TRAIT riemann_encabulator::energy_bounds::Tradeoff [Copy]
    // API_TRAIT riemann_encabulator::energy_bounds::Tradeoff [Debug]
    // API_TRAIT riemann_encabulator::energy_bounds::Tradeoff [Eq]
    // API_TRAIT riemann_encabulator::energy_bounds::Tradeoff [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Tradeoff>();
    }
}

#[test]
fn p24_gram_witness_interface() {
    use riemann_encabulator::gram_witness::BackgroundComparison;
    use riemann_encabulator::gram_witness::BlockInertia;
    use riemann_encabulator::gram_witness::CheckedWitness;
    use riemann_encabulator::gram_witness::GramEntries;
    use riemann_encabulator::gram_witness::GramWitnessError;
    use riemann_encabulator::gram_witness::Margin;
    use riemann_encabulator::gram_witness::RankOneWitness;
    use riemann_encabulator::gram_witness::SignedBlock;
    use riemann_encabulator::gram_witness::Witness;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::gram_witness::CheckedWitness::background_energy
    let _: fn(&'static CheckedWitness<'static>, Rational128Matrix<'static>) -> Result<(Rational128, Rational128), GramWitnessError> =
        riemann_encabulator::gram_witness::CheckedWitness::background_energy;
    // API_SIGNATURE riemann_encabulator::gram_witness::CheckedWitness::check_positive
    let _: fn(&'static CheckedWitness<'static>, &'static [Rational128]) -> Result<Margin, GramWitnessError> =
        riemann_encabulator::gram_witness::CheckedWitness::check_positive;
    // API_SIGNATURE riemann_encabulator::gram_witness::CheckedWitness::compare_background
    let _: fn(&'static CheckedWitness<'static>, Rational128Matrix<'static>) -> Result<BackgroundComparison, GramWitnessError> =
        riemann_encabulator::gram_witness::CheckedWitness::compare_background;
    // API_SIGNATURE riemann_encabulator::gram_witness::CheckedWitness::full_target_energy
    let _: fn(&'static CheckedWitness<'static>, Rational128Matrix<'static>) -> Result<Rational128, GramWitnessError> =
        riemann_encabulator::gram_witness::CheckedWitness::full_target_energy;
    // API_SIGNATURE riemann_encabulator::gram_witness::CheckedWitness::positive_into
    let _: fn(&'static CheckedWitness<'static>, &'static mut [Rational128], &'static mut [Rational128]) -> Result<Margin, GramWitnessError> =
        riemann_encabulator::gram_witness::CheckedWitness::positive_into;
    // API_SIGNATURE riemann_encabulator::gram_witness::SignedBlock::check_witness
    let _: fn(SignedBlock<'static>, Witness, &'static [Rational128]) -> Result<CheckedWitness<'static>, GramWitnessError> =
        riemann_encabulator::gram_witness::SignedBlock::check_witness;
    // API_SIGNATURE riemann_encabulator::gram_witness::SignedBlock::energy
    let _: fn(SignedBlock<'static>, &'static [Rational128]) -> Result<Rational128, GramWitnessError> =
        riemann_encabulator::gram_witness::SignedBlock::energy;
    // API_SIGNATURE riemann_encabulator::gram_witness::SignedBlock::negative_rank_one_witness
    let _: fn(SignedBlock<'static>) -> Result<Option<RankOneWitness<'static>>, GramWitnessError> =
        riemann_encabulator::gram_witness::SignedBlock::negative_rank_one_witness;
    // API_SIGNATURE riemann_encabulator::gram_witness::SignedBlock::new
    let _: fn(&'static [Rational128], &'static [Rational128], Rational128) -> Result<SignedBlock<'static>, GramWitnessError> =
        riemann_encabulator::gram_witness::SignedBlock::new;
    // API_SIGNATURE riemann_encabulator::gram_witness::SignedBlock::witness_into
    let _: fn(SignedBlock<'static>, &'static mut [Rational128]) -> Result<Witness, GramWitnessError> =
        riemann_encabulator::gram_witness::SignedBlock::witness_into;
    // API_TRAIT riemann_encabulator::gram_witness::BackgroundComparison [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::BackgroundComparison [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::BackgroundComparison [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::BackgroundComparison [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::BackgroundComparison [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<BackgroundComparison>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::BlockInertia [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::BlockInertia [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::BlockInertia [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::BlockInertia [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::BlockInertia [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<BlockInertia>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::CheckedWitness [Debug]
    {
        fn check<T: core::fmt::Debug>() {}
        check::<CheckedWitness<'static>>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::GramEntries [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::GramEntries [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::GramEntries [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::GramEntries [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::GramEntries [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<GramEntries>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [From<WideError>]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [PartialEq]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [core::error::Error]
    // API_TRAIT riemann_encabulator::gram_witness::GramWitnessError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<GramWitnessError>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::Margin [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::Margin [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::Margin [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::Margin [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::Margin [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Margin>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::RankOneWitness [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::RankOneWitness [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::RankOneWitness [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::RankOneWitness [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::RankOneWitness [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RankOneWitness<'static>>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::SignedBlock [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::SignedBlock [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::SignedBlock [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<SignedBlock<'static>>();
    }
    // API_TRAIT riemann_encabulator::gram_witness::Witness [Clone]
    // API_TRAIT riemann_encabulator::gram_witness::Witness [Copy]
    // API_TRAIT riemann_encabulator::gram_witness::Witness [Debug]
    // API_TRAIT riemann_encabulator::gram_witness::Witness [Eq]
    // API_TRAIT riemann_encabulator::gram_witness::Witness [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Witness>();
    }
}

#[test]
fn p24_hankel_interface() {
    use riemann_encabulator::hankel::CompensatedPolynomialEnergy;
    use riemann_encabulator::hankel::ProductCutoffs;
    use riemann_encabulator::hankel::ProductKernelLedger;
    use riemann_encabulator::hankel::ProductRegionTerms;
    use riemann_encabulator::hankel::VerifiedProductKernel;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::hankel::check_hankel_decomposition
    let _: fn(&'static [u128], &'static [Rational128], &'static [Rational128], Rational128, Rational128Matrix<'static>, Rational128Matrix<'static>, ProductCutoffs) -> Result<Option<VerifiedProductKernel<'static>>, WideError> =
        riemann_encabulator::hankel::check_hankel_decomposition;
    // API_SIGNATURE riemann_encabulator::hankel::ProductCutoffs::new
    let _: fn(u128, u128) -> Result<ProductCutoffs, WideError> =
        riemann_encabulator::hankel::ProductCutoffs::new;
    // API_SIGNATURE riemann_encabulator::hankel::VerifiedProductKernel::check_alias_polynomial
    let _: fn(&'static VerifiedProductKernel<'static>, &'static [Rational128], &'static [Rational128], Rational128, &'static mut [Rational128]) -> Result<Option<CompensatedPolynomialEnergy>, WideError> =
        riemann_encabulator::hankel::VerifiedProductKernel::check_alias_polynomial;
    // API_SIGNATURE riemann_encabulator::hankel::VerifiedProductKernel::ledger
    let _: fn(&'static VerifiedProductKernel<'static>) -> ProductKernelLedger =
        riemann_encabulator::hankel::VerifiedProductKernel::ledger;
    // API_TRAIT riemann_encabulator::hankel::CompensatedPolynomialEnergy [Clone]
    // API_TRAIT riemann_encabulator::hankel::CompensatedPolynomialEnergy [Copy]
    // API_TRAIT riemann_encabulator::hankel::CompensatedPolynomialEnergy [Debug]
    // API_TRAIT riemann_encabulator::hankel::CompensatedPolynomialEnergy [Eq]
    // API_TRAIT riemann_encabulator::hankel::CompensatedPolynomialEnergy [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<CompensatedPolynomialEnergy>();
    }
    // API_TRAIT riemann_encabulator::hankel::ProductCutoffs [Clone]
    // API_TRAIT riemann_encabulator::hankel::ProductCutoffs [Copy]
    // API_TRAIT riemann_encabulator::hankel::ProductCutoffs [Debug]
    // API_TRAIT riemann_encabulator::hankel::ProductCutoffs [Eq]
    // API_TRAIT riemann_encabulator::hankel::ProductCutoffs [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ProductCutoffs>();
    }
    // API_TRAIT riemann_encabulator::hankel::ProductKernelLedger [Clone]
    // API_TRAIT riemann_encabulator::hankel::ProductKernelLedger [Copy]
    // API_TRAIT riemann_encabulator::hankel::ProductKernelLedger [Debug]
    // API_TRAIT riemann_encabulator::hankel::ProductKernelLedger [Eq]
    // API_TRAIT riemann_encabulator::hankel::ProductKernelLedger [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ProductKernelLedger>();
    }
    // API_TRAIT riemann_encabulator::hankel::ProductRegionTerms [Clone]
    // API_TRAIT riemann_encabulator::hankel::ProductRegionTerms [Copy]
    // API_TRAIT riemann_encabulator::hankel::ProductRegionTerms [Debug]
    // API_TRAIT riemann_encabulator::hankel::ProductRegionTerms [Eq]
    // API_TRAIT riemann_encabulator::hankel::ProductRegionTerms [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ProductRegionTerms>();
    }
    // API_TRAIT riemann_encabulator::hankel::VerifiedProductKernel [Clone]
    // API_TRAIT riemann_encabulator::hankel::VerifiedProductKernel [Copy]
    // API_TRAIT riemann_encabulator::hankel::VerifiedProductKernel [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<VerifiedProductKernel<'static>>();
    }
}

#[test]
fn p24_laplace_gram_interface() {
    use riemann_encabulator::laplace_gram::Convention;
    use riemann_encabulator::laplace_gram::LaplaceInnovation;
    use riemann_encabulator::laplace_gram::LaplaceNodes;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::laplace_gram::check_laplace_gram
    let _: fn(&'static LaplaceNodes<'static>, Convention, Rational128Matrix<'static>) -> Result<bool, WideError> =
        riemann_encabulator::laplace_gram::check_laplace_gram;
    // API_SIGNATURE riemann_encabulator::laplace_gram::check_laplace_innovation
    let _: fn(&'static LaplaceNodes<'static>, Convention, Rational128Matrix<'static>, Rational128Matrix<'static>, &'static [Rational128], &'static [Rational128]) -> Result<Option<LaplaceInnovation>, WideError> =
        riemann_encabulator::laplace_gram::check_laplace_innovation;
    // API_SIGNATURE riemann_encabulator::laplace_gram::confluent_laplace_determinant
    let _: fn(&'static LaplaceNodes<'static>) -> Result<Rational128, WideError> =
        riemann_encabulator::laplace_gram::confluent_laplace_determinant;
    // API_SIGNATURE riemann_encabulator::laplace_gram::laplace_gram_into
    let _: fn(&'static LaplaceNodes<'static>, Convention, &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::laplace_gram::laplace_gram_into;
    // API_SIGNATURE riemann_encabulator::laplace_gram::LaplaceNodes::new
    let _: fn(&'static [Rational128], &'static [usize]) -> Result<LaplaceNodes<'static>, WideError> =
        riemann_encabulator::laplace_gram::LaplaceNodes::new;
    // API_SIGNATURE riemann_encabulator::laplace_gram::LaplaceNodes::order
    let _: fn(&'static LaplaceNodes<'static>) -> usize =
        riemann_encabulator::laplace_gram::LaplaceNodes::order;
    // API_TRAIT riemann_encabulator::laplace_gram::Convention [Clone]
    // API_TRAIT riemann_encabulator::laplace_gram::Convention [Copy]
    // API_TRAIT riemann_encabulator::laplace_gram::Convention [Debug]
    // API_TRAIT riemann_encabulator::laplace_gram::Convention [Eq]
    // API_TRAIT riemann_encabulator::laplace_gram::Convention [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Convention>();
    }
    // API_TRAIT riemann_encabulator::laplace_gram::LaplaceInnovation [Clone]
    // API_TRAIT riemann_encabulator::laplace_gram::LaplaceInnovation [Copy]
    // API_TRAIT riemann_encabulator::laplace_gram::LaplaceInnovation [Debug]
    // API_TRAIT riemann_encabulator::laplace_gram::LaplaceInnovation [Eq]
    // API_TRAIT riemann_encabulator::laplace_gram::LaplaceInnovation [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<LaplaceInnovation>();
    }
}

#[test]
fn p24_laurent_interface() {
    use riemann_encabulator::laurent::AffineLedger;
    use riemann_encabulator::laurent::CircleErrors;
    use riemann_encabulator::laurent::Laurent;
    use riemann_encabulator::laurent::LaurentError;
    use riemann_encabulator::laurent::Valuation;
    use riemann_encabulator::laurent::WordLeading;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::laurent::add_into
    let _: fn(Laurent<'static>, Laurent<'static>, i64, &'static mut [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::add_into;
    // API_SIGNATURE riemann_encabulator::laurent::affine_step_into
    let _: fn(AffineLedger<'static>, Laurent<'static>, Laurent<'static>, i64, &'static mut [Rational128], &'static mut [Rational128]) -> Result<AffineLedger<'static>, LaurentError> =
        riemann_encabulator::laurent::affine_step_into;
    // API_SIGNATURE riemann_encabulator::laurent::AffineLedger::corrected_into
    let _: fn(AffineLedger<'static>, i64, &'static mut [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::AffineLedger::corrected_into;
    // API_SIGNATURE riemann_encabulator::laurent::AffineLedger::correction
    let _: fn(AffineLedger<'static>) -> Laurent<'static> =
        riemann_encabulator::laurent::AffineLedger::correction;
    // API_SIGNATURE riemann_encabulator::laurent::AffineLedger::new
    let _: fn(Laurent<'static>, Laurent<'static>) -> AffineLedger<'static> =
        riemann_encabulator::laurent::AffineLedger::new;
    // API_SIGNATURE riemann_encabulator::laurent::AffineLedger::raw
    let _: fn(AffineLedger<'static>) -> Laurent<'static> =
        riemann_encabulator::laurent::AffineLedger::raw;
    // API_SIGNATURE riemann_encabulator::laurent::cauchy_coefficient_bound
    let _: fn(i64, Rational128, CircleErrors) -> Result<Rational128, LaurentError> =
        riemann_encabulator::laurent::cauchy_coefficient_bound;
    // API_SIGNATURE riemann_encabulator::laurent::coefficient_survives
    let _: fn(Rational128, Rational128) -> Result<bool, LaurentError> =
        riemann_encabulator::laurent::coefficient_survives;
    // API_SIGNATURE riemann_encabulator::laurent::invert_into
    let _: fn(Laurent<'static>, i64, &'static mut [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::invert_into;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::coefficient
    let _: fn(Laurent<'static>, i64) -> Result<Rational128, LaurentError> =
        riemann_encabulator::laurent::Laurent::coefficient;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::coefficients
    let _: fn(Laurent<'static>) -> &'static [Rational128] =
        riemann_encabulator::laurent::Laurent::coefficients;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::exact
    let _: fn(i64, &'static [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::Laurent::exact;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::known_below
    let _: fn(Laurent<'static>) -> Option<i64> =
        riemann_encabulator::laurent::Laurent::known_below;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::lower
    let _: fn(Laurent<'static>) -> i64 =
        riemann_encabulator::laurent::Laurent::lower;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::shifted
    let _: fn(Laurent<'static>, i64) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::Laurent::shifted;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::truncated
    let _: fn(i64, &'static [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::Laurent::truncated;
    // API_SIGNATURE riemann_encabulator::laurent::Laurent::valuation
    let _: fn(Laurent<'static>) -> Valuation =
        riemann_encabulator::laurent::Laurent::valuation;
    // API_SIGNATURE riemann_encabulator::laurent::multiply_into
    let _: fn(Laurent<'static>, Laurent<'static>, i64, &'static mut [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::multiply_into;
    // API_SIGNATURE riemann_encabulator::laurent::subtract_into
    let _: fn(Laurent<'static>, Laurent<'static>, i64, &'static mut [Rational128]) -> Result<Laurent<'static>, LaurentError> =
        riemann_encabulator::laurent::subtract_into;
    // API_SIGNATURE riemann_encabulator::laurent::word_leading
    let _: fn(u64, u64, Rational128, Rational128, Rational128) -> Result<WordLeading, LaurentError> =
        riemann_encabulator::laurent::word_leading;
    // API_SIGNATURE riemann_encabulator::laurent::WordLeading::coefficient
    let _: fn(WordLeading) -> Rational128 =
        riemann_encabulator::laurent::WordLeading::coefficient;
    // API_SIGNATURE riemann_encabulator::laurent::WordLeading::order
    let _: fn(WordLeading) -> i64 =
        riemann_encabulator::laurent::WordLeading::order;
    // API_SIGNATURE riemann_encabulator::laurent::WordLeading::residue_or_ordinary_derivative
    let _: fn(WordLeading) -> Result<Rational128, LaurentError> =
        riemann_encabulator::laurent::WordLeading::residue_or_ordinary_derivative;
    // API_TRAIT riemann_encabulator::laurent::AffineLedger [Clone]
    // API_TRAIT riemann_encabulator::laurent::AffineLedger [Copy]
    // API_TRAIT riemann_encabulator::laurent::AffineLedger [Debug]
    // API_TRAIT riemann_encabulator::laurent::AffineLedger [Eq]
    // API_TRAIT riemann_encabulator::laurent::AffineLedger [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<AffineLedger<'static>>();
    }
    // API_TRAIT riemann_encabulator::laurent::CircleErrors [Clone]
    // API_TRAIT riemann_encabulator::laurent::CircleErrors [Copy]
    // API_TRAIT riemann_encabulator::laurent::CircleErrors [Debug]
    // API_TRAIT riemann_encabulator::laurent::CircleErrors [Eq]
    // API_TRAIT riemann_encabulator::laurent::CircleErrors [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<CircleErrors>();
    }
    // API_TRAIT riemann_encabulator::laurent::Laurent [Clone]
    // API_TRAIT riemann_encabulator::laurent::Laurent [Copy]
    // API_TRAIT riemann_encabulator::laurent::Laurent [Debug]
    // API_TRAIT riemann_encabulator::laurent::Laurent [Eq]
    // API_TRAIT riemann_encabulator::laurent::Laurent [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Laurent<'static>>();
    }
    // API_TRAIT riemann_encabulator::laurent::LaurentError [Clone]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [Copy]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [Debug]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [Eq]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [From<WideError>]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [PartialEq]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [core::error::Error]
    // API_TRAIT riemann_encabulator::laurent::LaurentError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<LaurentError>();
    }
    // API_TRAIT riemann_encabulator::laurent::Valuation [Clone]
    // API_TRAIT riemann_encabulator::laurent::Valuation [Copy]
    // API_TRAIT riemann_encabulator::laurent::Valuation [Debug]
    // API_TRAIT riemann_encabulator::laurent::Valuation [Eq]
    // API_TRAIT riemann_encabulator::laurent::Valuation [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Valuation>();
    }
    // API_TRAIT riemann_encabulator::laurent::WordLeading [Clone]
    // API_TRAIT riemann_encabulator::laurent::WordLeading [Copy]
    // API_TRAIT riemann_encabulator::laurent::WordLeading [Debug]
    // API_TRAIT riemann_encabulator::laurent::WordLeading [Eq]
    // API_TRAIT riemann_encabulator::laurent::WordLeading [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<WordLeading>();
    }
}

#[test]
fn p24_mobius_interface() {
    use riemann_encabulator::mobius::HyperbolaTerms;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::mobius::hyperbola_terms
    let _: fn(&'static [Rational128], &'static mut [i8]) -> Result<HyperbolaTerms, WideError> =
        riemann_encabulator::mobius::hyperbola_terms;
    // API_SIGNATURE riemann_encabulator::mobius::mobius_sieve_into
    let _: fn(&'static mut [i8]) -> () =
        riemann_encabulator::mobius::mobius_sieve_into;
    // API_TRAIT riemann_encabulator::mobius::HyperbolaTerms [Clone]
    // API_TRAIT riemann_encabulator::mobius::HyperbolaTerms [Copy]
    // API_TRAIT riemann_encabulator::mobius::HyperbolaTerms [Debug]
    // API_TRAIT riemann_encabulator::mobius::HyperbolaTerms [Eq]
    // API_TRAIT riemann_encabulator::mobius::HyperbolaTerms [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<HyperbolaTerms>();
    }
}

#[test]
fn p24_moment_jets_interface() {
    use riemann_encabulator::moment_jets::RieszChannels;
    use riemann_encabulator::moment_jets::RieszContext;
    use riemann_encabulator::moment_jets::RieszEndpoint;
    use riemann_encabulator::moment_jets::RieszLedger;
    use riemann_encabulator::moment_jets::ScaledMomentJet;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::moment_jets::check_riesz_step
    let _: fn(RieszLedger<'static>, RieszLedger<'static>, RieszEndpoint) -> Result<bool, WideError> =
        riemann_encabulator::moment_jets::check_riesz_step;
    // API_SIGNATURE riemann_encabulator::moment_jets::check_seam_jets
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128]) -> Result<bool, WideError> =
        riemann_encabulator::moment_jets::check_seam_jets;
    // API_SIGNATURE riemann_encabulator::moment_jets::polynomial_moment_contraction
    let _: fn(&'static [Rational128], &'static [Rational128], &'static mut [Rational128]) -> Result<Rational128, WideError> =
        riemann_encabulator::moment_jets::polynomial_moment_contraction;
    // API_SIGNATURE riemann_encabulator::moment_jets::scaled_ordinary_moment_jet
    let _: fn(&'static [Rational128], usize, &'static mut [Rational128]) -> Result<ScaledMomentJet, WideError> =
        riemann_encabulator::moment_jets::scaled_ordinary_moment_jet;
    // API_SIGNATURE riemann_encabulator::moment_jets::ScaledMomentJet::order
    let _: fn(ScaledMomentJet) -> usize =
        riemann_encabulator::moment_jets::ScaledMomentJet::order;
    // API_SIGNATURE riemann_encabulator::moment_jets::ScaledMomentJet::ordinary
    let _: fn(ScaledMomentJet) -> Rational128 =
        riemann_encabulator::moment_jets::ScaledMomentJet::ordinary;
    // API_SIGNATURE riemann_encabulator::moment_jets::ScaledMomentJet::taylor
    let _: fn(ScaledMomentJet) -> Result<Rational128, WideError> =
        riemann_encabulator::moment_jets::ScaledMomentJet::taylor;
    // API_TRAIT riemann_encabulator::moment_jets::RieszChannels [Clone]
    // API_TRAIT riemann_encabulator::moment_jets::RieszChannels [Copy]
    // API_TRAIT riemann_encabulator::moment_jets::RieszChannels [Debug]
    // API_TRAIT riemann_encabulator::moment_jets::RieszChannels [Eq]
    // API_TRAIT riemann_encabulator::moment_jets::RieszChannels [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RieszChannels>();
    }
    // API_TRAIT riemann_encabulator::moment_jets::RieszContext [Clone]
    // API_TRAIT riemann_encabulator::moment_jets::RieszContext [Copy]
    // API_TRAIT riemann_encabulator::moment_jets::RieszContext [Debug]
    // API_TRAIT riemann_encabulator::moment_jets::RieszContext [Eq]
    // API_TRAIT riemann_encabulator::moment_jets::RieszContext [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RieszContext<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_jets::RieszEndpoint [Clone]
    // API_TRAIT riemann_encabulator::moment_jets::RieszEndpoint [Copy]
    // API_TRAIT riemann_encabulator::moment_jets::RieszEndpoint [Debug]
    // API_TRAIT riemann_encabulator::moment_jets::RieszEndpoint [Eq]
    // API_TRAIT riemann_encabulator::moment_jets::RieszEndpoint [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RieszEndpoint>();
    }
    // API_TRAIT riemann_encabulator::moment_jets::RieszLedger [Clone]
    // API_TRAIT riemann_encabulator::moment_jets::RieszLedger [Copy]
    // API_TRAIT riemann_encabulator::moment_jets::RieszLedger [Debug]
    // API_TRAIT riemann_encabulator::moment_jets::RieszLedger [Eq]
    // API_TRAIT riemann_encabulator::moment_jets::RieszLedger [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RieszLedger<'static>>();
    }
    // API_TRAIT riemann_encabulator::moment_jets::ScaledMomentJet [Clone]
    // API_TRAIT riemann_encabulator::moment_jets::ScaledMomentJet [Copy]
    // API_TRAIT riemann_encabulator::moment_jets::ScaledMomentJet [Debug]
    // API_TRAIT riemann_encabulator::moment_jets::ScaledMomentJet [Eq]
    // API_TRAIT riemann_encabulator::moment_jets::ScaledMomentJet [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ScaledMomentJet>();
    }
}

#[test]
fn p24_moment_kernel_interface() {
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::moment_kernel::check_kernel_error
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128], Rational128Matrix<'static>, Rational128) -> Result<Option<Rational128>, WideError> =
        riemann_encabulator::moment_kernel::check_kernel_error;
    // API_SIGNATURE riemann_encabulator::moment_kernel::polynomial_kernel_energy
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128], &'static mut [Rational128]) -> Result<Rational128, WideError> =
        riemann_encabulator::moment_kernel::polynomial_kernel_energy;
}

#[test]
fn p24_observations_interface() {
    use riemann_encabulator::elimination::EliminationError;
    use riemann_encabulator::elimination::RankWorkspace;
    use riemann_encabulator::observations::BlindKernel;
    use riemann_encabulator::observations::KrylovCertificate;
    use riemann_encabulator::observations::KrylovOutput;
    use riemann_encabulator::observations::KrylovSpan;
    use riemann_encabulator::observations::KrylovStart;
    use riemann_encabulator::observations::KrylovWorkspace;
    use riemann_encabulator::observations::KrylovWorkspaceSize;
    use riemann_encabulator::observations::ObservationError;
    use riemann_encabulator::observations::ObservationGram;
    use riemann_encabulator::observations::ObservationWorkspaceSize;
    use riemann_encabulator::solve::SolveError;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::observations::blind_kernel_basis_into
    let _: fn(ObservationGram<'static>, &'static mut [Rational128], RankWorkspace<'static>) -> Result<BlindKernel<'static>, ObservationError> =
        riemann_encabulator::observations::blind_kernel_basis_into;
    // API_SIGNATURE riemann_encabulator::observations::BlindKernel::basis
    let _: fn(BlindKernel<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::observations::BlindKernel::basis;
    // API_SIGNATURE riemann_encabulator::observations::BlindKernel::covers_all_powers
    let _: fn(BlindKernel<'static>) -> bool =
        riemann_encabulator::observations::BlindKernel::covers_all_powers;
    // API_SIGNATURE riemann_encabulator::observations::BlindKernel::horizon
    let _: fn(BlindKernel<'static>) -> usize =
        riemann_encabulator::observations::BlindKernel::horizon;
    // API_SIGNATURE riemann_encabulator::observations::check_blind_kernel_basis
    let _: fn(ObservationGram<'static>, Rational128Matrix<'static>, RankWorkspace<'static>) -> Result<bool, ObservationError> =
        riemann_encabulator::observations::check_blind_kernel_basis;
    // API_SIGNATURE riemann_encabulator::observations::check_krylov_span
    let _: fn(Rational128Matrix<'static>, &'static [Rational128], KrylovStart, KrylovCertificate<'static>, KrylovWorkspace<'static>) -> Result<Option<KrylovSpan<'static>>, ObservationError> =
        riemann_encabulator::observations::check_krylov_span;
    // API_SIGNATURE riemann_encabulator::observations::krylov_span_into
    let _: fn(Rational128Matrix<'static>, &'static [Rational128], KrylovStart, KrylovOutput<'static>, KrylovWorkspace<'static>) -> Result<KrylovSpan<'static>, ObservationError> =
        riemann_encabulator::observations::krylov_span_into;
    // API_SIGNATURE riemann_encabulator::observations::krylov_workspace_size
    let _: fn(usize) -> Result<KrylovWorkspaceSize, ObservationError> =
        riemann_encabulator::observations::krylov_workspace_size;
    // API_SIGNATURE riemann_encabulator::observations::KrylovSpan::certificate
    let _: fn(KrylovSpan<'static>) -> KrylovCertificate<'static> =
        riemann_encabulator::observations::KrylovSpan::certificate;
    // API_SIGNATURE riemann_encabulator::observations::KrylovSpan::is_cyclic
    let _: fn(KrylovSpan<'static>) -> bool =
        riemann_encabulator::observations::KrylovSpan::is_cyclic;
    // API_SIGNATURE riemann_encabulator::observations::KrylovSpan::rank
    let _: fn(KrylovSpan<'static>) -> usize =
        riemann_encabulator::observations::KrylovSpan::rank;
    // API_SIGNATURE riemann_encabulator::observations::KrylovSpan::start
    let _: fn(KrylovSpan<'static>) -> KrylovStart =
        riemann_encabulator::observations::KrylovSpan::start;
    // API_SIGNATURE riemann_encabulator::observations::observation_gram_into
    let _: fn(Rational128Matrix<'static>, Rational128Matrix<'static>, usize, &'static mut [Rational128], &'static mut [Rational128]) -> Result<ObservationGram<'static>, ObservationError> =
        riemann_encabulator::observations::observation_gram_into;
    // API_SIGNATURE riemann_encabulator::observations::observation_workspace_size
    let _: fn(usize, usize, usize) -> Result<ObservationWorkspaceSize, ObservationError> =
        riemann_encabulator::observations::observation_workspace_size;
    // API_SIGNATURE riemann_encabulator::observations::ObservationGram::covers_all_powers
    let _: fn(ObservationGram<'static>) -> bool =
        riemann_encabulator::observations::ObservationGram::covers_all_powers;
    // API_SIGNATURE riemann_encabulator::observations::ObservationGram::horizon
    let _: fn(ObservationGram<'static>) -> usize =
        riemann_encabulator::observations::ObservationGram::horizon;
    // API_SIGNATURE riemann_encabulator::observations::ObservationGram::matrix
    let _: fn(ObservationGram<'static>) -> Rational128Matrix<'static> =
        riemann_encabulator::observations::ObservationGram::matrix;
    // API_TRAIT riemann_encabulator::observations::BlindKernel [Clone]
    // API_TRAIT riemann_encabulator::observations::BlindKernel [Copy]
    // API_TRAIT riemann_encabulator::observations::BlindKernel [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<BlindKernel<'static>>();
    }
    // API_TRAIT riemann_encabulator::observations::KrylovCertificate [Clone]
    // API_TRAIT riemann_encabulator::observations::KrylovCertificate [Copy]
    // API_TRAIT riemann_encabulator::observations::KrylovCertificate [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<KrylovCertificate<'static>>();
    }
    // API_TRAIT riemann_encabulator::observations::KrylovSpan [Clone]
    // API_TRAIT riemann_encabulator::observations::KrylovSpan [Copy]
    // API_TRAIT riemann_encabulator::observations::KrylovSpan [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<KrylovSpan<'static>>();
    }
    // API_TRAIT riemann_encabulator::observations::KrylovStart [Clone]
    // API_TRAIT riemann_encabulator::observations::KrylovStart [Copy]
    // API_TRAIT riemann_encabulator::observations::KrylovStart [Debug]
    // API_TRAIT riemann_encabulator::observations::KrylovStart [Eq]
    // API_TRAIT riemann_encabulator::observations::KrylovStart [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<KrylovStart>();
    }
    // API_TRAIT riemann_encabulator::observations::KrylovWorkspaceSize [Clone]
    // API_TRAIT riemann_encabulator::observations::KrylovWorkspaceSize [Copy]
    // API_TRAIT riemann_encabulator::observations::KrylovWorkspaceSize [Debug]
    // API_TRAIT riemann_encabulator::observations::KrylovWorkspaceSize [Eq]
    // API_TRAIT riemann_encabulator::observations::KrylovWorkspaceSize [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<KrylovWorkspaceSize>();
    }
    // API_TRAIT riemann_encabulator::observations::ObservationError [Clone]
    // API_TRAIT riemann_encabulator::observations::ObservationError [Copy]
    // API_TRAIT riemann_encabulator::observations::ObservationError [Debug]
    // API_TRAIT riemann_encabulator::observations::ObservationError [Eq]
    // API_TRAIT riemann_encabulator::observations::ObservationError [From<EliminationError>]
    // API_TRAIT riemann_encabulator::observations::ObservationError [From<SolveError>]
    // API_TRAIT riemann_encabulator::observations::ObservationError [From<WideError>]
    // API_TRAIT riemann_encabulator::observations::ObservationError [PartialEq]
    // API_TRAIT riemann_encabulator::observations::ObservationError [core::error::Error]
    // API_TRAIT riemann_encabulator::observations::ObservationError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<EliminationError> + From<SolveError> + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<ObservationError>();
    }
    // API_TRAIT riemann_encabulator::observations::ObservationGram [Clone]
    // API_TRAIT riemann_encabulator::observations::ObservationGram [Copy]
    // API_TRAIT riemann_encabulator::observations::ObservationGram [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<ObservationGram<'static>>();
    }
    // API_TRAIT riemann_encabulator::observations::ObservationWorkspaceSize [Clone]
    // API_TRAIT riemann_encabulator::observations::ObservationWorkspaceSize [Copy]
    // API_TRAIT riemann_encabulator::observations::ObservationWorkspaceSize [Debug]
    // API_TRAIT riemann_encabulator::observations::ObservationWorkspaceSize [Eq]
    // API_TRAIT riemann_encabulator::observations::ObservationWorkspaceSize [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ObservationWorkspaceSize>();
    }
}

#[test]
fn p24_periodic_interface() {
    use riemann_encabulator::periodic::AbelTailCertificate;
    use riemann_encabulator::periodic::Bernoulli;
    use riemann_encabulator::periodic::PeriodicCells;
    use riemann_encabulator::periodic::PeriodicCoefficient;
    use riemann_encabulator::periodic::PeriodicError;
    use riemann_encabulator::periodic::ScaledFejer;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::periodic::bernoulli
    let _: fn(Rational128) -> Result<Bernoulli, WideError> =
        riemann_encabulator::periodic::bernoulli;
    // API_SIGNATURE riemann_encabulator::periodic::certify_abel_tail
    let _: fn(PeriodicCells<'static>, usize, usize) -> Result<AbelTailCertificate, PeriodicError> =
        riemann_encabulator::periodic::certify_abel_tail;
    // API_SIGNATURE riemann_encabulator::periodic::frac
    let _: fn(Rational128) -> Result<Rational128, WideError> =
        riemann_encabulator::periodic::frac;
    // API_SIGNATURE riemann_encabulator::periodic::periodic_cell_period
    let _: fn(&'static [PeriodicCoefficient], usize) -> Result<usize, PeriodicError> =
        riemann_encabulator::periodic::periodic_cell_period;
    // API_SIGNATURE riemann_encabulator::periodic::periodic_cells_into
    let _: fn(&'static [PeriodicCoefficient], usize, &'static mut [Rational128]) -> Result<PeriodicCells<'static>, PeriodicError> =
        riemann_encabulator::periodic::periodic_cells_into;
    // API_SIGNATURE riemann_encabulator::periodic::PeriodicCells::cell
    let _: fn(&'static PeriodicCells<'static>, usize) -> Rational128 =
        riemann_encabulator::periodic::PeriodicCells::cell;
    // API_SIGNATURE riemann_encabulator::periodic::PeriodicCells::cells
    let _: fn(&'static PeriodicCells<'static>) -> &'static [Rational128] =
        riemann_encabulator::periodic::PeriodicCells::cells;
    // API_SIGNATURE riemann_encabulator::periodic::scaled_fejer
    let _: fn(Rational128) -> Result<ScaledFejer, WideError> =
        riemann_encabulator::periodic::scaled_fejer;
    // API_TRAIT riemann_encabulator::periodic::AbelTailCertificate [Clone]
    // API_TRAIT riemann_encabulator::periodic::AbelTailCertificate [Copy]
    // API_TRAIT riemann_encabulator::periodic::AbelTailCertificate [Debug]
    // API_TRAIT riemann_encabulator::periodic::AbelTailCertificate [Eq]
    // API_TRAIT riemann_encabulator::periodic::AbelTailCertificate [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<AbelTailCertificate>();
    }
    // API_TRAIT riemann_encabulator::periodic::Bernoulli [Clone]
    // API_TRAIT riemann_encabulator::periodic::Bernoulli [Copy]
    // API_TRAIT riemann_encabulator::periodic::Bernoulli [Debug]
    // API_TRAIT riemann_encabulator::periodic::Bernoulli [Eq]
    // API_TRAIT riemann_encabulator::periodic::Bernoulli [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Bernoulli>();
    }
    // API_TRAIT riemann_encabulator::periodic::PeriodicCells [Clone]
    // API_TRAIT riemann_encabulator::periodic::PeriodicCells [Copy]
    // API_TRAIT riemann_encabulator::periodic::PeriodicCells [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<PeriodicCells<'static>>();
    }
    // API_TRAIT riemann_encabulator::periodic::PeriodicCoefficient [Clone]
    // API_TRAIT riemann_encabulator::periodic::PeriodicCoefficient [Copy]
    // API_TRAIT riemann_encabulator::periodic::PeriodicCoefficient [Debug]
    // API_TRAIT riemann_encabulator::periodic::PeriodicCoefficient [Eq]
    // API_TRAIT riemann_encabulator::periodic::PeriodicCoefficient [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PeriodicCoefficient>();
    }
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [Clone]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [Copy]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [Debug]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [Eq]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [From<WideError>]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [PartialEq]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [core::error::Error]
    // API_TRAIT riemann_encabulator::periodic::PeriodicError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<PeriodicError>();
    }
    // API_TRAIT riemann_encabulator::periodic::ScaledFejer [Clone]
    // API_TRAIT riemann_encabulator::periodic::ScaledFejer [Copy]
    // API_TRAIT riemann_encabulator::periodic::ScaledFejer [Debug]
    // API_TRAIT riemann_encabulator::periodic::ScaledFejer [Eq]
    // API_TRAIT riemann_encabulator::periodic::ScaledFejer [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ScaledFejer>();
    }
}

#[test]
fn p24_piecewise_interface() {
    use riemann_encabulator::piecewise::IntegralWorkspace;
    use riemann_encabulator::piecewise::PolynomialCells;
    use riemann_encabulator::piecewise::Side;
    use riemann_encabulator::signed_atoms::CanonicalAtoms;
    use riemann_encabulator::signed_atoms::WeightedMass;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::piecewise::bernstein_bounds_hold
    let _: fn(&'static PolynomialCells<'static>, Rational128, Rational128) -> Result<bool, WideError> =
        riemann_encabulator::piecewise::bernstein_bounds_hold;
    // API_SIGNATURE riemann_encabulator::piecewise::check_gluing
    let _: fn(&'static PolynomialCells<'static>, &'static mut [Rational128], &'static mut [Rational128]) -> Result<bool, WideError> =
        riemann_encabulator::piecewise::check_gluing;
    // API_SIGNATURE riemann_encabulator::piecewise::check_lipschitz
    let _: fn(&'static PolynomialCells<'static>, Rational128) -> Result<bool, WideError> =
        riemann_encabulator::piecewise::check_lipschitz;
    // API_SIGNATURE riemann_encabulator::piecewise::endpoint_jet_into
    let _: fn(&'static PolynomialCells<'static>, usize, Side, &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::piecewise::endpoint_jet_into;
    // API_SIGNATURE riemann_encabulator::piecewise::eval
    let _: fn(&'static PolynomialCells<'static>, Rational128) -> Result<Option<Rational128>, WideError> =
        riemann_encabulator::piecewise::eval;
    // API_SIGNATURE riemann_encabulator::piecewise::integrate_product
    let _: fn(&'static PolynomialCells<'static>, &'static PolynomialCells<'static>, Option<&'static PolynomialCells<'static>>, IntegralWorkspace<'static>) -> Result<Rational128, WideError> =
        riemann_encabulator::piecewise::integrate_product;
    // API_SIGNATURE riemann_encabulator::piecewise::PolynomialCells::coefficients
    let _: fn(&'static PolynomialCells<'static>) -> &'static [&'static [Rational128]] =
        riemann_encabulator::piecewise::PolynomialCells::coefficients;
    // API_SIGNATURE riemann_encabulator::piecewise::PolynomialCells::knots
    let _: fn(&'static PolynomialCells<'static>) -> &'static [Rational128] =
        riemann_encabulator::piecewise::PolynomialCells::knots;
    // API_SIGNATURE riemann_encabulator::piecewise::PolynomialCells::new
    let _: fn(&'static [Rational128], &'static [&'static [Rational128]]) -> Result<PolynomialCells<'static>, WideError> =
        riemann_encabulator::piecewise::PolynomialCells::new;
    // API_SIGNATURE riemann_encabulator::piecewise::tent_interpolation_budget
    let _: fn([Rational128; 2], [Rational128; 2], Rational128, Rational128) -> Result<(Rational128, Rational128), WideError> =
        riemann_encabulator::piecewise::tent_interpolation_budget;
    // API_SIGNATURE riemann_encabulator::piecewise::tent_pairing
    let _: fn(&'static CanonicalAtoms<'static>, i128) -> Result<WeightedMass, WideError> =
        riemann_encabulator::piecewise::tent_pairing;
    // API_SIGNATURE riemann_encabulator::piecewise::weighted_gram_into
    let _: fn(&'static [PolynomialCells<'static>], Option<&'static PolynomialCells<'static>>, &'static mut [Rational128], IntegralWorkspace<'static>) -> Result<bool, WideError> =
        riemann_encabulator::piecewise::weighted_gram_into;
    // API_TRAIT riemann_encabulator::piecewise::Side [Clone]
    // API_TRAIT riemann_encabulator::piecewise::Side [Copy]
    // API_TRAIT riemann_encabulator::piecewise::Side [Debug]
    // API_TRAIT riemann_encabulator::piecewise::Side [Eq]
    // API_TRAIT riemann_encabulator::piecewise::Side [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Side>();
    }
}

#[test]
fn p24_population_interface() {
    use riemann_encabulator::population::CellPopulation;
    use riemann_encabulator::population::FingerprintCount;
    use riemann_encabulator::population::FingerprintReference;
    use riemann_encabulator::population::IntegerRegion;
    use riemann_encabulator::population::PopulationCell;
    use riemann_encabulator::population::PopulationError;
    use riemann_encabulator::population::PopulationInput;
    use riemann_encabulator::population::PopulationLabel;
    use riemann_encabulator::population::PopulationLabelSlot;
    use riemann_encabulator::population::PopulationLedger;
    use riemann_encabulator::population::PopulationOutput;
    use riemann_encabulator::population::PopulationWorkspace;
    use riemann_encabulator::population::RemovalRecord;
    use riemann_encabulator::population::ThresholdSide;
    use riemann_encabulator::selector::Failure;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::population::PopulationLedger::cells
    let _: fn(&'static PopulationLedger<'static>) -> &'static [CellPopulation] =
        riemann_encabulator::population::PopulationLedger::cells;
    // API_SIGNATURE riemann_encabulator::population::PopulationLedger::fingerprint_count
    let _: fn(&'static PopulationLedger<'static>, usize, u64) -> Option<usize> =
        riemann_encabulator::population::PopulationLedger::fingerprint_count;
    // API_SIGNATURE riemann_encabulator::population::PopulationLedger::occupied_bins
    let _: fn(&'static PopulationLedger<'static>) -> &'static [FingerprintCount] =
        riemann_encabulator::population::PopulationLedger::occupied_bins;
    // API_SIGNATURE riemann_encabulator::population::verify_population_into
    let _: fn(PopulationInput<'static>, PopulationWorkspace<'static>, PopulationOutput<'static>) -> Result<PopulationLedger<'static>, PopulationError> =
        riemann_encabulator::population::verify_population_into;
    // API_TRAIT riemann_encabulator::population::CellPopulation [Clone]
    // API_TRAIT riemann_encabulator::population::CellPopulation [Copy]
    // API_TRAIT riemann_encabulator::population::CellPopulation [Debug]
    // API_TRAIT riemann_encabulator::population::CellPopulation [Eq]
    // API_TRAIT riemann_encabulator::population::CellPopulation [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<CellPopulation>();
    }
    // API_TRAIT riemann_encabulator::population::FingerprintCount [Clone]
    // API_TRAIT riemann_encabulator::population::FingerprintCount [Copy]
    // API_TRAIT riemann_encabulator::population::FingerprintCount [Debug]
    // API_TRAIT riemann_encabulator::population::FingerprintCount [Eq]
    // API_TRAIT riemann_encabulator::population::FingerprintCount [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<FingerprintCount>();
    }
    // API_TRAIT riemann_encabulator::population::FingerprintReference [Clone]
    // API_TRAIT riemann_encabulator::population::FingerprintReference [Copy]
    // API_TRAIT riemann_encabulator::population::FingerprintReference [Debug]
    // API_TRAIT riemann_encabulator::population::FingerprintReference [Eq]
    // API_TRAIT riemann_encabulator::population::FingerprintReference [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<FingerprintReference>();
    }
    // API_TRAIT riemann_encabulator::population::IntegerRegion [Clone]
    // API_TRAIT riemann_encabulator::population::IntegerRegion [Copy]
    // API_TRAIT riemann_encabulator::population::IntegerRegion [Debug]
    // API_TRAIT riemann_encabulator::population::IntegerRegion [Eq]
    // API_TRAIT riemann_encabulator::population::IntegerRegion [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<IntegerRegion>();
    }
    // API_TRAIT riemann_encabulator::population::PopulationCell [Clone]
    // API_TRAIT riemann_encabulator::population::PopulationCell [Copy]
    // API_TRAIT riemann_encabulator::population::PopulationCell [Debug]
    // API_TRAIT riemann_encabulator::population::PopulationCell [Eq]
    // API_TRAIT riemann_encabulator::population::PopulationCell [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PopulationCell>();
    }
    // API_TRAIT riemann_encabulator::population::PopulationError [Clone]
    // API_TRAIT riemann_encabulator::population::PopulationError [Copy]
    // API_TRAIT riemann_encabulator::population::PopulationError [Debug]
    // API_TRAIT riemann_encabulator::population::PopulationError [Eq]
    // API_TRAIT riemann_encabulator::population::PopulationError [From<Failure>]
    // API_TRAIT riemann_encabulator::population::PopulationError [From<WideError>]
    // API_TRAIT riemann_encabulator::population::PopulationError [PartialEq]
    // API_TRAIT riemann_encabulator::population::PopulationError [core::error::Error]
    // API_TRAIT riemann_encabulator::population::PopulationError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<Failure> + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<PopulationError>();
    }
    // API_TRAIT riemann_encabulator::population::PopulationInput [Clone]
    // API_TRAIT riemann_encabulator::population::PopulationInput [Copy]
    // API_TRAIT riemann_encabulator::population::PopulationInput [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<PopulationInput<'static>>();
    }
    // API_TRAIT riemann_encabulator::population::PopulationLabel [Clone]
    // API_TRAIT riemann_encabulator::population::PopulationLabel [Copy]
    // API_TRAIT riemann_encabulator::population::PopulationLabel [Debug]
    // API_TRAIT riemann_encabulator::population::PopulationLabel [Eq]
    // API_TRAIT riemann_encabulator::population::PopulationLabel [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PopulationLabel>();
    }
    // API_TRAIT riemann_encabulator::population::PopulationLabelSlot [Clone]
    // API_TRAIT riemann_encabulator::population::PopulationLabelSlot [Copy]
    // API_TRAIT riemann_encabulator::population::PopulationLabelSlot [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<PopulationLabelSlot>();
    }
    // API_TRAIT riemann_encabulator::population::PopulationLedger [Clone]
    // API_TRAIT riemann_encabulator::population::PopulationLedger [Copy]
    // API_TRAIT riemann_encabulator::population::PopulationLedger [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<PopulationLedger<'static>>();
    }
    // API_TRAIT riemann_encabulator::population::RemovalRecord [Clone]
    // API_TRAIT riemann_encabulator::population::RemovalRecord [Copy]
    // API_TRAIT riemann_encabulator::population::RemovalRecord [Debug]
    // API_TRAIT riemann_encabulator::population::RemovalRecord [Eq]
    // API_TRAIT riemann_encabulator::population::RemovalRecord [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RemovalRecord>();
    }
    // API_TRAIT riemann_encabulator::population::ThresholdSide [Clone]
    // API_TRAIT riemann_encabulator::population::ThresholdSide [Copy]
    // API_TRAIT riemann_encabulator::population::ThresholdSide [Debug]
    // API_TRAIT riemann_encabulator::population::ThresholdSide [Eq]
    // API_TRAIT riemann_encabulator::population::ThresholdSide [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ThresholdSide>();
    }
}

#[test]
fn p24_prime_hyperbola_interface() {
    use riemann_encabulator::prime_hyperbola::PrimeHyperbolaOutput;
    use riemann_encabulator::prime_hyperbola::PrimeHyperbolaTerms;
    use riemann_encabulator::prime_hyperbola::PrimeHyperbolaWorkspace;
    use riemann_encabulator::prime_log::PrimeLogError;
    use riemann_encabulator::prime_log::PrimeLogLimits;
    use riemann_encabulator::prime_log::PrimeTable;
    use riemann_encabulator::wide::Rational128;

    // API_SIGNATURE riemann_encabulator::prime_hyperbola::weighted_prime_hyperbola
    let _: fn(&'static [Rational128], PrimeTable<'static>, PrimeLogLimits, PrimeHyperbolaWorkspace<'static>, PrimeHyperbolaOutput<'static>) -> Result<PrimeHyperbolaTerms<'static>, PrimeLogError> =
        riemann_encabulator::prime_hyperbola::weighted_prime_hyperbola;
    // API_TRAIT riemann_encabulator::prime_hyperbola::PrimeHyperbolaTerms [Clone]
    // API_TRAIT riemann_encabulator::prime_hyperbola::PrimeHyperbolaTerms [Copy]
    // API_TRAIT riemann_encabulator::prime_hyperbola::PrimeHyperbolaTerms [Debug]
    // API_TRAIT riemann_encabulator::prime_hyperbola::PrimeHyperbolaTerms [Eq]
    // API_TRAIT riemann_encabulator::prime_hyperbola::PrimeHyperbolaTerms [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PrimeHyperbolaTerms<'static>>();
    }
}

#[test]
fn p24_prime_log_interface() {
    use riemann_encabulator::prime_log::PrimeLog;
    use riemann_encabulator::prime_log::PrimeLogError;
    use riemann_encabulator::prime_log::PrimeLogLimits;
    use riemann_encabulator::prime_log::PrimeLogTerm;
    use riemann_encabulator::prime_log::PrimeRampPrefix;
    use riemann_encabulator::prime_log::PrimeRampStream;
    use riemann_encabulator::prime_log::PrimeTable;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::prime_log::conditional_twist_weight
    let _: fn(usize, usize, i8, Option<bool>, PrimeLogLimits, &'static mut [PrimeLogTerm]) -> Result<Option<PrimeLog<'static>>, PrimeLogError> =
        riemann_encabulator::prime_log::conditional_twist_weight;
    // API_SIGNATURE riemann_encabulator::prime_log::prime_table_into
    let _: fn(&'static mut [bool], &'static mut [usize], PrimeLogLimits) -> Result<PrimeTable<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::prime_table_into;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeLog::add_into
    let _: fn(&'static PrimeLog<'static>, PrimeLog<'static>, PrimeLogLimits, &'static mut [PrimeLogTerm]) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::PrimeLog::add_into;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeLog::new
    let _: fn(&'static [PrimeLogTerm], PrimeLogLimits) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::PrimeLog::new;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeLog::scale_into
    let _: fn(&'static PrimeLog<'static>, Rational128, PrimeLogLimits, &'static mut [PrimeLogTerm]) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::PrimeLog::scale_into;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeLog::terms
    let _: fn(&'static PrimeLog<'static>) -> &'static [PrimeLogTerm] =
        riemann_encabulator::prime_log::PrimeLog::terms;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeRampStream::new
    let _: fn(PrimeTable<'static>, &'static mut [PrimeRampPrefix]) -> Result<PrimeRampStream<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::PrimeRampStream::new;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeRampStream::query
    let _: fn(&'static mut PrimeRampStream<'static>, Rational128, PrimeLogLimits, &'static mut [PrimeRampPrefix], &'static mut [PrimeLogTerm]) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::PrimeRampStream::query;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeTable::horizon
    let _: fn(&'static PrimeTable<'static>) -> usize =
        riemann_encabulator::prime_log::PrimeTable::horizon;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeTable::primes
    let _: fn(&'static PrimeTable<'static>) -> &'static [usize] =
        riemann_encabulator::prime_log::PrimeTable::primes;
    // API_SIGNATURE riemann_encabulator::prime_log::symbolic_log
    let _: fn(usize, PrimeLogLimits, &'static mut [PrimeLogTerm]) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::symbolic_log;
    // API_SIGNATURE riemann_encabulator::prime_log::symbolic_mangoldt
    let _: fn(usize, PrimeLogLimits, &'static mut [PrimeLogTerm]) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::symbolic_mangoldt;
    // API_SIGNATURE riemann_encabulator::prime_log::symbolic_ramp
    let _: fn(Rational128, PrimeTable<'static>, PrimeLogLimits, &'static mut [PrimeLogTerm]) -> Result<PrimeLog<'static>, PrimeLogError> =
        riemann_encabulator::prime_log::symbolic_ramp;
    // API_TRAIT riemann_encabulator::prime_log::PrimeLog [Clone]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLog [Copy]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLog [Debug]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLog [Eq]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLog [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PrimeLog<'static>>();
    }
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [Clone]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [Copy]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [Debug]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [Eq]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [From<WideError>]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [PartialEq]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [core::error::Error]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<PrimeLogError>();
    }
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogLimits [Clone]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogLimits [Copy]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogLimits [Debug]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogLimits [Eq]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogLimits [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PrimeLogLimits>();
    }
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogTerm [Clone]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogTerm [Copy]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogTerm [Debug]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogTerm [Eq]
    // API_TRAIT riemann_encabulator::prime_log::PrimeLogTerm [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PrimeLogTerm>();
    }
    // API_TRAIT riemann_encabulator::prime_log::PrimeRampPrefix [Clone]
    // API_TRAIT riemann_encabulator::prime_log::PrimeRampPrefix [Copy]
    // API_TRAIT riemann_encabulator::prime_log::PrimeRampPrefix [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<PrimeRampPrefix>();
    }
    // API_TRAIT riemann_encabulator::prime_log::PrimeTable [Clone]
    // API_TRAIT riemann_encabulator::prime_log::PrimeTable [Copy]
    // API_TRAIT riemann_encabulator::prime_log::PrimeTable [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<PrimeTable<'static>>();
    }
}

#[test]
fn p24_recovery_interface() {
    use riemann_encabulator::recovery::RecoveryAmplification;
    use riemann_encabulator::recovery::RecoveryError;
    use riemann_encabulator::recovery::RecoveryNoise;
    use riemann_encabulator::recovery::RecoveryNoiseVerdict;
    use riemann_encabulator::recovery::RecoveryOutcome;
    use riemann_encabulator::recovery::RecoveryOutput;
    use riemann_encabulator::recovery::RecoveryWorkspace;
    use riemann_encabulator::solve::LinearSystem;
    use riemann_encabulator::solve::SolveError;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::recovery::check_minimum_norm_recovery
    let _: fn(Rational128Matrix<'static>, &'static [Rational128], &'static [Rational128], &'static [Rational128]) -> Result<Option<RecoveryAmplification>, RecoveryError> =
        riemann_encabulator::recovery::check_minimum_norm_recovery;
    // API_SIGNATURE riemann_encabulator::recovery::check_recovery_noise
    let _: fn(Rational128Matrix<'static>, &'static [Rational128], &'static [Rational128], RecoveryNoise<'static>) -> Result<RecoveryNoiseVerdict, RecoveryError> =
        riemann_encabulator::recovery::check_recovery_noise;
    // API_SIGNATURE riemann_encabulator::recovery::check_recovery_obstruction
    let _: fn(Rational128Matrix<'static>, &'static [Rational128], &'static [Rational128]) -> Result<bool, RecoveryError> =
        riemann_encabulator::recovery::check_recovery_obstruction;
    // API_SIGNATURE riemann_encabulator::recovery::minimum_norm_recovery_into
    let _: fn(&'static LinearSystem<'static>, &'static [Rational128], RecoveryOutput<'static>, RecoveryWorkspace<'static>) -> Result<RecoveryOutcome, RecoveryError> =
        riemann_encabulator::recovery::minimum_norm_recovery_into;
    // API_SIGNATURE riemann_encabulator::recovery::recovery_workspace_size
    let _: fn(usize) -> Result<(usize, usize), RecoveryError> =
        riemann_encabulator::recovery::recovery_workspace_size;
    // API_SIGNATURE riemann_encabulator::recovery::RecoveryAmplification::conditional_noise_squared
    let _: fn(RecoveryAmplification, Rational128) -> Result<Rational128, RecoveryError> =
        riemann_encabulator::recovery::RecoveryAmplification::conditional_noise_squared;
    // API_SIGNATURE riemann_encabulator::recovery::RecoveryAmplification::squared
    let _: fn(RecoveryAmplification) -> Rational128 =
        riemann_encabulator::recovery::RecoveryAmplification::squared;
    // API_SIGNATURE riemann_encabulator::recovery::stack_measurements_into
    let _: fn(Rational128Matrix<'static>, Rational128Matrix<'static>, &'static mut [Rational128]) -> Result<Rational128Matrix<'static>, RecoveryError> =
        riemann_encabulator::recovery::stack_measurements_into;
    // API_TRAIT riemann_encabulator::recovery::RecoveryAmplification [Clone]
    // API_TRAIT riemann_encabulator::recovery::RecoveryAmplification [Copy]
    // API_TRAIT riemann_encabulator::recovery::RecoveryAmplification [Debug]
    // API_TRAIT riemann_encabulator::recovery::RecoveryAmplification [Eq]
    // API_TRAIT riemann_encabulator::recovery::RecoveryAmplification [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RecoveryAmplification>();
    }
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [Clone]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [Copy]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [Debug]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [Eq]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [From<SolveError>]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [From<WideError>]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [PartialEq]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [core::error::Error]
    // API_TRAIT riemann_encabulator::recovery::RecoveryError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<SolveError> + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<RecoveryError>();
    }
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoise [Clone]
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoise [Copy]
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoise [Debug]
    {
        fn check<T: Clone + Copy + core::fmt::Debug>() {}
        check::<RecoveryNoise<'static>>();
    }
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoiseVerdict [Clone]
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoiseVerdict [Copy]
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoiseVerdict [Debug]
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoiseVerdict [Eq]
    // API_TRAIT riemann_encabulator::recovery::RecoveryNoiseVerdict [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RecoveryNoiseVerdict>();
    }
    // API_TRAIT riemann_encabulator::recovery::RecoveryOutcome [Clone]
    // API_TRAIT riemann_encabulator::recovery::RecoveryOutcome [Copy]
    // API_TRAIT riemann_encabulator::recovery::RecoveryOutcome [Debug]
    // API_TRAIT riemann_encabulator::recovery::RecoveryOutcome [Eq]
    // API_TRAIT riemann_encabulator::recovery::RecoveryOutcome [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<RecoveryOutcome>();
    }
}

#[test]
fn p24_residual_iteration_interface() {
    use riemann_encabulator::elimination::RankWorkspace;
    use riemann_encabulator::inertia::CongruenceCertificate;
    use riemann_encabulator::inertia::InertiaError;
    use riemann_encabulator::metric::MetricError;
    use riemann_encabulator::metric::PreparedMetric;
    use riemann_encabulator::residual_iteration::IteratedResidual;
    use riemann_encabulator::residual_iteration::ResidualError;
    use riemann_encabulator::residual_iteration::ResidualMap;
    use riemann_encabulator::residual_iteration::ResidualWorkspace;
    use riemann_encabulator::residual_iteration::StepLimit;
    use riemann_encabulator::residual_iteration::StepRecord;
    use riemann_encabulator::residual_iteration::StepSize;
    use riemann_encabulator::residual_iteration::TraceBound;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::residual_iteration::certify_step_bound
    let _: fn(&'static ResidualMap<'static>, Rational128, &'static mut [Rational128], &'static mut [Rational128], CongruenceCertificate<'static>, RankWorkspace<'static>) -> Result<Option<StepLimit<'static>>, ResidualError> =
        riemann_encabulator::residual_iteration::certify_step_bound;
    // API_SIGNATURE riemann_encabulator::residual_iteration::check_iterate_transition
    let _: fn(&'static ResidualMap<'static>, &'static [Rational128], IteratedResidual<'static>, IteratedResidual<'static>, &'static [Rational128], Rational128, ResidualWorkspace<'static>) -> Result<bool, WideError> =
        riemann_encabulator::residual_iteration::check_iterate_transition;
    // API_SIGNATURE riemann_encabulator::residual_iteration::check_residual_iterate
    let _: fn(&'static ResidualMap<'static>, &'static [Rational128], &'static [Rational128], &'static [Rational128]) -> Result<bool, WideError> =
        riemann_encabulator::residual_iteration::check_residual_iterate;
    // API_SIGNATURE riemann_encabulator::residual_iteration::kernel_residual_floor
    let _: fn(&'static ResidualMap<'static>, &'static [Rational128], &'static [Rational128], &'static mut [Rational128], &'static mut [Rational128]) -> Result<Option<Rational128>, WideError> =
        riemann_encabulator::residual_iteration::kernel_residual_floor;
    // API_SIGNATURE riemann_encabulator::residual_iteration::prepare_metric_adjoint
    let _: fn(Rational128Matrix<'static>, PreparedMetric<'static>, PreparedMetric<'static>) -> Result<ResidualMap<'static>, WideError> =
        riemann_encabulator::residual_iteration::prepare_metric_adjoint;
    // API_SIGNATURE riemann_encabulator::residual_iteration::residual_step
    let _: fn(&'static ResidualMap<'static>, &'static [Rational128], StepSize, &'static mut [Rational128], ResidualWorkspace<'static>) -> Result<Option<StepRecord>, ResidualError> =
        riemann_encabulator::residual_iteration::residual_step;
    // API_SIGNATURE riemann_encabulator::residual_iteration::residual_step_with_limit
    let _: fn(&'static StepLimit<'static>, &'static [Rational128], Rational128, &'static mut [Rational128], ResidualWorkspace<'static>) -> Result<Option<StepRecord>, ResidualError> =
        riemann_encabulator::residual_iteration::residual_step_with_limit;
    // API_SIGNATURE riemann_encabulator::residual_iteration::step_bound_form_into
    let _: fn(&'static ResidualMap<'static>, Rational128, &'static mut [Rational128], &'static mut [Rational128]) -> Result<(), WideError> =
        riemann_encabulator::residual_iteration::step_bound_form_into;
    // API_SIGNATURE riemann_encabulator::residual_iteration::verify_residual_trace
    let _: fn(&'static ResidualMap<'static>, &'static [Rational128], &'static [StepSize], &'static [&'static [Rational128]], usize, &'static mut [Rational128], ResidualWorkspace<'static>) -> Result<Option<TraceBound>, ResidualError> =
        riemann_encabulator::residual_iteration::verify_residual_trace;
    // API_TRAIT riemann_encabulator::residual_iteration::IteratedResidual [Clone]
    // API_TRAIT riemann_encabulator::residual_iteration::IteratedResidual [Copy]
    // API_TRAIT riemann_encabulator::residual_iteration::IteratedResidual [Debug]
    // API_TRAIT riemann_encabulator::residual_iteration::IteratedResidual [Eq]
    // API_TRAIT riemann_encabulator::residual_iteration::IteratedResidual [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<IteratedResidual<'static>>();
    }
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [Clone]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [Copy]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [Debug]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [Eq]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [From<InertiaError>]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [From<MetricError>]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [From<WideError>]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [PartialEq]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [core::error::Error]
    // API_TRAIT riemann_encabulator::residual_iteration::ResidualError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<InertiaError> + From<MetricError> + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<ResidualError>();
    }
    // API_TRAIT riemann_encabulator::residual_iteration::StepRecord [Clone]
    // API_TRAIT riemann_encabulator::residual_iteration::StepRecord [Copy]
    // API_TRAIT riemann_encabulator::residual_iteration::StepRecord [Debug]
    // API_TRAIT riemann_encabulator::residual_iteration::StepRecord [Eq]
    // API_TRAIT riemann_encabulator::residual_iteration::StepRecord [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<StepRecord>();
    }
    // API_TRAIT riemann_encabulator::residual_iteration::StepSize [Clone]
    // API_TRAIT riemann_encabulator::residual_iteration::StepSize [Copy]
    // API_TRAIT riemann_encabulator::residual_iteration::StepSize [Debug]
    // API_TRAIT riemann_encabulator::residual_iteration::StepSize [Eq]
    // API_TRAIT riemann_encabulator::residual_iteration::StepSize [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<StepSize>();
    }
    // API_TRAIT riemann_encabulator::residual_iteration::TraceBound [Clone]
    // API_TRAIT riemann_encabulator::residual_iteration::TraceBound [Copy]
    // API_TRAIT riemann_encabulator::residual_iteration::TraceBound [Debug]
    // API_TRAIT riemann_encabulator::residual_iteration::TraceBound [Eq]
    // API_TRAIT riemann_encabulator::residual_iteration::TraceBound [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<TraceBound>();
    }
}

#[test]
fn p24_selector_interface() {
    use riemann_encabulator::selector::Bound;
    use riemann_encabulator::selector::EnergyChange;
    use riemann_encabulator::selector::Failure;
    use riemann_encabulator::selector::Opposed;
    use riemann_encabulator::selector::Polarity;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::selector::opposed_product
    let _: fn(Rational128, Rational128, Polarity) -> Result<Opposed, Failure> =
        riemann_encabulator::selector::opposed_product;
    // API_SIGNATURE riemann_encabulator::selector::positive_square_change
    let _: fn(Rational128, Rational128, Rational128) -> Result<EnergyChange, Failure> =
        riemann_encabulator::selector::positive_square_change;
    // API_SIGNATURE riemann_encabulator::selector::signed_selector_comparison
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128], &'static [Rational128], Polarity) -> Result<EnergyChange, Failure> =
        riemann_encabulator::selector::signed_selector_comparison;
    // API_SIGNATURE riemann_encabulator::selector::weighted_opposed_remainder
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128], Polarity) -> Result<Bound, Failure> =
        riemann_encabulator::selector::weighted_opposed_remainder;
    // API_SIGNATURE riemann_encabulator::selector::weighted_selector_distance
    let _: fn(&'static [Rational128], &'static [Rational128], &'static [Rational128], Polarity) -> Result<Bound, Failure> =
        riemann_encabulator::selector::weighted_selector_distance;
    // API_TRAIT riemann_encabulator::selector::Bound [Clone]
    // API_TRAIT riemann_encabulator::selector::Bound [Copy]
    // API_TRAIT riemann_encabulator::selector::Bound [Debug]
    // API_TRAIT riemann_encabulator::selector::Bound [Eq]
    // API_TRAIT riemann_encabulator::selector::Bound [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Bound>();
    }
    // API_TRAIT riemann_encabulator::selector::EnergyChange [Clone]
    // API_TRAIT riemann_encabulator::selector::EnergyChange [Copy]
    // API_TRAIT riemann_encabulator::selector::EnergyChange [Debug]
    // API_TRAIT riemann_encabulator::selector::EnergyChange [Eq]
    // API_TRAIT riemann_encabulator::selector::EnergyChange [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<EnergyChange>();
    }
    // API_TRAIT riemann_encabulator::selector::Failure [Clone]
    // API_TRAIT riemann_encabulator::selector::Failure [Copy]
    // API_TRAIT riemann_encabulator::selector::Failure [Debug]
    // API_TRAIT riemann_encabulator::selector::Failure [Eq]
    // API_TRAIT riemann_encabulator::selector::Failure [From<WideError>]
    // API_TRAIT riemann_encabulator::selector::Failure [PartialEq]
    // API_TRAIT riemann_encabulator::selector::Failure [core::error::Error]
    // API_TRAIT riemann_encabulator::selector::Failure [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + From<WideError> + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<Failure>();
    }
    // API_TRAIT riemann_encabulator::selector::Opposed [Clone]
    // API_TRAIT riemann_encabulator::selector::Opposed [Copy]
    // API_TRAIT riemann_encabulator::selector::Opposed [Debug]
    // API_TRAIT riemann_encabulator::selector::Opposed [Eq]
    // API_TRAIT riemann_encabulator::selector::Opposed [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Opposed>();
    }
    // API_TRAIT riemann_encabulator::selector::Polarity [Clone]
    // API_TRAIT riemann_encabulator::selector::Polarity [Copy]
    // API_TRAIT riemann_encabulator::selector::Polarity [Debug]
    // API_TRAIT riemann_encabulator::selector::Polarity [Eq]
    // API_TRAIT riemann_encabulator::selector::Polarity [PartialEq]
    // API_TRAIT riemann_encabulator::selector::Polarity [TryFrom<i8>]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq + TryFrom<i8>>() {}
        check::<Polarity>();
    }
}

#[test]
fn p24_signed_atoms_interface() {
    use riemann_encabulator::signed_atoms::Atom;
    use riemann_encabulator::signed_atoms::CanonicalAtoms;
    use riemann_encabulator::signed_atoms::Endpoint;
    use riemann_encabulator::signed_atoms::JordanMass;
    use riemann_encabulator::signed_atoms::WeightedMass;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::signed_atoms::canonical_atoms_into
    let _: fn(&'static [Atom], &'static mut [Atom]) -> Result<CanonicalAtoms<'static>, WideError> =
        riemann_encabulator::signed_atoms::canonical_atoms_into;
    // API_SIGNATURE riemann_encabulator::signed_atoms::CanonicalAtoms::entries
    let _: fn(&'static CanonicalAtoms<'static>) -> &'static [Atom] =
        riemann_encabulator::signed_atoms::CanonicalAtoms::entries;
    // API_SIGNATURE riemann_encabulator::signed_atoms::check_canonical_atoms
    let _: fn(&'static [Atom], &'static [Atom]) -> Result<Option<CanonicalAtoms<'static>>, WideError> =
        riemann_encabulator::signed_atoms::check_canonical_atoms;
    // API_SIGNATURE riemann_encabulator::signed_atoms::jordan_mass
    let _: fn(&'static CanonicalAtoms<'static>) -> Result<JordanMass, WideError> =
        riemann_encabulator::signed_atoms::jordan_mass;
    // API_SIGNATURE riemann_encabulator::signed_atoms::support_gap_empty
    let _: fn(&'static CanonicalAtoms<'static>, Rational128, Endpoint, Rational128, Endpoint) -> Result<bool, WideError> =
        riemann_encabulator::signed_atoms::support_gap_empty;
    // API_SIGNATURE riemann_encabulator::signed_atoms::weighted_atomic_mass
    let _: fn(&'static CanonicalAtoms<'static>, &'static [Rational128]) -> Result<WeightedMass, WideError> =
        riemann_encabulator::signed_atoms::weighted_atomic_mass;
    // API_TRAIT riemann_encabulator::signed_atoms::Atom [Clone]
    // API_TRAIT riemann_encabulator::signed_atoms::Atom [Copy]
    // API_TRAIT riemann_encabulator::signed_atoms::Atom [Debug]
    // API_TRAIT riemann_encabulator::signed_atoms::Atom [Eq]
    // API_TRAIT riemann_encabulator::signed_atoms::Atom [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Atom>();
    }
    // API_TRAIT riemann_encabulator::signed_atoms::Endpoint [Clone]
    // API_TRAIT riemann_encabulator::signed_atoms::Endpoint [Copy]
    // API_TRAIT riemann_encabulator::signed_atoms::Endpoint [Debug]
    // API_TRAIT riemann_encabulator::signed_atoms::Endpoint [Eq]
    // API_TRAIT riemann_encabulator::signed_atoms::Endpoint [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<Endpoint>();
    }
    // API_TRAIT riemann_encabulator::signed_atoms::JordanMass [Clone]
    // API_TRAIT riemann_encabulator::signed_atoms::JordanMass [Copy]
    // API_TRAIT riemann_encabulator::signed_atoms::JordanMass [Debug]
    // API_TRAIT riemann_encabulator::signed_atoms::JordanMass [Eq]
    // API_TRAIT riemann_encabulator::signed_atoms::JordanMass [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<JordanMass>();
    }
    // API_TRAIT riemann_encabulator::signed_atoms::WeightedMass [Clone]
    // API_TRAIT riemann_encabulator::signed_atoms::WeightedMass [Copy]
    // API_TRAIT riemann_encabulator::signed_atoms::WeightedMass [Debug]
    // API_TRAIT riemann_encabulator::signed_atoms::WeightedMass [Eq]
    // API_TRAIT riemann_encabulator::signed_atoms::WeightedMass [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<WeightedMass>();
    }
}

#[test]
fn p24_sparse_frequency_interface() {
    use riemann_encabulator::sparse_frequency::FrequencyError;
    use riemann_encabulator::sparse_frequency::PrimeExponent;
    use riemann_encabulator::sparse_frequency::SparseFrequency;

    // API_SIGNATURE riemann_encabulator::sparse_frequency::check_sparse_frequency
    let _: fn(&'static [PrimeExponent], usize, &'static mut usize) -> Result<SparseFrequency<'static>, FrequencyError> =
        riemann_encabulator::sparse_frequency::check_sparse_frequency;
    // API_SIGNATURE riemann_encabulator::sparse_frequency::find_duplicate_frequency
    let _: fn(&'static [SparseFrequency<'static>], usize) -> Result<Option<(usize, usize)>, FrequencyError> =
        riemann_encabulator::sparse_frequency::find_duplicate_frequency;
    // API_SIGNATURE riemann_encabulator::sparse_frequency::multiply_frequencies_into
    let _: fn(SparseFrequency<'static>, SparseFrequency<'static>, usize, &'static mut [PrimeExponent]) -> Result<SparseFrequency<'static>, FrequencyError> =
        riemann_encabulator::sparse_frequency::multiply_frequencies_into;
    // API_SIGNATURE riemann_encabulator::sparse_frequency::SparseFrequency::terms
    let _: fn(SparseFrequency<'static>) -> &'static [PrimeExponent] =
        riemann_encabulator::sparse_frequency::SparseFrequency::terms;
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [Clone]
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [Copy]
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [Debug]
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [Eq]
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [PartialEq]
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [core::error::Error]
    // API_TRAIT riemann_encabulator::sparse_frequency::FrequencyError [core::fmt::Display]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq + core::error::Error + core::fmt::Display>() {}
        check::<FrequencyError>();
    }
    // API_TRAIT riemann_encabulator::sparse_frequency::PrimeExponent [Clone]
    // API_TRAIT riemann_encabulator::sparse_frequency::PrimeExponent [Copy]
    // API_TRAIT riemann_encabulator::sparse_frequency::PrimeExponent [Debug]
    // API_TRAIT riemann_encabulator::sparse_frequency::PrimeExponent [Eq]
    // API_TRAIT riemann_encabulator::sparse_frequency::PrimeExponent [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PrimeExponent>();
    }
    // API_TRAIT riemann_encabulator::sparse_frequency::SparseFrequency [Clone]
    // API_TRAIT riemann_encabulator::sparse_frequency::SparseFrequency [Copy]
    // API_TRAIT riemann_encabulator::sparse_frequency::SparseFrequency [Debug]
    // API_TRAIT riemann_encabulator::sparse_frequency::SparseFrequency [Eq]
    // API_TRAIT riemann_encabulator::sparse_frequency::SparseFrequency [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<SparseFrequency<'static>>();
    }
}

#[test]
fn p24_survivor_interface() {
    use riemann_encabulator::selector::Failure;
    use riemann_encabulator::selector::Polarity;
    use riemann_encabulator::survivor::ConservationTerms;
    use riemann_encabulator::survivor::PopulationCounts;
    use riemann_encabulator::survivor::TransferBudget;
    use riemann_encabulator::survivor::TransferCell;
    use riemann_encabulator::wide::Rational128;

    // API_SIGNATURE riemann_encabulator::survivor::conservation_terms
    let _: fn(PopulationCounts, Rational128) -> Result<ConservationTerms, Failure> =
        riemann_encabulator::survivor::conservation_terms;
    // API_SIGNATURE riemann_encabulator::survivor::finite_transfer_budget
    let _: fn(&'static [TransferCell], Polarity) -> Result<TransferBudget, Failure> =
        riemann_encabulator::survivor::finite_transfer_budget;
    // API_TRAIT riemann_encabulator::survivor::ConservationTerms [Clone]
    // API_TRAIT riemann_encabulator::survivor::ConservationTerms [Copy]
    // API_TRAIT riemann_encabulator::survivor::ConservationTerms [Debug]
    // API_TRAIT riemann_encabulator::survivor::ConservationTerms [Eq]
    // API_TRAIT riemann_encabulator::survivor::ConservationTerms [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<ConservationTerms>();
    }
    // API_TRAIT riemann_encabulator::survivor::PopulationCounts [Clone]
    // API_TRAIT riemann_encabulator::survivor::PopulationCounts [Copy]
    // API_TRAIT riemann_encabulator::survivor::PopulationCounts [Debug]
    // API_TRAIT riemann_encabulator::survivor::PopulationCounts [Eq]
    // API_TRAIT riemann_encabulator::survivor::PopulationCounts [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<PopulationCounts>();
    }
    // API_TRAIT riemann_encabulator::survivor::TransferBudget [Clone]
    // API_TRAIT riemann_encabulator::survivor::TransferBudget [Copy]
    // API_TRAIT riemann_encabulator::survivor::TransferBudget [Debug]
    // API_TRAIT riemann_encabulator::survivor::TransferBudget [Eq]
    // API_TRAIT riemann_encabulator::survivor::TransferBudget [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<TransferBudget>();
    }
    // API_TRAIT riemann_encabulator::survivor::TransferCell [Clone]
    // API_TRAIT riemann_encabulator::survivor::TransferCell [Copy]
    // API_TRAIT riemann_encabulator::survivor::TransferCell [Debug]
    // API_TRAIT riemann_encabulator::survivor::TransferCell [Eq]
    // API_TRAIT riemann_encabulator::survivor::TransferCell [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<TransferCell>();
    }
}

#[test]
fn p24_translate2_interface() {
    use riemann_encabulator::gram_witness::BlockInertia;
    use riemann_encabulator::translate2::EqualDiagonalBlock;
    use riemann_encabulator::translate2::TranslateClassification;
    use riemann_encabulator::translate2::TranslateWitness;
    use riemann_encabulator::wide::Rational128;
    use riemann_encabulator::wide::Rational128Matrix;
    use riemann_encabulator::wide::WideError;

    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::check_negative_witness
    let _: fn(EqualDiagonalBlock, TranslateWitness) -> Result<bool, WideError> =
        riemann_encabulator::translate2::EqualDiagonalBlock::check_negative_witness;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::classify
    let _: fn(EqualDiagonalBlock) -> Result<TranslateClassification, WideError> =
        riemann_encabulator::translate2::EqualDiagonalBlock::classify;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::determinant
    let _: fn(EqualDiagonalBlock) -> Result<Rational128, WideError> =
        riemann_encabulator::translate2::EqualDiagonalBlock::determinant;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::energy
    let _: fn(EqualDiagonalBlock, [Rational128; 2]) -> Result<Rational128, WideError> =
        riemann_encabulator::translate2::EqualDiagonalBlock::energy;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::from_matrix
    let _: fn(Rational128Matrix<'static>) -> Result<EqualDiagonalBlock, WideError> =
        riemann_encabulator::translate2::EqualDiagonalBlock::from_matrix;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::inertia
    let _: fn(EqualDiagonalBlock) -> BlockInertia =
        riemann_encabulator::translate2::EqualDiagonalBlock::inertia;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::is_psd
    let _: fn(EqualDiagonalBlock) -> bool =
        riemann_encabulator::translate2::EqualDiagonalBlock::is_psd;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::negative_witness
    let _: fn(EqualDiagonalBlock) -> Result<Option<TranslateWitness>, WideError> =
        riemann_encabulator::translate2::EqualDiagonalBlock::negative_witness;
    // API_SIGNATURE riemann_encabulator::translate2::EqualDiagonalBlock::new
    let _: fn(Rational128, Rational128) -> EqualDiagonalBlock =
        riemann_encabulator::translate2::EqualDiagonalBlock::new;
    // API_TRAIT riemann_encabulator::translate2::EqualDiagonalBlock [Clone]
    // API_TRAIT riemann_encabulator::translate2::EqualDiagonalBlock [Copy]
    // API_TRAIT riemann_encabulator::translate2::EqualDiagonalBlock [Debug]
    // API_TRAIT riemann_encabulator::translate2::EqualDiagonalBlock [Eq]
    // API_TRAIT riemann_encabulator::translate2::EqualDiagonalBlock [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<EqualDiagonalBlock>();
    }
    // API_TRAIT riemann_encabulator::translate2::TranslateClassification [Clone]
    // API_TRAIT riemann_encabulator::translate2::TranslateClassification [Copy]
    // API_TRAIT riemann_encabulator::translate2::TranslateClassification [Debug]
    // API_TRAIT riemann_encabulator::translate2::TranslateClassification [Eq]
    // API_TRAIT riemann_encabulator::translate2::TranslateClassification [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<TranslateClassification>();
    }
    // API_TRAIT riemann_encabulator::translate2::TranslateWitness [Clone]
    // API_TRAIT riemann_encabulator::translate2::TranslateWitness [Copy]
    // API_TRAIT riemann_encabulator::translate2::TranslateWitness [Debug]
    // API_TRAIT riemann_encabulator::translate2::TranslateWitness [Eq]
    // API_TRAIT riemann_encabulator::translate2::TranslateWitness [PartialEq]
    {
        fn check<T: Clone + Copy + core::fmt::Debug + Eq + PartialEq>() {}
        check::<TranslateWitness>();
    }
}

#[test]
fn p24_tree_construct_interface() {
    use riemann_encabulator::Error;
    use riemann_encabulator::rational::Rational;
    use riemann_encabulator::tree::Node;

    // API_SIGNATURE riemann_encabulator::tree_construct::check_high_path
    let _: fn(&'static [Node], Rational, usize, &'static [usize], &'static mut [usize]) -> Result<bool, Error> =
        riemann_encabulator::tree_construct::check_high_path;
    // API_SIGNATURE riemann_encabulator::tree_construct::check_stopping_cover
    let _: fn(&'static [Node], Rational, usize, &'static [usize], &'static mut [usize]) -> Result<bool, Error> =
        riemann_encabulator::tree_construct::check_stopping_cover;
    // API_SIGNATURE riemann_encabulator::tree_construct::high_path_into
    let _: fn(&'static [Node], Rational, usize, &'static mut [usize], &'static mut [Rational], &'static mut [usize]) -> Result<Option<usize>, Error> =
        riemann_encabulator::tree_construct::high_path_into;
    // API_SIGNATURE riemann_encabulator::tree_construct::stopping_cover_into
    let _: fn(&'static [Node], Rational, usize, &'static mut [usize], &'static mut [usize]) -> Result<Option<usize>, Error> =
        riemann_encabulator::tree_construct::stopping_cover_into;
}

#[test]
fn prepared_and_batched_optimization_interfaces() {
    use riemann_encabulator::{
        canonical_response::{self, PreparedCanonicalResponse},
        charpoly::{CharacteristicWorkspace, CharacteristicWorkspaceSize, ShiftError},
        dirichlet::DivisorPairs,
        elimination::RankWorkspace,
        pencil::GeneralizedPair,
        prime_log::{PrimeLog, PrimeLogError, PrimeLogLimits, PrimeLogTerm, PrimeTable},
        projection::PreparedProjection,
        recovery::{self, PreparedMinimumNormRecovery, RecoveryError, RecoveryOutcome, RecoveryOutput},
        solve::{LinearSystem, SolveError, SolveOutcome},
        spectral_bounds::{self, EigenvalueBracket, SpectralBoundError, SpectralPencil, SpectralWorkspace},
        spectral_transport::{self, SpectralInventory, TransportError},
        sylvester::{self, PolynomialSeparation, SeparatedPencils, SylvesterError},
        wide::{Rational128, Rational128Matrix, WideError},
    };

    // API_SIGNATURE riemann_encabulator::canonical_response::prepare_canonical_response
    let _: for<'a> fn(&'a LinearSystem<'a>, &'a mut [Rational128], &'a mut [usize])
        -> Result<PreparedCanonicalResponse<'a>, SolveError> = canonical_response::prepare_canonical_response;
    // API_SIGNATURE riemann_encabulator::canonical_response::PreparedCanonicalResponse::apply_into
    let _: fn(&PreparedCanonicalResponse<'static>, &[Rational128], &mut [Rational128],
        &mut [Rational128], &mut [Rational128], &mut [Rational128]) -> Result<SolveOutcome, SolveError> =
        PreparedCanonicalResponse::apply_into;
    // API_SIGNATURE riemann_encabulator::recovery::prepare_minimum_norm_recovery
    let _: for<'a> fn(&'a LinearSystem<'a>, &'a mut [Rational128], &'a mut [usize])
        -> Result<PreparedMinimumNormRecovery<'a>, RecoveryError> = recovery::prepare_minimum_norm_recovery;
    // API_SIGNATURE riemann_encabulator::recovery::PreparedMinimumNormRecovery::apply_into
    let _: fn(&PreparedMinimumNormRecovery<'static>, &[Rational128], RecoveryOutput<'_>, &mut [Rational128])
        -> Result<RecoveryOutcome, RecoveryError> = PreparedMinimumNormRecovery::apply_into;
    // API_SIGNATURE riemann_encabulator::spectral_transport::prepare_eigenspace_projection
    let _: for<'a> fn(SpectralInventory<'a>, usize, RankWorkspace<'a>, &'a mut [Rational128],
        &'a mut [usize], &mut [Rational128]) -> Result<PreparedProjection<'a>, TransportError> =
        spectral_transport::prepare_eigenspace_projection;
    // API_SIGNATURE riemann_encabulator::spectral_bounds::bracket_eigenvalues_into
    let _: fn(SpectralPencil<'_>, &[usize], Rational128, Rational128, usize,
        &mut [EigenvalueBracket], &mut SpectralWorkspace<'_>) -> Result<(), SpectralBoundError> =
        spectral_bounds::bracket_eigenvalues_into;

    // API_SIGNATURE riemann_encabulator::dirichlet::DivisorPairs::workspace_size
    let _: fn(usize) -> Result<(usize, usize), WideError> = DivisorPairs::workspace_size;
    // API_SIGNATURE riemann_encabulator::dirichlet::DivisorPairs::prepare
    let _: fn(usize, &'static mut [usize], &'static mut [usize]) -> Result<DivisorPairs<'static>, WideError> =
        DivisorPairs::prepare;
    // API_SIGNATURE riemann_encabulator::dirichlet::DivisorPairs::verify_inverse
    let _: fn(&DivisorPairs<'static>, &[Rational128], &[Rational128]) -> Result<bool, WideError> =
        DivisorPairs::verify_inverse;
    // API_SIGNATURE riemann_encabulator::prime_log::PrimeTable::logarithm_into
    let _: for<'a> fn(&PrimeTable<'static>, usize, PrimeLogLimits, &'a mut [PrimeLogTerm])
        -> Result<PrimeLog<'a>, PrimeLogError> = PrimeTable::logarithm_into;

    // API_SIGNATURE riemann_encabulator::sylvester::check_polynomial_separation
    let _: for<'a> fn(GeneralizedPair<'a>, GeneralizedPair<'a>, &PolynomialSeparation<'_>,
        &mut [Rational128], &mut [usize]) -> Result<Option<SeparatedPencils<'a>>, ShiftError> =
        sylvester::check_polynomial_separation;
    // API_SIGNATURE riemann_encabulator::sylvester::polynomial_separation_workspace_size
    let _: fn(usize, usize) -> Result<(usize, usize, CharacteristicWorkspaceSize), ShiftError> =
        sylvester::polynomial_separation_workspace_size;
    // API_SIGNATURE riemann_encabulator::sylvester::polynomial_separation_into
    let _: for<'a> fn(GeneralizedPair<'_>, GeneralizedPair<'_>, &'a [Rational128], &'a mut [Rational128],
        CharacteristicWorkspace<'_>, &mut [Rational128]) -> Result<Option<PolynomialSeparation<'a>>, ShiftError> =
        sylvester::polynomial_separation_into;
    // API_SIGNATURE riemann_encabulator::sylvester::SeparatedPencils::check_solution
    let _: fn(&SeparatedPencils<'static>, Rational128Matrix<'_>, Rational128Matrix<'_>,
        &mut [Rational128], &mut [Rational128]) -> Result<bool, SylvesterError> = SeparatedPencils::check_solution;
}

#[test]
fn based_complex_signatures() {
    use riemann_encabulator::{chain_map, filtered_map, graded, signed_action};

    // API_SIGNATURE riemann_encabulator::kernel_projection::verify
    let _: fn(Rational128Matrix<'_>, Rational128Matrix<'_>, Rational128Matrix<'_>)
        -> Result<bool, WideError> = riemann_encabulator::kernel_projection::verify;
    // API_SIGNATURE riemann_encabulator::chain_map::commutes
    let _: fn(Rational128Matrix<'_>, Rational128Matrix<'_>, Rational128Matrix<'_>)
        -> Result<bool, WideError> = chain_map::commutes;
    // API_SIGNATURE riemann_encabulator::chain_map::homotopy
    let _: fn(Rational128Matrix<'_>, Rational128Matrix<'_>, Rational128Matrix<'_>,
        Rational128Matrix<'_>, Rational128Matrix<'_>) -> Result<bool, WideError> = chain_map::homotopy;
    // API_SIGNATURE riemann_encabulator::chain_map::zero_composite
    let _: fn(Rational128Matrix<'_>, Rational128Matrix<'_>) -> Result<bool, WideError> =
        chain_map::zero_composite;
    // API_SIGNATURE riemann_encabulator::filtered_map::neighbors
    let _: fn(i32, i32, u32) -> Result<[(i32, i32); 2], WideError> = filtered_map::neighbors;
    // API_SIGNATURE riemann_encabulator::filtered_map::preserves
    let _: fn(&[i32], &[i32], Rational128Matrix<'_>, i32) -> Result<bool, WideError> =
        filtered_map::preserves;
    // API_SIGNATURE riemann_encabulator::graded::degree
    let _: fn(i32, graded::Grading, i32) -> Result<i32, WideError> = graded::degree;
    // API_SIGNATURE riemann_encabulator::graded::homogeneous
    let _: fn(&[i32], &[i32], Rational128Matrix<'_>, i32) -> Result<bool, WideError> =
        graded::homogeneous;
    // API_SIGNATURE riemann_encabulator::graded::tensor_index
    let _: fn((usize, usize), (usize, usize)) -> Result<(usize, usize), WideError> =
        graded::tensor_index;
    // API_SIGNATURE riemann_encabulator::signed_action::complement_into
    let _: fn(usize, &[usize], &mut [usize]) -> Result<i8, Error> = signed_action::complement_into;
    // API_SIGNATURE riemann_encabulator::signed_action::face_into
    let _: fn(&[usize], usize, &mut [usize]) -> Result<i8, Error> = signed_action::face_into;
    // API_SIGNATURE riemann_encabulator::signed_action::koszul
    let _: fn(i32, i32) -> i8 = signed_action::koszul;
    // API_SIGNATURE riemann_encabulator::signed_action::permutation_sign
    let _: fn(&[i32], &[usize]) -> Result<i8, Error> = signed_action::permutation_sign;
}

#[test]
fn grading_traits_and_variants() {
    use riemann_encabulator::graded::{degree, Grading};

    // API_TRAIT riemann_encabulator::graded::Grading [Clone]
    { fn check<T: core::clone::Clone>() {} check::<Grading>(); }
    // API_TRAIT riemann_encabulator::graded::Grading [Copy]
    { fn check<T: core::marker::Copy>() {} check::<Grading>(); }
    // API_TRAIT riemann_encabulator::graded::Grading [Debug]
    { fn check<T: core::fmt::Debug>() {} check::<Grading>(); }
    // API_TRAIT riemann_encabulator::graded::Grading [Eq]
    { fn check<T: core::cmp::Eq>() {} check::<Grading>(); }
    // API_TRAIT riemann_encabulator::graded::Grading [PartialEq]
    { fn check<T: core::cmp::PartialEq>() {} check::<Grading>(); }
    for convention in [Grading::Chain, Grading::Cochain] {
        let expected = match convention {
            Grading::Chain => -1,
            Grading::Cochain => 1,
        };
        assert_eq!(degree(1, convention, 0), Ok(expected));
    }
}
