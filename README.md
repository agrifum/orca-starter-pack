# Orca Starter Pack

Szablon projektu dla Claude Code i Codexa w Orce. Projekt sam prosi agenta o opis, a po każdej zmianie zrobionej przez Claude uruchamia kontrolę.

## Jak zacząć

- **Nowy projekt:** na GitHubie wybierz „Use this template”. Pliki szablonu (`tests/starter`, `docs/zasady-starter-packa.md`, `scripts/dolacz.py`) możesz potem usunąć.
- **Istniejący projekt lub aktualizacja:** w kopii tego repozytorium uruchom `python3 scripts/dolacz.py --proba ŚCIEŻKA`, a potem to samo bez `--proba`. Skrypt wymaga repozytorium Git, niczego nie nadpisuje i nie robi commitów.

Reguły ochrony gałęzi z `.github/rulesets` trzeba włączyć osobno w ustawieniach repozytorium na GitHubie.

## Co się dzieje samo

1. Na początku rozmowy hook `SessionStart` sprawdza, czy `AGENTS.md` ma jeszcze znacznik „projekt nieopisany”. Jeśli tak, każe Claude wykonać kroki z początku `AGENTS.md`. Codex czyta te kroki bezpośrednio z pliku.
2. Gdy Claude kończy odpowiedź, a pliki się zmieniły, hook `Stop` uruchamia `scripts/check.sh --szybko`. Nieudana kontrola wraca do Claude jeden raz. Po samych pytaniach nic się nie uruchamia.
3. Nowe worktree w Orce przygotowuje `orca.yaml`.

## Pliki

- `AGENTS.md`: jedyne miejsce na zasady projektu. `CLAUDE.md` tylko go dołącza.
- `.starter-pack/struktura.md`: kiedy dodać zasadę, skill, hook, subagenta lub MCP i gdzie. Gotowe wzory są w `.starter-pack/wzory/`; agent ich sam nie wczytuje.
- `scripts/testy.sh`: szybkie testy projektu.
- `scripts/check.sh`: pełna kontrola przed PR (wymaga Dockera i `gitleaks`).
- `.starter-pack/pliki.txt`: spis plików szablonu. Nowy plik szablonu trzeba do niego dopisać.
- [docs/zasady-starter-packa.md](docs/zasady-starter-packa.md): wnioski, z których powstał szablon.
