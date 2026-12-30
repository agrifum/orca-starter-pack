"""Hooki, kontrola i skrypt dołączający na tymczasowych repozytoriach."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SZABLON = Path(__file__).resolve().parents[2]


class StarterTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='starter-test-')
        self.addCleanup(self.temp.cleanup)
        self.p = Path(self.temp.name).resolve() / 'projekt'
        self.p.mkdir()
        self.git('init', '-q')
        # Atrapa: prawdziwy skan sekretów trwa 2 s i robi go scripts/check.sh.
        self.bin = Path(self.temp.name) / 'bin'
        self.bin.mkdir()
        (self.bin / 'gitleaks').write_text('#!/bin/sh\nexit 0\n')
        (self.bin / 'gitleaks').chmod(0o755)

    def git(self, *a):
        subprocess.run(['git', '-C', self.p, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *a], check=True, capture_output=True)

    def zapisz(self, nazwa, tresc):
        (self.p / nazwa).parent.mkdir(parents=True, exist_ok=True)
        (self.p / nazwa).write_text(tresc, encoding='utf-8')

    def dolacz(self, *a):
        return subprocess.run([sys.executable, '-B', SZABLON / 'scripts/dolacz.py', self.p, *a], capture_output=True, text=True)

    def hook(self, nazwa, **pola):
        env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(self.p), 'PATH': f'{self.bin}:{os.environ["PATH"]}'}
        return subprocess.run([self.p / '.claude/hooks' / nazwa], input=json.dumps({'session_id': 's1', **pola}), env=env, capture_output=True, text=True)

    def opisz(self):
        self.zapisz('AGENTS.md', '# Opis\n')

    def ustaw_testy(self, kod):
        self.zapisz('scripts/testy.sh', f'#!/bin/sh\nexit {kod}\n')

    def test_spis_zgodny_z_repozytorium(self):
        pliki = subprocess.check_output(['git', '-C', SZABLON, 'ls-files', '-co', '--exclude-standard'], text=True).split('\n')
        pliki = {x for x in pliki if x and (SZABLON / x).exists()} - {'README.md'}
        spis = [w.split()[1] for w in (SZABLON / '.starter-pack/pliki.txt').read_text().splitlines() if not w.startswith('#')]
        self.assertEqual(sorted(pliki), sorted(spis))

    def test_nowy_pusty_projekt(self):
        self.dolacz()
        self.assertIn('pusty projekt', self.hook('start.sh').stdout)
        self.assertEqual(self.hook('koniec.sh').returncode, 0)

    def test_brak_opisu_blokuje_tylko_po_zmianach(self):
        self.zapisz('kod.py', 'x = 1\n')
        self.dolacz()
        self.ustaw_testy(0)
        self.assertIn('nie ma jeszcze jego opisu', self.hook('start.sh').stdout)
        self.assertEqual(self.hook('koniec.sh').returncode, 0, 'same pytania')
        self.zapisz('kod.py', 'x = 2\n')
        w = self.hook('koniec.sh')
        self.assertEqual(w.returncode, 2)
        self.assertIn('opis projektu (AGENTS.md): FAIL', w.stderr)
        w = self.hook('koniec.sh', stop_hook_active=True)
        self.assertEqual(w.returncode, 0)
        self.assertIn('systemMessage', json.loads(w.stdout))
        self.opisz()
        self.assertEqual(self.hook('koniec.sh').returncode, 0)
        self.assertEqual(self.hook('start.sh').stdout, '')

    def test_testy_projektu(self):
        self.zapisz('kod.py', 'x = 1\n')
        self.dolacz()
        self.opisz()
        self.hook('start.sh')
        for kod, oczekiwany in ((1, 2), (3, 0), (0, 0)):
            self.ustaw_testy(kod)
            self.assertEqual(self.hook('koniec.sh').returncode, oczekiwany, kod)

    def test_zmiana_po_commicie_tez_jest_sprawdzana(self):
        self.zapisz('kod.py', 'x = 1\n')
        self.dolacz()
        self.git('add', '-A')
        self.git('commit', '-qm', 'a')
        self.hook('start.sh')
        self.zapisz('kod.py', 'x = 2\n')
        self.git('commit', '-qam', 'b')
        self.assertEqual(self.hook('koniec.sh').returncode, 2)

    def test_dolaczenie_nie_nadpisuje(self):
        self.zapisz('AGENTS.md', 'moje\n')
        self.zapisz('.claude/settings.json', '{}\n')
        self.assertIn('Hooki nie działają', self.dolacz().stdout)
        self.assertEqual((self.p / 'AGENTS.md').read_text(), 'moje\n')
        self.assertEqual((self.p / '.claude/settings.json').read_text(), '{}\n')
        self.assertEqual((self.p / 'CLAUDE.md').read_text(), '@AGENTS.md\n')
        self.assertFalse((self.p / 'docs').exists())

    def test_projekt_z_claude_md_nie_dostaje_agents_md(self):
        self.zapisz('CLAUDE.md', 'moje\n')
        self.dolacz()
        self.assertFalse((self.p / 'AGENTS.md').exists())
        self.assertEqual((self.p / 'CLAUDE.md').read_text(), 'moje\n')

    def test_aktualizacja(self):
        self.dolacz()
        sumy = self.p / '.starter-pack/sumy.json'
        stary = 'scripts/preflight.sh'
        self.zapisz(stary, 'stara wersja\n')
        d = json.loads(sumy.read_text())
        d[stary] = hashlib.sha256(b'stara wersja\n').hexdigest()
        sumy.write_text(json.dumps(d))
        self.zapisz('scripts/check.sh', 'zmienione przez projekt\n')
        (self.p / 'orca.yaml').unlink()
        przed = sumy.read_text()
        self.assertIn(f'AKTUALIZUJ {stary}', self.dolacz('--proba').stdout)
        self.assertEqual((self.p / stary).read_text(), 'stara wersja\n')
        self.assertEqual(sumy.read_text(), przed)
        for _ in range(2):
            self.dolacz()
        self.assertEqual((self.p / stary).read_bytes(), (SZABLON / stary).read_bytes())
        self.assertEqual((self.p / 'scripts/check.sh').read_text(), 'zmienione przez projekt\n')
        self.assertFalse((self.p / 'orca.yaml').exists())

    def test_wymaga_git(self):
        w = subprocess.run([sys.executable, '-B', SZABLON / 'scripts/dolacz.py', self.temp.name], capture_output=True, text=True)
        self.assertIn('git init', w.stderr)
        self.assertNotEqual(w.returncode, 0)


if __name__ == '__main__':
    unittest.main()
