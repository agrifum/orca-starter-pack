#!/usr/bin/env python3
"""Dołącza Starter Pack do istniejącego repozytorium Git albo aktualizuje jego wspólne pliki.

Nie nadpisuje plików, które projekt miał wcześniej lub sam zmienił. Niczego nie commituje.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SZABLON = Path(__file__).resolve().parents[1]
SUMY = '.starter-pack/sumy.json'
SEKCJA = 'AGENTS.md: Zasady wspólne'


def spis():
    wiersze = (SZABLON / '.starter-pack/pliki.txt').read_text(encoding='utf-8').splitlines()
    return [w.split() for w in wiersze if w and not w.startswith('#')]


def suma(plik):
    return hashlib.sha256(plik.read_bytes()).hexdigest()


def sekcja(plik):
    """Sekcja „Zasady wspólne” z AGENTS.md albo pusty tekst."""
    tekst = plik.read_text(encoding='utf-8') if plik.is_file() else ''
    m = re.search(r'^## Zasady wspólne\n.*?(?=^## |\Z)', tekst, re.M | re.S)
    return m[0].rstrip() if m else ''


def suma_tekstu(tekst):
    return hashlib.sha256(tekst.encode()).hexdigest()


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
            if rodzaj == 'projekt' and nazwa in sumy:
                wynik.append(('POMIŃ', nazwa, 'usunięty przez projekt'))
            else:
                wynik.append(('DODAJ', nazwa, ''))
        elif suma(plik) == suma(zrodlo):
            wynik.append(('BEZ ZMIAN', nazwa, ''))
        elif rodzaj == 'wspolny' and sumy.get(nazwa) == suma(plik):
            wynik.append(('AKTUALIZUJ', nazwa, ''))
        else:
            wynik.append(('POMIŃ', nazwa, 'plik należy do projektu' if rodzaj == 'projekt' else 'zmieniony w projekcie'))
    stara, nowa = sekcja(cel / 'AGENTS.md'), sekcja(SZABLON / 'AGENTS.md')
    if stara and stara != nowa and not (cel / 'AGENTS.md').is_symlink():
        zgodna = sumy.get(SEKCJA) == suma_tekstu(stara)
        wynik.append(('AKTUALIZUJ', SEKCJA, '') if zgodna else ('POMIŃ', SEKCJA, 'zmieniona w projekcie; porównaj z szablonem'))
    return wynik, sumy


def brakujace_wiersze(cel):
    """Wzorce sekretów i plików prywatnych, których nie ma w .gitignore projektu."""
    szablon = (SZABLON / '.gitignore').read_text(encoding='utf-8').split('# Artefakty')[0].splitlines()
    ma = (cel / '.gitignore').read_text(encoding='utf-8').splitlines()
    return [w for w in szablon if w and not w.startswith('#') and w not in ma]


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
            if nazwa == SEKCJA:
                agents = cel / 'AGENTS.md'
                agents.write_text(agents.read_text(encoding='utf-8').replace(sekcja(agents), sekcja(SZABLON / 'AGENTS.md')), encoding='utf-8')
                continue
            (cel / nazwa).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SZABLON / nazwa, cel / nazwa)
    if not a.proba:
        # Suma zmienionego przez projekt pliku zostaje stara, więc kolejne dołączenie też go nie nadpisze.
        for rodzaj, nazwa in spis():
            if rodzaj != 'szablon' and (cel / nazwa).is_file() and suma(cel / nazwa) == suma(SZABLON / nazwa):
                sumy[nazwa] = suma(SZABLON / nazwa)
        if sekcja(cel / 'AGENTS.md') == sekcja(SZABLON / 'AGENTS.md'):
            sumy[SEKCJA] = suma_tekstu(sekcja(SZABLON / 'AGENTS.md'))
        (cel / SUMY).parent.mkdir(exist_ok=True)
        (cel / SUMY).write_text(json.dumps(sumy, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    ustawienia = cel / '.claude/settings.json'
    if ustawienia.exists() and 'hooks/koniec.sh' not in ustawienia.read_text(encoding='utf-8'):
        print(f'\nHooki nie działają: projekt ma własny .claude/settings.json. Dopisz do niego sekcję "hooks" z {SZABLON}/.claude/settings.json')
    if (cel / '.gitignore').exists() and (brak := brakujace_wiersze(cel)):
        print('\nDopisz do .gitignore projektu: ' + ', '.join(brak))


if __name__ == '__main__':
    main()
