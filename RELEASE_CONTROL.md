# Alpha.11 release control

[PR #68](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/68) merged to [main at 33286cb3](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33286cb36dc2f90e27dacb76e0f907ab80747d94). The owner approved [technical qualification](release-control/SCOPE_AUTHORIZATION.md) for the unchanged tree and expected scope. Publication requires a separate decision on successful main attempts. See the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11_RELEASE_CHECKLIST.md).

## Technical review

All nine files in the [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254791/attempts/1) match both the candidate and the reconstructed proposal. The [pinned inputs](release-control/alpha11-pins.json) bind 91 candidate source references and 146 Zeta-23 source references at two revisions. The verifier and generator digests match alpha.10. The new [kernel projection](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/adr/kernel-projection.md) brings the bounded scope to 207 contracts, 5,276 reference cases and 269 controls. This check confirms source identities. Independent review of applicability, licensing and E6 remains separate.

Use a clean checkout of the exact candidate and a local Zeta-23 clone containing both pinned revisions. Write the report outside the checkout.

```sh
python3 -B -I release-control/prepare_alpha11.py --repo /path/to/clean-candidate \
  --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results
```

[Measured solver runs and seed history](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/33286cb36dc2f90e27dacb76e0f907ab80747d94/verification/measurements/alpha11) · [Formal coverage](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11-COVERAGE.md)
