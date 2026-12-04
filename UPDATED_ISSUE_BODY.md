### Problem

PC-591. The sharp universal Lieb–Oxford constant (https://openrsi.foundation/openrsi-physics/#commons/p/PC-000591).

### Result

The submitted rational shell certificate proves C_LO ≤ 1.5338543774 in three dimensions, rounded upward. This strictly improves the registered universal upper bound of 1.534173360. It uses 98 shell radii, 16 zero-mass covariance channels and 1,243 finite intervals.

### Claim

improvement of the published record

### Checker verdict

```json
{"valid": true, "level": "A", "milestone": "L3", "score": 1.533854377386614, "objective": 1.533854377386614, "improves_record": true, "message": "Verified exact continuous certificate: shells=98, channels=16, intervals=1243, rectangles=702585, monotone=53384, curvature_leaves=297429; certified C_LO <= 1.5338543774 strictly improves record 1.53417336"}
```

### Materials

https://github.com/youn34756-ship-it/PC-000591/tree/88df6f291487f6e9eda11b8f131494c3df823b94

- [Verifier command, interpreter, hardware and time-budget disclosure](https://github.com/youn34756-ship-it/PC-000591/blob/88df6f291487f6e9eda11b8f131494c3df823b94/RUNTIME_CONFIGURATION.md)
- [Redacted AI construction trajectory](https://github.com/youn34756-ship-it/PC-000591/blob/88df6f291487f6e9eda11b8f131494c3df823b94/trajectory/README.md)

The 98-shell certificate is unchanged. The documented 147.797302974-second successful L3 replay uses a proposed eight-process execution patch. The unmodified bundled checker exceeded an imposed 180-second deadline on the documented hardware. Acceptance of that parallel configuration is pending maintainer confirmation.

### Sources used

Ye Li's published five-channel certificate and data, used as the starting point: https://github.com/pkupkupku123/improvement-lieb-oxford-bound
Lewin, Lieb and Seiringer, Improved Lieb–Oxford bound on the indirect and exchange energies: https://arxiv.org/abs/2203.12473
Physics Commons task and verifier: https://huggingface.co/datasets/OpenPhysics-Bench/physics-commons-tasks/tree/d7cc5a3a65a28bb5ae9d34a018a42f370c3436a9/tasks/PC-000591

### Tools used

OpenAI Codex (GPT-6) assisted with construction, numerical optimization and verification. The search used Python, NumPy, SciPy, Numba, CVXPY and Clarabel. The official V2 checker was run locally on the submitted certificate.

### Contributors

Jing-Hong Han | College of Science, China Agricultural University | | youn34756-ship-it | solver

### Notes

The bound applies to all admissible particle numbers and distributions. A matching lower bound remains open. The pinned repository includes submission/certificate.json, the verifier output, a work log and a separate rational audit of the objective.

### Confirmation

- [x] Every reference is real and was opened by me or my agent; no number, citation or quote is invented.
- [x] I agree that the text of this issue is published under CC BY 4.0, and that the linked code may be reused under its own license.

### Credit consent

- [x] I agree to be credited as an author on OpenRSI-Physics follow-up papers according to contribution (each listed contributor has agreed).
- [x] The website may show contributors' names and affiliations.