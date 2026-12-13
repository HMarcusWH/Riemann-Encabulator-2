# Rule 14 stability in Lean 4

The eleven source modules require Lean 4.35.0 with Init. They do not require Mathlib. Run `python3 -IB replay.py` here with Lean on PATH or LEAN set to the compiler. Every file is compiled in a fresh temporary object directory, in dependency order. The script rejects proof holes, added axioms, missing declarations, unexpected axioms and failed runs. The admissible core principles are propext, Quot.sound and Classical.choice. None of the proofs assumes conservation, relaxation, the padding identities, the stability estimate or its asymptotic order.

## What is proved

A word is a Boolean sequence on the naturals with period n. Densities are functions on sequences satisfying pointwise locality through the first w bits. This represents the full space of functions on w-bit windows, since any such function can evaluate the first w values of its input. The result is generic over linearly ordered commutative rings in Lean's Init hierarchy. All statements are about window sums to avoid a division assumption. Instantiating with real values and dividing by n>0 gives the mean form. No particular construction of the real numbers is imported. A defect upper bound replaces the maximum in the statement. Substituting the finite maximum is valid since it bounds each tested word. The gate acts at the left edge of each triple, so its output is the centered update shifted by one. Hshift proves equality of cyclic sums under such a shift.

H f x n is the sum on n windows, S is the cyclic count of 10 and β f is H f alt 2 minus twice the all-zero value, hence 2(b−a). Near u v c means u≤v+c and v≤u+c. Test f N d means every critical periodic N-word with 4S=N has one-step sum defect at most d. Near and Test use unscaled sums, so a mean error budget δ gives d=Nδ. The Lean declarations below are in namespace Stability. The prefix before the dot in this list identifies the source file.

- Improved.original proves the requested PR 23 upper estimate with 1950w and tests through 36w. The formal proof takes a different route through separated insertions. The historical derivation is retained in PR 23.
- Obstruction.width_lower proves the light-cone obstruction. There is a local observable whose one-step mean defect on every ring is at most 1, but whose distance from any affine function of S/n is at least floor((w+1)/2)/8 in supremum norm. The construction sums the first t iterates without dividing by t. This removes the need to divide the defect as well. The optimal constant must therefore grow at least linearly.
- Variants.one_length proves that the single length 8p with p=w−1 suffices for a bound 128p δ. Improved.stability100 uses lengths 8p and 4 ceil(3p/2) for 100w δ.
- Variants.stability58 gives the 58w δ estimate from two lengths 4 ceil((3p+4w)/2) and 4 ceil(3p/2).
- Optimize.stability_opt uses m=ceil(17w/4). Only the two critical lengths N₁=4 ceil((3p+m)/2) and N₀=4 ceil(3p/2) are required. The mean error is at most (985/17) w δ. The Lean statement multiplies both sides by 17. The rational coefficient improves 58 at a slightly longer cutoff. It is not asserted to be optimal.
- Bounds.local_global requires only bounds on the diameters of H in two critical sectors, independent of how those bounds were obtained. No specific evolution is required by that theorem.

## How the proof works

CA and Relax prove the exact critical dynamics. The adjacent-equality bits D undergo a parallel traffic update after one clearing step. Encode a bit as slope +1 or −1. The slope sum on a critical cycle is zero, so these slopes integrate to a periodic height. Replacing each height by the maximum of itself and its value two sites ahead implements the shifted traffic update on slopes. At length N=2(t+1), t repetitions take a maximum over every other site. That envelope has period two. Its slopes alternate, forcing the original bits at separation two to differ. All such terminal words are rotations. Comparison telescopes the cost along the two relaxing words for N/2 steps each, proving diameter at most N²δ.

Segments, Counts and Reduction subtract the anchored affine statistic and isolate an arbitrary ℓ-bit payload y between zero buffers of length p. Write k for the run count on y padded by zeroes. When 2K≥2p+ℓ, embed it in the periodic word

    0^p  y  0^p  (01)^(K−k)  0^(2K+2k−2p−ℓ).

This has length 4K and run count K. The inequality 2k≤ℓ+1 guarantees that the alternating block covers at least p sites. The cost of that block for the centered density is unchanged on extending it by any even number of bits. Comparing to the all-zero payload leaves exactly the centered cyclic sum on the padded payload. No unknown seam contribution survives.

Bounds.cuts compares the padded sums over all cyclic starts for lengths p and p+m. Their difference is exactly m times the full centered sum. The shorter host uses 2J≥3p, the longer 2K≥3p+m. Consequently the mean bound is ((4K)²+(4J)²)δ/m. Optimizing a continuous relaxation in m gives m near sqrt(18)w. For m=ceil(17w/4), the two tested lengths are bounded by 29w/2 and 6w. The coefficient (985/17) follows by substitution. The formal arithmetic covers every w≥2 including all rounding cases.

These are project-level formal derivations. Historical originality still requires literature review. The Lean proof does not assert a formal result for arbitrary update rules without the stated sector-diameter hypotheses, a sharp numerical constant, a minimum test length, or claims from other research tracks.

