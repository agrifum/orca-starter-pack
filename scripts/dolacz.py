#!/usr/bin/env python3
"""Dołącza Starter Pack do istniejącego repozytorium Git albo aktualizuje jego wspólne pliki.

Nie nadpisuje plików, które projekt miał wcześniej lub sam zmienił. Niczego nie commituje.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

SZABLON = Path(__file__).resolve().parents[1]
SUMY = '.starter-pack/sumy.json'


def spis():
    wiersze = (SZABLON / '.starter-pack/pliki.txt').read_text(encoding='utf-8').splitlines()
    return [w.split() for w in wiersze if w and not w.startswith('#')]


def suma(plik):
    return hashlib.sha256(plik.read_bytes()).hexdigest()


def plan(cel):
    """Zwraca [(czynność, ścieżka, powód)] i sumy wspólnych plików zapisane przy ostatnim dołączeniu."""
    zapis = cel / SUMY
    sumy = json.loads(zapis.read_text(encoding='utf-8')) if zapis.exists() else {}
    wynik = []
    # Projekt z własnym CLAUDE.md bez AGENTS.md ma już opis: nowy AGENTS.md byłby drugim źródłem zasad.
    ma_wlasny_opis = (cel / 'CLAUDE.md').exists() and not (cel / 'AGENTS.md').exists()
    for rodzaj, nazwa in spis():
        zrodlo, plik = SZABLON / nazwa, cel / nazwa
        if rodzaj == 'szablon':
            continue
        if plik.is_symlink() or not plik.parent.resolve().is_relative_to(cel):
            wynik.append(('POMIŃ', nazwa, 'dowiązanie'))
        elif nazwa == 'AGENTS.md' and ma_wlasny_opis:
            wynik.append(('POMIŃ', nazwa, 'projekt ma zasady w CLAUDE.md'))
        elif not plik.exists():
            if rodzaj == 'projekt' and sumy:
                wynik.append(('POMIŃ', nazwa, 'usunięty przez projekt'))
            else:
                wynik.append(('DODAJ', nazwa, ''))
        elif suma(plik) == suma(zrodlo):
            wynik.append(('BEZ ZMIAN', nazwa, ''))
        elif rodzaj == 'wspolny' and sumy.get(nazwa) == suma(plik):
            wynik.append(('AKTUALIZUJ', nazwa, ''))
        else:
            wynik.append(('POMIŃ', nazwa, 'plik należy do projektu' if rodzaj == 'projekt' else 'zmieniony w projekcie'))
    return wynik, sumy


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('projekt', type=Path)
    p.add_argument('--proba', action='store_true', help='pokaż plan bez zmian')
    a = p.parse_args()
    cel = a.projekt.resolve()
    git = subprocess.run(['git', '-C', str(cel), 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    if git.returncode or Path(git.stdout.strip()).resolve() != cel:
        sys.exit(f'{cel} nie jest głównym folderem repozytorium Git. Najpierw: git init')
    if cel == SZABLON:
        sys.exit('To jest repozytorium szablonu.')
    wynik, sumy = plan(cel)
    for czynnosc, nazwa, powod in wynik:
        print(f'{czynnosc:<11}{nazwa}' + (f' ({powod})' if powod else ''))
        if czynnosc in ('DODAJ', 'AKTUALIZUJ') and not a.proba:
            (cel / nazwa).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SZABLON / nazwa, cel / nazwa)
    if a.proba:
        return
    # Suma zmienionego przez projekt pliku zostaje stara, więc kolejne dołączenie też go nie nadpisze.
    for rodzaj, nazwa in spis():
        if rodzaj == 'wspolny' and (cel / nazwa).is_file() and suma(cel / nazwa) == suma(SZABLON / nazwa):
            sumy[nazwa] = suma(SZABLON / nazwa)
    (cel / SUMY).parent.mkdir(exist_ok=True)
    (cel / SUMY).write_text(json.dumps(sumy, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    if any(n == '.claude/settings.json' and c == 'POMIŃ' for c, n, _ in wynik):
        print(f'\nHooki nie działają: projekt ma własny .claude/settings.json. Dopisz do niego sekcję "hooks" z {SZABLON}/.claude/settings.json')


if __name__ == '__main__':
    main()
