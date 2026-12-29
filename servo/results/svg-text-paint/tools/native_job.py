"""Serialize this thread's builds and timed runs with sibling Skim threads."""
import fcntl
import os
import subprocess
import sys
import time

with open('/private/tmp/skim-perf-native-work.lock', 'a+') as lock:
    print(f'{time.time():.3f} waiting for native-work lock', flush=True)
    fcntl.flock(lock, fcntl.LOCK_EX)
    print(f'{time.time():.3f} acquired native-work lock; pid={os.getpid()}', flush=True)
    result = subprocess.run(sys.argv[1:])
    print(f'{time.time():.3f} releasing native-work lock; exit={result.returncode}', flush=True)
    sys.exit(result.returncode)
