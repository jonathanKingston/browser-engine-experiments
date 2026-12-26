"""Launch one owned counter pair only after explicit coordinator release.

The recovered common/active runners remain byte-identical. This separate adapter
owns child process groups, disk guards and immutable per-variant archives.
"""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import re
import runpy
import signal
import stat
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

ROOT = Path('/private/tmp/servo-security-counter-fresh')
REPO = ROOT / 'validation-repo'
WORKSPACE = ROOT / 'workspace'
ENGINE = WORKSPACE / 'blitz'
TARGET = ROOT / 'target'
OUTPUT = ROOT / 'pair-1'
ARTIFACTS = ROOT / 'artifacts'
WPT = Path('/private/tmp/servo-security-wpt-pristine')
RUST = Path('/Users/jonathankingston/.rustup/toolchains/1.99.1-aarch64-apple-darwin/bin')
PYTHON = Path('/Users/jonathankingston/.local/share/uv/python/cpython-3.11.16-macos-aarch64-none/bin')
GIB = 1024 ** 3
FREE_FLOOR = 64 * GIB
TARGET_CAP = 24 * GIB
ARTIFACTS_CAP = 4 * GIB
OVERLAY = ('wpt/runner/src/main.rs', 'wpt/runner/timeout-quarantine.txt')
LABELS = {side + '-' + kind for side in ('before', 'after')
          for kind in ('integration', 'wpt-build', 'wpt')}


class Cancelled(RuntimeError):
    pass


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def no_links(path):
    """Check existing path components without following any symlink."""
    path = Path(os.path.abspath(path))
    if '/Volumes/' in str(path):
        raise ValueError(f'External-volume path is forbidden: {path}')
    current = Path('/')
    for part in path.parts[1:]:
        current /= part
        try:
            mode = os.lstat(current).st_mode
        except FileNotFoundError:
            break
        if stat.S_ISLNK(mode):
            raise ValueError(f'Unexpected symlink: {current}')
    return path


def write_json(path, value):
    temporary = path.with_name(path.name + '.partial')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def tree_bytes(path):
    """Logical bytes; hardlinks count per path and symlinks are never followed."""
    if not path.exists():
        return 0
    total = 0
    pending = [path]
    while pending:
        try:
            entries = os.scandir(pending.pop())
        except FileNotFoundError:
            continue  # A Cargo temporary directory vanished before its scan.
        for entry in entries:
            try:
                info = entry.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue  # Cargo can replace a temporary file during the walk.
            if stat.S_ISDIR(info.st_mode):
                pending.append(Path(entry.path))
            elif stat.S_ISREG(info.st_mode):
                total += info.st_size
    return total


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        # Some macOS execution contexts deny signal-0 after the group is gone.
        # Confirm membership read-only; never infer disappearance from EPERM.
        groups = subprocess.check_output(['/bin/ps', '-axo', 'pgid='],
                                         text=True, stderr=subprocess.PIPE)
        return pgid in {int(line.strip()) for line in groups.splitlines() if line.strip()}


def stop_owned_group(process, grace=5.0):
    """Do not return while this owned group remains; caller retains its locks."""
    pgid = process.pid  # Popen(start_new_session=True) created this exact group.
    if group_alive(pgid):
        try:
            os.killpg(pgid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        process.poll()  # Reap the direct child before checking the group again.
        if not group_alive(pgid):
            return
        time.sleep(0.1)
    if group_alive(pgid):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    # Even an uninterruptible child must finish before the runner unwinds locks.
    process.wait()
    while group_alive(pgid):
        time.sleep(0.1)


def copy_checked(source, destination):
    source = no_links(source)
    if not stat.S_ISREG(os.lstat(source).st_mode):
        raise ValueError(f'Archive source is not a regular file: {source}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(destination)
    expected = sha(source)
    temporary = destination.with_name(destination.name + '.partial')
    try:
        with source.open('rb') as src, temporary.open('xb') as dst:
            while block := src.read(1024 * 1024):
                dst.write(block)
        if sha(temporary) != expected or sha(source) != expected:
            raise RuntimeError(f'Archive changed during copy: {source}')
        temporary.chmod(stat.S_IMODE(source.stat().st_mode) & ~0o222)
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return {'source': str(source), 'path': str(destination),
            'sha256': expected, 'bytes': destination.stat().st_size}


def clean_environment():
    removed = ('GIT_', 'CARGO_', 'RUST', 'DYLD_')
    tool_flags = {'CC', 'CXX', 'AR', 'LD', 'CFLAGS', 'CXXFLAGS', 'CPPFLAGS',
                  'LDFLAGS', 'LIBRARY_PATH', 'CPATH', 'CPLUS_INCLUDE_PATH',
                  'PKG_CONFIG_PATH', 'PKG_CONFIG_LIBDIR', 'PKG_CONFIG_SYSROOT_DIR',
                  'SDKROOT', 'DEVELOPER_DIR', 'PWD', 'OLDPWD'}
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(removed) and key not in tool_flags
           and '/Volumes/' not in value}
    env.update(PATH=f'{RUST}:{PYTHON}:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',
               CARGO_HOME=str(ROOT / 'cargo-home'), CARGO_TERM_COLOR='never',
               RUSTC=str(RUST / 'rustc'), RUSTDOC=str(RUST / 'rustdoc'),
               GIT_NO_LAZY_FETCH='1', GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL='/dev/null', GIT_OPTIONAL_LOCKS='0',
               PYTHONDONTWRITEBYTECODE='1', PWD=str(ROOT))
    return env


class OwnedRuns:
    # The facade preserves check_output; only the common runner's run() calls
    # receive process supervision. Repository helper modules remain untouched.
    check_output = staticmethod(subprocess.check_output)
    STDOUT = subprocess.STDOUT

    def __init__(self):
        self.active = None
        self.starting = False
        self.cleaning = False
        self.reason = None
        self.stopped = threading.Event()
        self.disk_lock = threading.Lock()
        self.guard = None
        self.previous_handlers = {}
        self.record = {'status': 'preflight', 'pid': os.getpid(), 'started': utc(),
                       'limits': {'free_floor_bytes': FREE_FLOOR,
                                  'target_cap_bytes': TARGET_CAP,
                                  'artifacts_cap_bytes': ARTIFACTS_CAP,
                                  'size_metric': 'logical regular-file bytes, no symlink traversal'},
                       'runs': [], 'archives': {}}

    def save(self):
        write_json(ARTIFACTS / 'launcher.json', self.record)

    def cancelled(self):
        if self.reason:
            raise Cancelled(self.reason)

    def signal_handler(self, number, _frame):
        self.reason = self.reason or f'Received signal {number}'
        # During spawn/cleanup the state transition must finish. During an
        # active child the run loop handles cancellation before unwinding locks.
        if self.active is None and not self.starting and not self.cleaning:
            raise Cancelled(self.reason)

    def check_limits(self, sizes):
        with self.disk_lock:
            free = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
            usage = {'free_bytes': free, 'checked': utc()}
            if free < FREE_FLOOR:
                raise Cancelled(f'Free space {free} below {FREE_FLOOR}')
            if sizes:
                usage.update(target_bytes=tree_bytes(TARGET), artifacts_bytes=tree_bytes(ARTIFACTS))
                if usage['target_bytes'] > TARGET_CAP:
                    raise Cancelled(f'Target exceeds {TARGET_CAP} bytes')
                if usage['artifacts_bytes'] > ARTIFACTS_CAP:
                    raise Cancelled(f'Artifacts exceed {ARTIFACTS_CAP} bytes')
            write_json(ARTIFACTS / 'disk-guardian.json', usage)

    def watch(self):
        next_sizes = time.monotonic() + 30
        while not self.stopped.wait(5):
            now = time.monotonic()
            sizes = now >= next_sizes
            try:
                self.check_limits(sizes)
            except BaseException as error:
                self.reason = f'Disk guardian: {error}'
                # Wakes a blocking flock as well as an active run loop.
                os.kill(os.getpid(), signal.SIGTERM)
                return
            if sizes:
                next_sizes = now + 30

    def source_metadata(self):
        indexed = subprocess.check_output(['git', 'write-tree'], cwd=ENGINE, text=True).strip()
        return {'indexed_tree': indexed,
                'fixture_sha256': sha(ENGINE / 'tests/blitz-tests/tests/counter_bytes.rs'),
                'cargo_lock_sha256': sha(ENGINE / 'Cargo.lock'),
                'runtime_overlay_files': {name: sha(ENGINE / name) for name in OVERLAY}}

    def archive(self, label, log):
        self.cancelled()
        destination = ARTIFACTS / label
        destination.mkdir(exist_ok=False)
        metadata = self.source_metadata()
        if label.endswith('-integration'):
            paths = re.findall(r'^\s*Running tests/all\.rs \((.+)\)\s*$', log.read_text(), re.MULTILINE)
            if len(set(paths)) != 1:
                raise RuntimeError(f'Cannot identify exactly one integration executable in {log}')
            binary = Path(paths[0])
            if not binary.is_absolute():
                binary = ENGINE / binary
            binary = no_links(binary)
            if not binary.is_relative_to(TARGET / 'release/deps'):
                raise ValueError(f'Integration executable is outside owned target: {binary}')
            metadata['binary'] = copy_checked(binary, destination / 'all')
        elif label.endswith('-wpt-build'):
            metadata['binary'] = copy_checked(TARGET / 'release/wpt', destination / 'wpt')
            overlay = subprocess.check_output(['git', 'diff', '--binary', '--', *OVERLAY], cwd=ENGINE)
            patch = destination / 'runtime-overlay.patch'
            patch.write_bytes(overlay)
            patch.chmod(0o444)
            metadata['runtime_overlay_patch_sha256'] = sha(patch)
        else:
            source = no_links(ENGINE / 'wpt/output')
            if not source.is_dir():
                raise FileNotFoundError(source)
            metadata['output_files'] = {}
            for folder, dirs, files in os.walk(source, followlinks=False):
                for name in dirs + files:
                    no_links(Path(folder) / name)
                for name in sorted(files):
                    self.cancelled()
                    file = Path(folder) / name
                    relative = file.relative_to(source)
                    metadata['output_files'][str(relative)] = copy_checked(
                        file, destination / 'output' / relative)
        metadata['log'] = copy_checked(log, destination / log.name)
        write_json(destination / 'metadata.json', metadata)
        self.record['archives'][label] = {'metadata': str(destination / 'metadata.json'),
                                          'metadata_sha256': sha(destination / 'metadata.json')}
        self.check_limits(True)
        self.save()

    def run(self, args, **kwargs):
        self.cancelled()
        log = no_links(Path(kwargs['stdout'].name))
        label = log.stem
        if label not in LABELS or log.parent != OUTPUT:
            raise ValueError(f'Unexpected owned run log: {log}')
        if any('/Volumes/' in str(arg) for arg in args):
            raise ValueError('External-volume command argument')
        if any('/Volumes/' in value for value in kwargs['env'].values()):
            raise ValueError('External-volume child environment')
        process = None
        start = time.monotonic()
        entry = {'label': label, 'command': [str(arg) for arg in args], 'started': utc()}
        try:
            self.starting = True
            try:
                process = subprocess.Popen(args, start_new_session=True, close_fds=True, **kwargs)
                self.active = process
                entry.update(pid=process.pid, pgid=process.pid)
                write_json(ARTIFACTS / 'current-child.json', dict(entry, active=True, launcher_pid=os.getpid()))
                self.record['runs'].append(entry)
                self.save()
            finally:
                self.starting = False
            while process.poll() is None:
                self.cancelled()
                time.sleep(0.2)
            self.cancelled()
        finally:
            if process is not None:
                self.cleaning = True
                try:
                    # Also remove descendants left after a normal parent exit.
                    stop_owned_group(process)
                finally:
                    self.active = None
                    self.cleaning = False
                entry.update(returncode=process.returncode, seconds=round(time.monotonic()-start, 3), ended=utc())
                write_json(ARTIFACTS / 'current-child.json', dict(entry, active=False, launcher_pid=os.getpid()))
                self.save()
        allowed = (0, 101) if label.endswith('-integration') else (0,)
        if process.returncode in allowed:
            self.archive(label, log)
        return subprocess.CompletedProcess(args, process.returncode)

    def start(self):
        self.check_limits(True)
        for number in (signal.SIGINT, signal.SIGTERM):
            self.previous_handlers[number] = signal.signal(number, self.signal_handler)
        self.guard = threading.Thread(target=self.watch, name='counter-disk-guardian', daemon=True)
        self.guard.start()

    def close(self):
        self.stopped.set()
        if self.guard:
            self.guard.join()
        for number, handler in self.previous_handlers.items():
            signal.signal(number, handler)


def optional_metric(name, integer=False):
    try:
        value = subprocess.check_output(['/usr/sbin/sysctl', '-n', name],
                                        text=True, stderr=subprocess.PIPE).strip()
        return int(value) if integer else value
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        return {'status': 'unavailable', 'error': type(error).__name__}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release-build-slot', action='store_true', required=True,
                        help='coordinator has explicitly released this job to compile')
    parser.parse_args()
    for path in (ROOT, REPO, WORKSPACE, ENGINE, ROOT/'cargo-home', WPT, RUST, PYTHON, Path('/opt/homebrew/bin')):
        no_links(path)
        if not path.is_dir():
            raise FileNotFoundError(path)
    no_links(TARGET)
    no_links(ARTIFACTS)
    no_links(OUTPUT)
    if OUTPUT.exists() or ARTIFACTS.exists():
        raise FileExistsError('This launcher requires new pair-1 and artifacts directories')
    free = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
    if free < FREE_FLOOR:
        raise Cancelled(f'Preflight free space {free} below {FREE_FLOOR}')
    ARTIFACTS.mkdir()
    env = clean_environment()
    os.environ.clear()
    os.environ.update(env)
    os.chdir(ROOT)
    owner = OwnedRuns()
    common = REPO / 'blitz/bench/counter_bytes.py'
    active = REPO / 'blitz/bench/counter_bytes_active.py'
    owner.record.update(
        launcher_sha256=sha(Path(__file__)),
        unchanged_runners={str(path): sha(no_links(path)) for path in (common, active)},
        adaptation='Owned process groups, cancellation, disk guards and archive hooks only; recovered runners unchanged',
        platform=platform.uname()._asdict(),
        cpu=optional_metric('machdep.cpu.brand_string'),
        physical_memory_bytes=optional_metric('hw.memsize', integer=True),
        rustc=subprocess.check_output([str(RUST/'rustc'), '--version'], text=True).strip(),
        system_font_locations=['/System/Library/Fonts', '/Library/Fonts', str(Path.home()/'Library/Fonts')],
        environment={key: env[key] for key in ('PATH','CARGO_HOME','RUSTC','RUSTDOC','GIT_NO_LAZY_FETCH')},
        expected_selection_sha256=sha(ROOT/'expected-urls.txt'),
        private_workspace_retained=str(WORKSPACE))
    owner.save()
    original = None
    old_argv, old_path = sys.argv[:], sys.path[:]
    try:
        owner.start()
        sys.path.insert(0, str(common.parent))
        paired = importlib.import_module('counter_bytes')
        if Path(paired.__file__) != common:
            raise RuntimeError('Wrong paired runner module')
        original = paired.subprocess
        paired.subprocess = owner
        sys.argv = [str(active), '--workspace', str(WORKSPACE), '--output', str(OUTPUT),
                    '--target-dir', str(TARGET), '--wpt', str(WPT)]
        owner.record['status'] = 'running'
        owner.save()
        runpy.run_path(str(active), run_name='__main__')
        if owner.record['unchanged_runners'] != {str(path): sha(path) for path in (common, active)}:
            raise RuntimeError('Recovered runner bytes changed')
        owner.record['status'] = 'completed'
    except BaseException as error:
        owner.record.update(status='cancelled' if isinstance(error, Cancelled) else 'failed',
                            error=f'{type(error).__name__}: {error}')
        raise
    finally:
        if original is not None:
            paired.subprocess = original
        sys.argv, sys.path = old_argv, old_path
        owner.close()
        owner.record['ended'] = utc()
        owner.save()


if __name__ == '__main__':
    main()
