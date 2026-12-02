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
