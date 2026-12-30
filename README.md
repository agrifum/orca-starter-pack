# Orca Starter Pack

Szablon dla Claude Code i Codexa w Orce. Oba agenty korzystają ze wspólnych zasad w `AGENTS.md`. Claude wczytuje je przez `CLAUDE.md`.

## Jak zacząć

Na Linuxie potrzebujesz Bash 4.4+, Git i podstawowych narzędzi, w tym `sha256sum`. Instalator, hooki Claude i testy szablonu korzystają z Pythona 3.8 lub nowszego.

- **Nowy projekt.** Na GitHubie wybierz „Use this template”. GitHub kopiuje całe drzewo, w tym pliki utrzymania szablonu i początkowe sumy. W projekcie możesz usunąć `scripts/dolacz.py`, `tests/starter/` i `docs/zasady-starter-packa.md`. Zachowaj `.starter-pack/sumy.json`, jeśli chcesz później pobierać aktualizacje.
- **Istniejący projekt lub aktualizacja.** W aktualnej kopii szablonu uruchom `python3 scripts/dolacz.py --proba ŚCIEŻKA`, wskazując główny folder projektu Git. Przejrzyj plan i uruchom to samo polecenie bez `--proba`. Skrypt pomija pliki zmienione w projekcie, wskazuje potrzebne ręczne połączenia i nie robi commitów.

Reguły ochrony gałęzi z `.github/rulesets` trzeba włączyć osobno w ustawieniach repozytorium na GitHubie.

## Co się dzieje samo

1. Na początku sesji Claude hook `SessionStart` przypomina o brakującym opisie. Codex czyta instrukcje startowe w `AGENTS.md`.
2. Gdy Claude kończy turę, hook `Stop` porównuje stan całego worktree ze stanem zapamiętanym dla sesji. Zmiany uruchamiają `scripts/check.sh --szybko`. Nieudana kontrola wraca do Claude jeden raz. Testy mają do 60 s. Przekroczenie limitu jest raportowane jako `NOT_RUN` bez blokowania.
3. Orca czeka na zakończenie setupu przed startem agenta. Setup uruchamia `uv sync --locked` dla `uv.lock` i `npm ci` dla `package-lock.json`. Karty „Agent” i „Git” są zdefiniowane w `orca.yaml`. Przed pierwszym setupem zatwierdź polecenia z `orca.yaml` w Orce. Bez zgody Orca [pomija setup](https://orca.dev/docs/model/orca-yaml), także z opcją `--setup run`.

## Co instaluje dolacz.py

- Reguły i konfiguracja projektu: `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `orca.yaml`, `.claude/settings.json`.
- Hooki Claude: `.claude/hooks/start.sh`, `.claude/hooks/stan.sh`, `.claude/hooks/koniec.sh`.
- Kontrole: `scripts/preflight.sh`, `scripts/check.sh`, `scripts/opis-projektu.sh`, `scripts/testy.sh`.
- Spis, instrukcje i sumy: `.starter-pack/pliki.txt`, `.starter-pack/struktura.md`, `.starter-pack/sumy.json`.
- Wzory w `.starter-pack/wzory/`: `archive.yaml`, `hook.sh`, `mcp.json`, `skill.md`, `subagent.md`, `worktree-processes.py`, `worktreeinclude`, `zasada.md`.

README, pliki `.github/`, dokumentacja utrzymania, instalator i testy instalatora są kopiowane przez „Use this template”.

## Kontrola i utrzymanie szablonu

Uruchom `./scripts/check.sh` przed PR. Lychee używa obrazu dostępnego lokalnie w Dockerze. Gitleaks sprawdza pliki worktree. Brak narzędzia lub obrazu daje `NOT_RUN`, a lista pominiętych kontroli pojawia się na końcu. Obrazy nie są pobierane automatycznie. Dodaj `--wymagaj-wszystkich`, aby pominięcie dało niezerowy kod wyjścia, albo `--shellcheck`, aby dołączyć ShellCheck.

W klonie służącym do utrzymywania szablonu ustaw `git config --local starterpack.szablon true`. Włącza to testy szablonu i odświeżanie sum. Ustawienie nie przenosi się do nowych projektów. Po zmianie plików z [listy](.starter-pack/pliki.txt) odśwież sumy poleceniem `python3 scripts/dolacz.py --odswiez-sumy` i zapisz `.starter-pack/sumy.json` w commicie.

Rozważ [Copier](https://copier.readthedocs.io/en/stable/updating/), gdy wiele projektów regularnie pobiera aktualizacje szablonu.
