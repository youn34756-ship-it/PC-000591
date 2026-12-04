# PC-591 runtime configuration requested by the maintainer

The current certificate is the original 98-shell submission. Its SHA-256 is c1ea57af6a5406b43590e24a5c5b0c16f53ca9b371e8635b7c3437847ddcdacf. Source commit 02683f13b151cd0b2ab5d1299074b28587a18d87 introduced this certificate. Commit 160a221ce6fddc6434f1e3bdbcaa60ad66b08c60 added runtime experiments, the proposed parallel execution patch and the redacted AI construction trajectory.

## Successful measured rerun

Run from the repository root on Linux

~~~sh
python3 optimization/benchmark.py
~~~

| Item | Recorded configuration |
|---|---|
| Interpreter | CPython 3.10.12, GCC 11.4.0 |
| Operating system | Ubuntu 22.04 under WSL2, Linux 6.6.87.2 |
| Hardware | Intel Core i9-13900H, eight logical CPUs exposed to Linux |
| Verifier | Proposed eight-process patch, optimization/check.py |
| Verifier SHA-256 | 61321efafa8d1a5ccd0437dec8cf3221da6924ff3375bfc57b3ff8518aec72b3 |
| Enforced subprocess deadline | 180 seconds |
| Measured wall time | 147.79730297399965 seconds |
| Result | valid true, level A, L3, objective 1.533854377386614, improves_record true |

The measurement includes starting the verifier process, reading the certificate, creating workers, checking all regions and collecting the verdict. The complete measured verdict is in optimization/timing.json. It agrees exactly with the original recorded verifier verdict, including every reported rectangle count.

## Does this configuration meet the requested 180-second limit?

The measured parallel configuration completes within 180 seconds. It changes the execution of the bundled verifier and requires maintainer adoption. This measurement establishes the time for the proposed patch.

The unmodified bundled verifier exceeded an imposed 180-second deadline on this hardware. Its CPython replay report is verification/runtime-linux-cpython.json in commit 160a221ce6fddc6434f1e3bdbcaa60ad66b08c60. The unmodified-checker command, with TASK pointing to the official PC-000591 package, is

~~~sh
timeout 180s python3 -I "$TASK/tests/verifier/check.py" "$(pwd)/submission"
~~~

Official automatic attempts 1 and 2 both accepted the original certificate at L3. Those public messages omit the interpreter version and elapsed wall time. They establish acceptance of the certificate. They do not establish a successful 180-second rerun on the documented local configuration.

Thus fulfillment of a 180-second requirement using the bundled unmodified checker remains unestablished. Please confirm whether the exact parallel execution patch can be adopted for the requested reproduction.

## AI construction record

trajectory/README.md and its linked JSONL file contain the redacted task-specific original tool calls and observed outputs. The certificate and the mathematical upper bound are unchanged by these documentation additions.
