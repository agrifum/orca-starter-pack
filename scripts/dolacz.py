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


def zapisz_sumy(plik, sumy):
    plik.write_text(json.dumps(sumy, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')


def sumy_szablonu():
    sumy = {nazwa: suma(SZABLON / nazwa) for rodzaj, nazwa in spis()
            if rodzaj in ('wspolny', 'projekt')}
    sumy[SEKCJA] = suma_tekstu(sekcja(SZABLON / 'AGENTS.md'))
    return sumy


def kolizja(plik, cel):
    """Rozpoznaje dowiązania i ścieżki zajęte przez niewłaściwy typ pliku."""
    for folder in reversed(plik.relative_to(cel).parents):
        katalog = cel / folder
        if katalog.is_symlink() or (katalog.exists() and not katalog.is_dir()):
            return f'ścieżka nadrzędna {folder} nie jest zwykłym katalogiem'
    if plik.is_symlink():
        return 'dowiązanie'
    if plik.exists() and not plik.is_file():
        return 'ścieżka nie jest zwykłym plikiem'
    return ''


def plan(cel):
    """Zwraca [(czynność, ścieżka, powód)] i sumy wspólnych plików zapisane przy ostatnim dołączeniu."""
    zapis = cel / SUMY
    sumy = json.loads(zapis.read_text(encoding='utf-8')) if zapis.exists() else {}
    wynik = []
    # Projekt z własnym CLAUDE.md bez AGENTS.md ma już opis: nowy AGENTS.md byłby drugim źródłem zasad.
    ma_wlasny_opis = (cel / 'CLAUDE.md').exists() and not (cel / 'AGENTS.md').exists()
    for rodzaj, nazwa in spis():
        zrodlo, plik = SZABLON / nazwa, cel / nazwa
        if rodzaj not in ('wspolny', 'projekt'):
            continue
        if powod := kolizja(plik, cel):
            wynik.append(('POMIŃ', nazwa, powod))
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
    agents = cel / 'AGENTS.md'
    stara = '' if kolizja(agents, cel) else sekcja(agents)
    nowa = sekcja(SZABLON / 'AGENTS.md')
    if stara and stara != nowa:
        zgodna = sumy.get(SEKCJA) == suma_tekstu(stara)
        wynik.append(('AKTUALIZUJ', SEKCJA, '') if zgodna else ('POMIŃ', SEKCJA, 'zmieniona w projekcie; porównaj z szablonem'))
    return wynik, sumy


def brakujace_wiersze(cel):
    """Wzorce sekretów i plików prywatnych, których nie ma w .gitignore projektu."""
    szablon = (SZABLON / '.gitignore').read_text(encoding='utf-8').split('# Artefakty')[0].splitlines()
    ma = (cel / '.gitignore').read_text(encoding='utf-8').splitlines()
    return [w for w in szablon if w and not w.startswith('#') and w not in ma]


def wskazowki(wynik, cel):
    instrukcje = {
        'CLAUDE.md': 'Przenieś wspólne zasady do AGENTS.md i dołącz je przez @AGENTS.md w CLAUDE.md. Zachowaj instrukcje właściwe tylko dla Claude.',
        'AGENTS.md': 'Zachowaj opis projektu i porównaj sekcję „Zasady wspólne” z AGENTS.md szablonu. Dodaj zgodne reguły ręcznie.',
        SEKCJA: 'Porównaj sekcję „Zasady wspólne” z AGENTS.md szablonu i ręcznie przenieś potrzebne zmiany.',
        'orca.yaml': 'Porównaj scripts.setup, setupAgentStartupPolicy i defaultTabs z orca.yaml szablonu. '
                     'Dodaj potrzebne wpisy do istniejących sekcji i zachowaj własne polecenia. '
                     'Stare scripts.archive dla worktree-processes.py usuń, jeśli nie używasz tego procesu, '
                     'lub dostosuj według .starter-pack/wzory/archive.yaml.',
        '.claude/settings.json': 'Porównaj tablice hooks.SessionStart i hooks.Stop z .claude/settings.json szablonu. Dopisz brakujące hooki do istniejących tablic.',
    }
    for czynnosc, nazwa, powod in wynik:
        if czynnosc != 'POMIŃ' or nazwa not in instrukcje:
            continue
        if nazwa == 'AGENTS.md' and powod == 'projekt ma zasady w CLAUDE.md':
            print('Ręcznie AGENTS.md: Utwórz plik ze wspólnymi zasadami z CLAUDE.md i szablonu, aby Codex je wczytał.')
        elif powod != 'usunięty przez projekt':
            print(f'Ręcznie {nazwa}: {instrukcje[nazwa]}')
    gitignore = cel / '.gitignore'
    if not kolizja(gitignore, cel) and gitignore.is_file() and (brak := brakujace_wiersze(cel)):
        print('\nDopisz do .gitignore projektu: ' + ', '.join(brak))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('projekt', type=Path, nargs='?')
    tryb = p.add_mutually_exclusive_group()
    tryb.add_argument('--proba', action='store_true', help='pokaż plan bez zmian')
    tryb.add_argument('--odswiez-sumy', action='store_true', help='zapisz sumy w repozytorium szablonu')
    a = p.parse_args()
    if a.odswiez_sumy:
        if a.projekt is not None:
            p.error('--odswiez-sumy nie przyjmuje ścieżki projektu')
        flaga = subprocess.run(['git', '-C', str(SZABLON), 'config', '--local', '--bool', '--get',
                                'starterpack.szablon'], capture_output=True, text=True)
        if flaga.stdout.strip() != 'true':
            sys.exit('Najpierw w repozytorium szablonu ustaw: git config --local starterpack.szablon true')
        zapisz_sumy(SZABLON / SUMY, sumy_szablonu())
        return
    if a.projekt is None:
        p.error('podaj ścieżkę projektu')
    cel = a.projekt.resolve()
    git = subprocess.run(['git', '-C', str(cel), 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    if git.returncode:
        sys.exit('Nie znaleziono repozytorium Git. Wskaż główny folder projektu lub najpierw użyj git init.')
    korzen = Path(git.stdout.strip()).resolve()
    if korzen != cel:
        sys.exit(f'Wskaż główny folder repozytorium Git: {korzen}')
    if cel == SZABLON:
        sys.exit('To jest repozytorium szablonu.')
    if powod := kolizja(cel / SUMY, cel):
        sys.exit(f'{SUMY}: {powod}. Usuń kolizję przed dołączeniem.')
    wynik, sumy = plan(cel)
    for czynnosc, nazwa, powod in wynik:
        print(f'{czynnosc:<11}{nazwa}' + (f' ({powod})' if powod else ''))
        if czynnosc in ('DODAJ', 'AKTUALIZUJ') and not a.proba:
            if nazwa == SEKCJA:
                agents = cel / 'AGENTS.md'
                agents.write_text(agents.read_text(encoding='utf-8').replace(sekcja(agents), sekcja(SZABLON / 'AGENTS.md'), 1), encoding='utf-8')
                continue
            (cel / nazwa).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SZABLON / nazwa, cel / nazwa)
    if not a.proba:
        # Suma zmienionego przez projekt pliku zostaje stara, więc kolejne dołączenie też go nie nadpisze.
        wzorcowe = sumy_szablonu()
        for nazwa, wzorzec in wzorcowe.items():
            plik = cel / ('AGENTS.md' if nazwa == SEKCJA else nazwa)
            if kolizja(plik, cel) or not plik.is_file():
                continue
            odcisk = suma_tekstu(sekcja(plik)) if nazwa == SEKCJA else suma(plik)
            if odcisk == wzorzec:
                sumy[nazwa] = wzorzec
        (cel / SUMY).parent.mkdir(exist_ok=True)
        zapisz_sumy(cel / SUMY, sumy)
    wskazowki(wynik, cel)


if __name__ == '__main__':
    main()
