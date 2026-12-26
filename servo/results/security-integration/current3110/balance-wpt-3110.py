"""Run the repository WPT runner with balance explicitly enabled and ports locked."""
import fcntl
import json
from pathlib import Path
import sys

ROOT = Path('/private/tmp/servo-security-reconcile-3110/repo')
sys.path.insert(0, str(ROOT / 'scripts'))
import servo_wpt

original_prefs = servo_wpt.stage_prefs


def balance_prefs(*args, **kwargs):
    path = original_prefs(*args, **kwargs)
    values = json.loads(path.read_text())
    values['layout_css_text_wrap_style_enabled'] = True
    path.write_text(json.dumps(values, indent=2) + '\n')
    return path


servo_wpt.stage_prefs = balance_prefs

if __name__ == '__main__':
    # Worker processes import this module, so only the launcher acquires the lock.
    # Keep this file in place: unlinking it would let another process lock a new inode.
    with open('/tmp/browser-engine-experiments-security-wpt.lock', 'a') as lock:
        print('Waiting for shared WPT lock', flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        print('Acquired lock; explicitly enabling layout_css_text_wrap_style_enabled', flush=True)
        sys.exit(servo_wpt.main())
