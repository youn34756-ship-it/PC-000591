# Proposed parallel verifier for PC-591

The submitted certificate is unchanged. Its SHA-256 is
c1ea57af6a5406b43590e24a5c5b0c16f53ca9b371e8635b7c3437847ddcdacf.

The bundled single-process verifier exceeded a 180-second deadline on our machine. This directory proposes a parallel execution patch for maintainer review and adoption. It uses Python's standard library and the task's allowance of eight CPUs.

## Measured replay

On 4 December 2026, the proposed verifier completed in **147.797302974 seconds** and returned exactly the same complete JSON verdict as the original submission's recorded bundled-verifier run, including L3, objective 1.533854377386614, 702585 rectangles, 53384 monotonicity acceptances and 297429 curvature leaves.

Hardware was an Intel Core i9-13900H. Ubuntu 22.04 under WSL2 exposed eight logical CPUs. Python was CPython 3.10.12, GCC 11.4.0. The wall-clock measurement includes starting the checker subprocess, reading and validating the certificate, creating workers, all checks and collecting the verdict. It excludes interpreter installation. See timing.json.

From the repository root on Linux, run

~~~sh
python3 optimization/benchmark.py
~~~

Or run the proposed verifier directly

~~~sh
python3 optimization/check.py submission
~~~

No additional Python packages are required.

## Patch and equivalence

The source is the official tasks/PC-000591/tests/verifier/check.py from dataset revision d7cc5a3a65a28bb5ae9d34a018a42f370c3436a9. Its SHA-256 is ac6a27571810ec5bfd4722977f6c2629e2da2fe1f5e180ec68bdf887a5281eaa. The current dataset main checker was downloaded on 4 December 2026 and has the same hash. The original task declares CC-BY-4.0. Attribution is to Physics Commons, OpenRSI Foundation.

parallel-verifier.patch contains the execution change. Input validation, exact integer formulas, outward rounding, origin and tail checks, record comparison and objective computation use the original code.

The parent checks the first five levels of the original subdivision tree. The surviving disjoint blocks are checked by up to eight forked workers. Every worker runs the original traversal and proof tests. Their counts are summed and the original global MAX_RECTANGLES cap is enforced. On platforms without fork the blocks run serially.

Results are collected in frontier order. For an invalid certificate with several failing cells, the first reported failing cell can differ from the serial traversal. The acceptance conditions are unchanged.

equivalence-small.json records a valid small certificate and two deliberately damaged variants. Both implementations agree on acceptance or rejection in all three cases. For the valid case the full verdict and every count agree. The damaged-middle case reports a different failing cell. The full submitted L3 certificate's complete verdict also agrees exactly.

The optimization remains a proposal pending official adoption. The original submission folder continues to contain only its original certificate.json.
