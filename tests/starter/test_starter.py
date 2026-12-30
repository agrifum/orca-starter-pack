"""Hooki, kontrola i skrypt dołączający na tymczasowych repozytoriach."""
import hashlib
import json
import os
import re
import shutil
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
        for kod, oczekiwany in ((1, 2), (124, 2), (3, 0), (0, 0)):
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

    def test_kolejna_edycja_am_przed_pierwszym_commitem(self):
        self.dolacz()
        self.opisz()
        self.ustaw_testy(1)
        plik = self.p / 'dane.bin'
        plik.write_bytes(b'\x00A')
        self.git('add', 'dane.bin')
        plik.write_bytes(b'\x00B')
        self.hook('start.sh')
        plik.write_bytes(b'\x00C')
        w = self.hook('koniec.sh')
        self.assertEqual(w.returncode, 2, w.stderr)
        self.assertIn('testy projektu: FAIL', w.stderr)

    def test_stop_zglasza_limit_jako_not_run(self):
        self.dolacz()
        self.opisz()
        self.hook('start.sh')
        self.zapisz('kod.py', 'x = 1\n')
        # Skróć czekanie w kopii. Potomek ignoruje TERM i dziedziczy wyjście hooka.
        check = self.p / 'scripts/check.sh'
        tekst = check.read_text()
        self.assertIn('testy.wait(timeout=60)', tekst)
        check.write_text(tekst.replace('testy.wait(timeout=60)', 'testy.wait(timeout=1)'))
        self.zapisz('scripts/testy.sh', '#!/bin/sh\ntrap "" TERM\nsleep 8\n')
        env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(self.p), 'PATH': f'{self.bin}:{os.environ["PATH"]}'}
        w = subprocess.run([self.p / '.claude/hooks/koniec.sh'], input='{"session_id":"s1"}',
                           env=env, capture_output=True, text=True, timeout=5)
        self.assertEqual(w.returncode, 0, w.stderr)
        self.assertIn('NOT_RUN (limit 60 s)', json.loads(w.stdout)['systemMessage'])

    def test_odcisk_z_dowiazaniem_do_folderu(self):
        def odcisk():
            w = subprocess.run([self.p / '.claude/hooks/stan.sh'], cwd=self.p, capture_output=True, text=True)
            self.assertEqual(w.stderr, '')
            return w.stdout
        self.dolacz()
        self.zapisz('.agents/skills/a/SKILL.md', 'x\n')
        (self.p / '.claude/skills').mkdir()
        (self.p / '.claude/skills/a').symlink_to('../../.agents/skills/a')
        przed = odcisk()
        self.assertEqual(przed, odcisk())
        self.zapisz('.agents/skills/a/SKILL.md', 'y\n')
        self.assertNotEqual(przed, odcisk())

    def test_dolaczenie_nie_nadpisuje(self):
        self.zapisz('AGENTS.md', 'moje\n')
        self.zapisz('.claude/settings.json', '{}\n')
        self.assertIn('Ręcznie .claude/settings.json:', self.dolacz().stdout)
        self.assertEqual((self.p / 'AGENTS.md').read_text(), 'moje\n')
        self.assertEqual((self.p / '.claude/settings.json').read_text(), '{}\n')
        self.assertEqual((self.p / 'CLAUDE.md').read_text(), '@AGENTS.md\n')
        self.assertFalse((self.p / 'docs').exists())

    def test_projekt_z_claude_md_nie_dostaje_agents_md(self):
        self.zapisz('CLAUDE.md', 'moje\n')
        w = self.dolacz()
        self.assertIn('Ręcznie CLAUDE.md:', w.stdout)
        self.assertIn('Ręcznie AGENTS.md: Utwórz plik', w.stdout)
        self.assertFalse((self.p / 'AGENTS.md').exists())
        self.assertEqual((self.p / 'CLAUDE.md').read_text(), 'moje\n')
        w = subprocess.run(['scripts/opis-projektu.sh'], cwd=self.p, capture_output=True, text=True)
        self.assertEqual(w.returncode, 1)
        self.assertEqual(w.stdout.strip(), 'brak AGENTS.md')

    def test_plan_pokazuje_reczna_integracje(self):
        pliki = ['AGENTS.md', 'CLAUDE.md', 'orca.yaml', '.claude/settings.json']
        for nazwa in pliki:
            self.zapisz(nazwa, 'moje\n')
        w = self.dolacz('--proba')
        self.assertEqual(w.returncode, 0, w.stderr)
        for nazwa in pliki:
            self.assertIn(f'Ręcznie {nazwa}:', w.stdout)
        self.assertEqual(self.dolacz().returncode, 0)
        for nazwa in pliki:
            self.assertEqual((self.p / nazwa).read_text(), 'moje\n')

    def test_kolizje_typow_pliku(self):
        (self.p / 'orca.yaml').mkdir()
        self.zapisz('.claude', 'plik zamiast katalogu\n')
        w = self.dolacz()
        self.assertEqual(w.returncode, 0, w.stderr)
        self.assertIn('orca.yaml (ścieżka nie jest zwykłym plikiem)', w.stdout)
        self.assertIn('.claude/settings.json (ścieżka nadrzędna .claude nie jest zwykłym katalogiem)', w.stdout)
        self.assertTrue((self.p / 'orca.yaml').is_dir())
        self.assertEqual((self.p / '.claude').read_text(), 'plik zamiast katalogu\n')

    def test_podfolder_wskazuje_korzen(self):
        podfolder = self.p / 'podfolder'
        podfolder.mkdir()
        w = subprocess.run([sys.executable, SZABLON / 'scripts/dolacz.py', podfolder, '--proba'],
                           capture_output=True, text=True)
        self.assertEqual(w.returncode, 1)
        self.assertIn(f'główny folder repozytorium Git: {self.p}', w.stderr)
        self.assertNotIn('git init', w.stderr)

    def test_tryb_szablonu_zalezy_od_lokalnej_flagi(self):
        self.dolacz()
        self.git('remote', 'add', 'origin', 'https://example.invalid/orca-starter-pack.git')
        polecenie = ['scripts/opis-projektu.sh']
        self.assertEqual(subprocess.check_output(polecenie, cwd=self.p, text=True).strip(), 'pusty')
        self.git('config', '--local', 'starterpack.szablon', 'true')
        self.assertEqual(subprocess.check_output(polecenie, cwd=self.p, text=True).strip(), 'szablon')

    def test_opublikowane_sumy_szablonu(self):
        kopia = Path(self.temp.name) / 'zrodlo'
        self.kopiuj_szablon(kopia)
        (kopia / '.starter-pack/sumy.json').write_text('{}\n')
        subprocess.run(['git', 'init', '-q', kopia], check=True)
        subprocess.run(['git', '-C', kopia, 'config', '--local', 'starterpack.szablon', 'true'], check=True)
        subprocess.run([sys.executable, '-B', kopia / 'scripts/dolacz.py', '--odswiez-sumy'], check=True)
        self.assertEqual((SZABLON / '.starter-pack/sumy.json').read_text(),
                         (kopia / '.starter-pack/sumy.json').read_text(),
                         'Uruchom python3 scripts/dolacz.py --odswiez-sumy w klonie szablonu')

    @staticmethod
    def kopiuj_szablon(cel):
        spis = (SZABLON / '.starter-pack/pliki.txt').read_text().splitlines()
        for wiersz in spis:
            if wiersz.startswith('#') or not wiersz.strip():
                continue
            _, nazwa = wiersz.split()
            plik = cel / nazwa
            plik.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SZABLON / nazwa, plik)

    def test_aktualizacja_kopii_z_github_template(self):
        self.kopiuj_szablon(self.p)
        zrodlo = Path(self.temp.name) / 'zrodlo'
        self.kopiuj_szablon(zrodlo)
        oryginal = self.p / 'scripts/check.sh'
        nowy = oryginal.read_text() + '\n# Nowa wersja\n'
        (zrodlo / 'scripts/check.sh').write_text(nowy)
        self.zapisz('scripts/preflight.sh', '# Własna wersja\n')
        (zrodlo / 'scripts/preflight.sh').write_text('# Nowa wersja upstream\n')
        w = subprocess.run([sys.executable, '-B', zrodlo / 'scripts/dolacz.py', self.p],
                           capture_output=True, text=True)
        self.assertEqual(w.returncode, 0, w.stderr)
        self.assertIn('AKTUALIZUJ scripts/check.sh', w.stdout)
        self.assertEqual(oryginal.read_text(), nowy)
        self.assertEqual((self.p / 'scripts/preflight.sh').read_text(), '# Własna wersja\n')

    def test_check_pomija_braki_i_zaostrza_tryb_na_zyczenie(self):
        self.dolacz()
        self.opisz()
        self.ustaw_testy(0)
        for program in ('bash', 'git', 'grep', 'awk', 'head', 'env'):
            (self.bin / program).symlink_to(shutil.which(program))
        (self.bin / 'gitleaks').unlink()
        env = {**os.environ, 'PATH': str(self.bin)}
        def check(*args):
            return subprocess.run(['scripts/check.sh', *args], cwd=self.p, env=env, capture_output=True, text=True)

        w = check()
        self.assertEqual(w.returncode, 0, w.stderr)
        self.assertIn('Podsumowanie: PASS=4, FAIL=0, NOT_RUN=2', w.stdout)
        self.assertIn('Pominięte kontrole:\n- lychee offline (brak Dockera)', w.stdout)
        self.assertIn('- gitleaks working tree (not history) (brak gitleaks)', w.stdout)
        self.assertEqual(check('--wymagaj-wszystkich').returncode, 1)

        docker = self.bin / 'docker'
        docker.write_text('#!/bin/sh\n[ "$1 $2" = "image inspect" ] && exit 1\nexit 99\n')
        docker.chmod(0o755)
        w = check()
        self.assertEqual(w.returncode, 0, w.stderr)
        self.assertIn('lychee offline: NOT_RUN (obraz niedostępny lokalnie)', w.stdout)
        docker.write_text('#!/bin/sh\n[ "$1 $2" = "image inspect" ] && exit 0\nexit 1\n')
        w = check()
        self.assertEqual(w.returncode, 1)
        self.assertIn('lychee offline: FAIL', w.stderr)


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

    def test_nowy_plik_szablonu_trafia_do_dolaczonego_projektu(self):
        self.dolacz()
        sumy = self.p / '.starter-pack/sumy.json'
        d = json.loads(sumy.read_text())
        del d['.gitignore']
        sumy.write_text(json.dumps(d))
        (self.p / '.gitignore').unlink()
        (self.p / 'orca.yaml').unlink()
        self.dolacz()
        self.assertTrue((self.p / '.gitignore').exists())
        self.assertFalse((self.p / 'orca.yaml').exists())

    def test_aktualizuje_tylko_wspolne_zasady_w_agents_md(self):
        self.dolacz()
        nowy = (SZABLON / 'AGENTS.md').read_text()
        wspolne = nowy[nowy.index('## Zasady wspólne'):]
        stare = '## Zasady wspólne\n\n- Stara zasada.'
        sumy = self.p / '.starter-pack/sumy.json'
        d = json.loads(sumy.read_text())
        d['AGENTS.md: Zasady wspólne'] = hashlib.sha256(stare.encode()).hexdigest()
        sumy.write_text(json.dumps(d))
        self.zapisz('AGENTS.md', '# Mój opis\n\n' + stare + '\n\n## Moje\n\n- x\n')
        self.assertIn('AKTUALIZUJ AGENTS.md: Zasady wspólne', self.dolacz().stdout)
        self.assertEqual((self.p / 'AGENTS.md').read_text(), '# Mój opis\n\n' + wspolne + '\n## Moje\n\n- x\n')
        self.zapisz('AGENTS.md', wspolne + '- Moja zasada.\n')
        self.assertIn('POMIŃ      AGENTS.md: Zasady wspólne', self.dolacz().stdout)
        self.assertIn('Moja zasada', (self.p / 'AGENTS.md').read_text())

    def test_gitignore_projektu_tylko_podpowiedz(self):
        self.zapisz('.gitignore', '.env\n')
        w = self.dolacz('--proba').stdout
        self.assertIn('Dopisz do .gitignore projektu: .env.*, !.env.example, .claude/settings.local.json', w)
        self.assertNotIn('Dopisz', self.dolacz().stdout.split('Dopisz do .gitignore')[0])
        self.assertEqual((self.p / '.gitignore').read_text(), '.env\n')

    def test_wymaga_git(self):
        w = subprocess.run([sys.executable, '-B', SZABLON / 'scripts/dolacz.py', self.temp.name], capture_output=True, text=True)
        self.assertIn('git init', w.stderr)
        self.assertNotEqual(w.returncode, 0)


class WzoryTest(unittest.TestCase):
    WZORY = SZABLON / '.starter-pack/wzory'

    def test_struktura_opisuje_kazdy_wzor(self):
        opis = (SZABLON / '.starter-pack/struktura.md').read_text(encoding='utf-8')
        for plik in self.WZORY.iterdir():
            self.assertIn(f'`{plik.name}` →', opis)
            if plik.suffix != '.py':
                self.assertLessEqual(len(plik.read_text(encoding='utf-8').splitlines()), 20, plik.name)

    def test_naglowki_i_skladnia(self):
        for nazwa, pola in (('zasada.md', ['paths']), ('skill.md', ['name', 'description']), ('subagent.md', ['name', 'description', 'tools', 'model'])):
            tekst = (self.WZORY / nazwa).read_text(encoding='utf-8')
            self.assertTrue(tekst.startswith('---\n'), nazwa)
            naglowek = tekst.split('---\n')[1]
            self.assertEqual([w.split(':')[0] for w in naglowek.splitlines() if not w.startswith(' ')], pola)
        self.assertIn('mcpServers', json.loads((self.WZORY / 'mcp.json').read_text()))
        subprocess.run(['bash', '-n', self.WZORY / 'hook.sh'], check=True)

    def test_szablon_nie_ma_plikow_wczytywanych_na_zapas(self):
        for nazwa in ('.claude/rules', '.claude/skills', '.claude/agents', '.agents', '.mcp.json', '.worktreeinclude'):
            self.assertFalse((SZABLON / nazwa).exists(), nazwa)

    def test_instrukcje_wzorow(self):
        opis = (SZABLON / '.starter-pack/struktura.md').read_text()
        self.assertNotIn('Ponad 10 zasad', opis)
        self.assertIn('Read, Write lub Edit', opis)
        self.assertIn('Codex ma osobne', opis)
        self.assertIn('chmod +x', (self.WZORY / 'hook.sh').read_text())


class OrcaTest(unittest.TestCase):
    @staticmethod
    def sekcja(yaml, nazwa):
        return re.search(rf'^  {nazwa}: \|\n((?:    .*\n)+)', yaml, re.M)[1]

    def test_opcjonalne_archive_bez_pliku_lub_pythona(self):
        self.assertNotIn('  archive:', (SZABLON / 'orca.yaml').read_text())
        archive = self.sekcja((SZABLON / '.starter-pack/wzory/archive.yaml').read_text(), 'archive')
        with tempfile.TemporaryDirectory() as katalog:
            def run():
                return subprocess.run([shutil.which('bash'), '-ec', archive], cwd=katalog, env={'PATH': katalog},
                                      capture_output=True, text=True, check=True).stdout
            self.assertIn('NOT_RUN (brak skryptu)', run())
            (Path(katalog) / 'scripts').mkdir()
            (Path(katalog) / 'scripts/worktree-processes.py').touch()
            self.assertIn('NOT_RUN (brak python3)', run())

    def test_setup_blokuje_start_tylko_gdy_brakuje_narzedzia_dla_lockfile(self):
        yaml = (SZABLON / 'orca.yaml').read_text()
        self.assertIn('setupAgentStartupPolicy: wait-for-setup', yaml)
        self.assertIn('defaultTabs:\n  - title: Agent\n  - title: Git\n    command: git status --short --branch', yaml)
        setup = self.sekcja(yaml, 'setup')
        with tempfile.TemporaryDirectory() as katalog:
            root = Path(katalog)
            (root / 'scripts').mkdir()
            pre = root / 'scripts/preflight.sh'
            pre.write_text('#!/bin/sh\nexit 0\n')
            pre.chmod(0o755)
            (root / 'pyproject.toml').touch()
            def run():
                return subprocess.run([shutil.which('bash'), '-ec', setup], cwd=root, env={'PATH': katalog},
                                      capture_output=True, text=True)
            self.assertEqual(run().returncode, 0)
            for lock, program, args in [('uv.lock', 'uv', 'sync --locked'), ('package-lock.json', 'npm', 'ci')]:
                (root / lock).touch()
                w = run()
                self.assertEqual(w.returncode, 1)
                self.assertIn(f'Brak {program}.', w.stderr)
                (root / program).write_text('#!/bin/sh\nprintf "%s\\n" "$*"\n')
                (root / program).chmod(0o755)
                self.assertEqual(run().stdout.strip(), args)
                (root / lock).unlink()


if __name__ == '__main__':
    unittest.main()
