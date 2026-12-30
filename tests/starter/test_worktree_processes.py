"""Exercise the POSIX supervisor without touching any pre-existing process."""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / '.starter-pack' / 'wzory' / 'worktree-processes.py'


@unittest.skipUnless(os.name == 'posix' and shutil.which('git'), 'requires POSIX and git')
class WorktreeProcessesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='orca-process-test-')
        self.roots = [Path(self.temp.name) / x for x in ('a', 'b')]
        for root in self.roots:
            root.mkdir()
            subprocess.run(['git', 'init', '-q', str(root)], check=True)

    def tearDown(self):
        for root in self.roots:
            self.run_cmd(root, 'stop', check=False)
            shutil.rmtree(self.control_dir(root), ignore_errors=True)
        self.temp.cleanup()

    @staticmethod
    def control_dir(root):
        key = hashlib.sha256(os.fsencode(os.path.realpath(root))).hexdigest()[:24]
        return Path('/tmp') / f'orca-worktree-{os.getuid()}-{key}'

    def run_cmd(self, root, *args, check=True):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15, check=check)

    def test_isolation_and_duplicate_start(self):
        self.run_cmd(self.roots[0], 'stop')
        for root in self.roots:
            self.run_cmd(root, 'start', sys.executable, '-c',
                         "import os,time; open('pid','w').write(str(os.getpid())); time.sleep(120)")
        for root in self.roots:
            for _ in range(100):
                if (root / 'pid').exists():
                    break
                time.sleep(.02)
            self.assertTrue((root / 'pid').exists())
        other = int((self.roots[1] / 'pid').read_text())
        self.assertNotEqual(self.run_cmd(self.roots[0], 'start', 'sleep', '120', check=False).returncode, 0)
        self.run_cmd(self.roots[0], 'stop')
        os.kill(other, 0)  # stopping one worktree must not stop the other
        self.run_cmd(self.roots[0], 'stop')
        self.run_cmd(self.roots[1], 'stop')
        with self.assertRaises(ProcessLookupError):
            os.kill(other, 0)

    def test_stale_socket_fails_closed(self):
        root = self.roots[0]
        directory = self.control_dir(root)
        directory.mkdir(mode=0o700, exist_ok=True)
        stale = directory / 'control.sock'
        stale.write_text('fixture')
        try:
            self.assertNotEqual(self.run_cmd(root, 'start', 'sleep', '120', check=False).returncode, 0)
            self.assertNotEqual(self.run_cmd(root, 'stop', check=False).returncode, 0)
            self.assertTrue(stale.exists())
        finally:
            stale.unlink()

    def test_invalid_command_fails(self):
        self.assertNotEqual(self.run_cmd(self.roots[0], 'unexpected', check=False).returncode, 0)


if __name__ == '__main__':
    unittest.main()
