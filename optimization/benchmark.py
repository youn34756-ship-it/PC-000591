import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
submission = root.parent / "submission"
env = os.environ.copy()
start = time.perf_counter()
try:
    proc = subprocess.run([sys.executable, str(root / "check.py"), str(submission)],
                          env=env, capture_output=True, text=True, timeout=180)
    result = dict(exit_code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
except subprocess.TimeoutExpired:
    result = dict(timeout=True)
result.update(wall_seconds=time.perf_counter()-start, budget_seconds=180,
              python=sys.version, platform=platform.platform(),
              certificate_sha256=hashlib.sha256((submission/"certificate.json").read_bytes()).hexdigest(),
              optimized_verifier_sha256=hashlib.sha256((root/"check.py").read_bytes()).hexdigest())
print(json.dumps(result, indent=2))
