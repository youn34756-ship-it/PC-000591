# PC-591 · A certified upper bound on the Lieb–Oxford constant

The certificate proves **C_LO ≤ 1.5338543774** in three dimensions, with the decimal rounded upward. It lowers the Physics Commons PC-591 registered upper bound of 1.534173360 by more than 0.0003189826. The sharp value of the universal constant remains open. [PC-591](https://openrsi.foundation/openrsi-physics/#commons/p/PC-591) · [Ye Li's previous bound](https://github.com/pkupkupku123/improvement-lieb-oxford-bound)

On 3 December 2026 the official Physics Commons V2 checker, run locally from dataset revision `d7cc5a3a65a28bb5ae9d34a018a42f370c3436a9`, returned **L3**, `valid: true`, `improves_record: true` and an upward-rounded binary64 objective of **1.533854377386614**. It covered the continuous inequality using 98 shells, 16 covariance channels, 1,243 finite intervals and 702,585 rectangles. [Checker output](verification/check_output.txt) · [Reward](verification/reward.json) · [Official task package](https://huggingface.co/datasets/OpenPhysics-Bench/physics-commons-tasks/tree/d7cc5a3a65a28bb5ae9d34a018a42f370c3436a9/tasks/PC-000591)

The submission consists of one file, [submission/certificate.json](submission/certificate.json). Its SHA-256 is `c1ea57af6a5406b43590e24a5c5b0c16f53ca9b371e8635b7c3437847ddcdacf`. The certificate uses only the problem's standard integer fields. All coefficients needed for independent verification are in this file. [Construction and mathematical scope](Method.md)

## Reproduce the result

Run the following commands in PowerShell from this directory with the official task checkout beside it. The verifier writes the fresh verdict to a new temporary directory and prints it to the terminal.

```powershell
$env:PC_SUBMISSION = (Resolve-Path 'submission').Path
$env:PC_VERIFIER_LOGS = Join-Path ([System.IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
python -I ../Physics-Commons-Official/tasks/PC-000591/tests/run_check.py
```

For a separate rational check of the reported decimal, run `python audit_objective.py submission/certificate.json`. It computes the energy and the integral from the submitted arrays and rounds the upper bound outward. The full checker above also verifies the continuum inequalities.

## Runtime revision requested on issue #151

The unchanged 98-shell certificate completed in **147.80 seconds** with the proposed eight-process verifier. The full JSON verdict is identical to the recorded official-verifier verdict. See [patch and replay instructions](optimization/README.md) and [measured output](optimization/timing.json). Maintainer review and adoption of the execution patch are pending.

The [redacted construction trajectory](trajectory/README.md) links timestamped, task-specific tool calls and their observed outputs from the original AI-assisted construction.

The maintainer-requested command, interpreter and budget disclosure is in [RUNTIME_CONFIGURATION.md](RUNTIME_CONFIGURATION.md). It explicitly states which configuration was measured within 180 seconds.
