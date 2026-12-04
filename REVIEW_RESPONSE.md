Thank you for the clarification. The verifier command, interpreter, hardware, deadline and measured result are documented in the updated materials at commit 88df6f291487f6e9eda11b8f131494c3df823b94.

Runtime disclosure
https://github.com/youn34756-ship-it/PC-000591/blob/88df6f291487f6e9eda11b8f131494c3df823b94/RUNTIME_CONFIGURATION.md

The successful measured replay command from the repository root on Linux is

```sh
python3 optimization/benchmark.py
```

This used CPython 3.10.12, GCC 11.4.0, Ubuntu 22.04 under WSL2 on Intel Core i9-13900H with eight logical CPUs exposed to Linux. The imposed deadline was 180 seconds. The measured wall time was 147.797302974 seconds, including subprocess startup and worker creation. The result was L3 with objective 1.533854377386614. The full output is in optimization/timing.json.

This successful measurement uses the proposed eight-process execution patch. The unmodified bundled verifier exceeded 180 seconds on the documented hardware. Therefore fulfillment of a 180-second requirement using the unmodified bundled checker remains unestablished. Could you confirm whether the exact parallel execution patch can be adopted for reproduction?

The original 98-shell certificate is retained byte-for-byte, SHA-256 c1ea57af6a5406b43590e24a5c5b0c16f53ca9b371e8635b7c3437847ddcdacf. The redacted AI construction trajectory is available at
https://github.com/youn34756-ship-it/PC-000591/blob/88df6f291487f6e9eda11b8f131494c3df823b94/trajectory/README.md

The Materials link should point to
https://github.com/youn34756-ship-it/PC-000591/tree/88df6f291487f6e9eda11b8f131494c3df823b94
