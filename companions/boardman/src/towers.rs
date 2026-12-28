//! Certified countable towers. Infinite tails have an explicit algebraic
//! definition. A prefix without a defining tail yields only unknowns.
use num_bigint::BigInt as Z;
use num_traits::{One, Signed, Zero};
use serde::Deserialize;
use serde_json::{json, Value};

mod diagram;
mod matrix;

type Answer = Result<Value, String>;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Tower {
    direction: Direction,
    ring: String,
    family: Family,
}

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Direction {
    Inverse,
    Direct,
}

impl std::fmt::Debug for Direction {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(self.name())
    }
}
impl Direction {
    fn name(self) -> &'static str {
        match self {
            Self::Inverse => "inverse",
            Self::Direct => "direct",
        }
    }
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Factor {
    modulus: usize,
    prefix: Vec<i64>,
    cycle: Vec<i64>,
}

#[derive(Debug, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Family {
    Simultaneous {
        cycle: Vec<[Vec<Vec<i64>>; 2]>,
    },
    Diagram {
        operation: String,
        maps: Vec<Vec<Vec<i64>>>,
    },
    Unknown {
        prefix: Vec<i64>,
    },
    Finite {
        maps: Vec<i64>,
    },
    Periodic {
        prefix: Vec<i64>,
        cycle: Vec<i64>,
    },
    EventualZero {
        prefix: Vec<i64>,
    },
    Matrix {
        prefix: Vec<Vec<Vec<i64>>>,
        cycle: Vec<Vec<Vec<i64>>>,
    },
    Diagonal {
        factors: Vec<Factor>,
    },
    Recurrence {
        seed: i64,
        multiplier: i64,
    },
    Projection {},
    AffineZero {
        slope: usize,
        intercept: usize,
    },
    SparseZero {},
}

#[derive(Debug, Clone, Copy)]
enum Ring {
    Integer,
    Rational,
    Field(usize),
    Cyclic(usize),
}

fn require(ok: bool, message: &str) -> Result<(), String> {
    if ok {
        Ok(())
    } else {
        Err(message.to_owned())
    }
}
fn scalar_list(items: &[i64]) -> Result<(), String> {
    require(
        items.len() <= 32 && items.iter().all(|n| n.unsigned_abs() <= 1_000_000),
        "at most 32 transitions per block with magnitude at most 1000000",
    )
}
fn parse_ring(label: &str) -> Result<Ring, String> {
    match label {
        "Q" => Ok(Ring::Rational),
        "Z" => Ok(Ring::Integer),
        s => {
            let digits = s
                .strip_prefix("F:")
                .or_else(|| s.strip_prefix("Z/"))
                .ok_or("unsupported coefficient ring")?;
            let n = digits.parse::<usize>().map_err(|_| "invalid modulus")?;
            require(
                (2..=65521).contains(&n) && n.to_string() == digits,
                "noncanonical or oversized modulus",
            )?;
            if s.starts_with("F:") {
                require(
                    (2..=n.isqrt()).all(|d| n % d != 0),
                    "field modulus is not prime",
                )?;
                Ok(Ring::Field(n))
            } else {
                Ok(Ring::Cyclic(n))
            }
        }
    }
}

// For the inverse direction, zero means lim=0, ml means the Mittag-Leffler
// condition. In the direct direction only the colimit predicate is returned.
struct Facts {
    zero: Option<bool>,
    ml: Option<bool>,
    method: &'static str,
    proof: Value,
}
impl Facts {
    fn stable(zero: bool, method: &'static str, proof: Value) -> Self {
        Self {
            zero: Some(zero),
            ml: Some(true),
            method,
            proof,
        }
    }
    fn finish(mut self, dir: Direction, ring: &str) -> Value {
        let inv = dir == Direction::Inverse;
        let known = self.method != "unknown_tail";
        self.proof["construction"] = json!(if !known {
            "no_tail_rule"
        } else if self.method == "finite_endpoint" {
            if inv {
                "last_object_and_backward_composites"
            } else {
                "last_object_and_forward_composites"
            }
        } else if inv {
            "kernel_and_cokernel_of_product_difference"
        } else {
            "direct_sum_mod_transition_relations"
        });
        if inv && known {
            self.proof["lim1_argument"] = json!(if self.ml == Some(false) {
                if self.method == "integral_divisibility" {
                    "unsolvable_product_difference"
                } else {
                    "explicit_factor_or_nested_cosets_in_countable_lattice"
                }
            } else if self.method == "finite_endpoint" {
                "finite_backward_substitution"
            } else if self.method == "split_projection" || self.method == "periodic_block_section" {
                "recursive_coordinate_section"
            } else {
                "stable_images_and_pro_zero_quotient"
            });
        }
        // Every supported negative ML case has its own nonvanishing proof.
        // No assertion that failure of ML suffices for arbitrary towers.
        json!({"ring":ring,"direction":dir.name(),"method":self.method,
            "limit_zero":if inv {self.zero} else {None},
            "colimit_zero":if inv {None} else {self.zero},
            "ml":if inv {self.ml} else {None},
            "lim1_zero":if inv {self.ml} else {None},
            "proof":self.proof})
    }
}

fn gcd(mut x: usize, mut y: usize) -> usize {
    while y != 0 {
        (x, y) = (y, x % y);
    }
    x
}

// Image of multiplication by c on Z/m after h steps is g_h (Z/m).
fn residue_image(c: &Z, m: usize) -> (usize, usize) {
    let residue = usize::try_from(c.abs() % m).expect("residue below modulus");
    let (mut h, mut g) = (0, 1);
    loop {
        let next = gcd(m, residue * g);
        if next == g {
            return (h, g);
        }
        (h, g) = (h + 1, next);
    }
}

fn periodic(ring: Ring, prefix: &[i64], cycle: &[i64], dir: Direction) -> Result<Facts, String> {
    scalar_list(prefix)?;
    scalar_list(cycle)?;
    require(!cycle.is_empty(), "a cofinal period must be nonempty")?;
    let c = cycle.iter().fold(Z::one(), |x, &y| x * y);
    let inverse = dir == Direction::Inverse;
    let mut p = json!({"cofinal":{"start":prefix.len(),"stride":cycle.len()},"period_product":c.to_string()});
    if c.is_zero() {
        p["stable_after_periods"] = json!(1);
        p["object"] = json!("zero");
        return Ok(Facts::stable(true, "zero_composite", p));
    }
    if let Ring::Cyclic(m) | Ring::Field(m) = ring {
        let (h, g) = residue_image(&c, m);
        p["stable_after_periods"] = json!(h);
        p["stable_generator"] = json!(g % m);
        p["stable_order"] = json!(m / g);
        return Ok(Facts::stable(m == g, "finite_stable_image", p));
    }
    if matches!(ring, Ring::Rational) || c.abs().is_one() {
        p["stable_after_periods"] = json!(0);
        p["object"] = json!("coefficient_module");
        return Ok(Facts::stable(false, "cofinal_isomorphism", p));
    }
    // Passing to every other period gives z_i - c^2 z_(i+1) = 1.
    // Thus (c^2-1) z_i + 1 would be infinitely divisible by c^2.
    if inverse {
        p["rhs"] = json!({"first":prefix.len(),"stride":2*cycle.len(),"value":1,"else":0});
        p["divisibility_base"] = json!(c.pow(2).to_string());
        p["offset_coefficient"] = json!((c.pow(2) - 1u32).to_string());
        p["object"] = json!("zero");
    } else {
        p["object"] = json!("integer_localization");
        p["invert"] = json!(c.abs().to_string());
    }
    Ok(Facts {
        zero: Some(inverse),
        ml: Some(false),
        method: if inverse {
            "integral_divisibility"
        } else {
            "integral_localization"
        },
        proof: p,
    })
}

fn recurrence(ring: Ring, seed: i64, multiplier: i64, dir: Direction) -> Result<Facts, String> {
    // f_n = seed * multiplier^n. Group adjacent maps starting at n=1.
    scalar_list(&[seed, multiplier])?;
    let c = Z::from(seed) * multiplier;
    let mut p = json!({"initial":seed,"ratio":multiplier,"start":1});
    if c.is_zero() {
        p["stable_after"] = json!(1);
        return Ok(Facts::stable(true, "recurrence_zero", p));
    }
    if let Ring::Cyclic(m) | Ring::Field(m) = ring {
        // For n>=1 every map is divisible by c. Its prime divisors are
        // exactly those of c, hence each is a unit on the stable part.
        let (h, g) = residue_image(&c, m);
        p["stable_after"] = json!(h);
        p["stable_generator"] = json!(g % m);
        p["stable_order"] = json!(m / g);
        return Ok(Facts::stable(m == g, "recurrence_finite_image", p));
    }
    if matches!(ring, Ring::Rational) || c.abs().is_one() {
        p["stable_after"] = json!(0);
        return Ok(Facts::stable(false, "recurrence_units", p));
    }
    let inverse = dir == Direction::Inverse;
    if inverse {
        p["paired_index"] = json!({"start":1,"step":2});
        p["minimum_index"] = json!(4);
        p["rhs"] = json!("one_at_odd_indices_zero_elsewhere");
    } else {
        p["invert"] = json!(c.abs().to_string());
    }
    Ok(Facts {
        zero: Some(inverse),
        ml: Some(false),
        method: if inverse {
            "recurrence_integral_obstruction"
        } else {
            "recurrence_localization"
        },
        proof: p,
    })
}

fn diagonal(factors: &[Factor], dir: Direction) -> Result<Facts, String> {
    require(
        (1..=16).contains(&factors.len()),
        "expected 1 to 16 summands",
    )?;
    let (mut zero, mut ml) = (true, true);
    let mut pieces = Vec::new();
    for f in factors {
        let name = if f.modulus == 0 {
            "Z".to_owned()
        } else {
            format!("Z/{}", f.modulus)
        };
        let x = periodic(parse_ring(&name)?, &f.prefix, &f.cycle, dir)?;
        zero &= x.zero == Some(true);
        ml &= x.ml == Some(true);
        pieces.push(x.finish(dir, &name));
    }
    Ok(Facts {
        zero: Some(zero),
        ml: Some(ml),
        method: "finite_direct_sum",
        proof: json!({"summands":pieces}),
    })
}

/// Check the specified symbolic family. All maps are defined for the entire
/// index domain except in the explicit unknown-tail form. The latter cannot
/// promote observations into a universal conclusion.
pub fn certify(data: &Value) -> Answer {
    require(data.to_string().len() <= 65536, "tower input too large")?;
    let Tower {
        ring,
        direction,
        family,
    } = serde_json::from_value(data.clone()).map_err(|_| "invalid tower schema")?;
    let r = parse_ring(&ring)?;
    let inv = direction == Direction::Inverse;
    let facts = match family {
        Family::Simultaneous { cycle } => {
            require(
                inv && matches!(r, Ring::Integer | Ring::Rational),
                "block sections need an inverse Z or Q tower",
            )?;
            matrix::sections(r, &cycle)?
        }
        Family::Diagram { operation, maps } => diagram::certify(r, &operation, &maps)?,
        Family::Unknown { prefix } => {
            scalar_list(&prefix)?;
            Facts {
                zero: None,
                ml: None,
                method: "unknown_tail",
                proof: json!({"observed_steps":prefix.len(),"missing":["universal_tail"]}),
            }
        }
        Family::Finite { maps } => {
            scalar_list(&maps)?;
            Facts::stable(false, "finite_endpoint", json!({"last":maps.len()}))
        }
        Family::EventualZero { prefix } => {
            scalar_list(&prefix)?;
            Facts::stable(
                true,
                "eventually_zero",
                json!({"first_zero_object":prefix.len()+1}),
            )
        }
        Family::Periodic { prefix, cycle } => periodic(r, &prefix, &cycle, direction)?,
        Family::Matrix { prefix, cycle } => matrix::periodic(r, &prefix, &cycle, direction)?,
        Family::Recurrence { seed, multiplier } => recurrence(r, seed, multiplier, direction)?,
        Family::Diagonal { factors } => {
            require(matches!(r, Ring::Integer), "diagonal presentations use Z")?;
            diagonal(&factors, direction)?
        }
        Family::Projection {} => Facts::stable(
            false,
            if inv {
                "split_projection"
            } else {
                "split_inclusion"
            },
            json!({"dimension":"n","map":if inv {"drop_last"} else {"append_zero"},
              "object":if inv {"countable_product"} else {"countable_direct_sum"}}),
        ),
        Family::AffineZero { slope, intercept } => {
            require(
                slope <= 1_000_000 && intercept <= 1_000_000,
                "oversized support parameters",
            )?;
            Facts::stable(
                true,
                "degreewise_zero",
                json!({"degree_domain":"integers","zero_from":{"abs_degree_coefficient":slope,"constant":intercept},
              "stabilization":"max(n,zero_from(degree))","uniform_in_degree":slope==0}),
            )
        }
        Family::SparseZero {} => Facts::stable(
            true,
            "power_of_two_cuts",
            json!({"zero_edge":"n+1_is_power_of_two","stabilization":"least_power_of_two_ge_n_plus_one","uniform_delay":false}),
        ),
    };
    Ok(facts.finish(direction, &ring))
}
