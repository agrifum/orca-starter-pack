# Co gdzie dodać

Dodawaj element dopiero wtedy, gdy wystąpi jego powód. Skopiuj wzór z `.starter-pack/wzory/` w podane miejsce, wypełnij go i usuń komentarze. Wzorów nie zmieniaj.

| Powód | Element | Wzór i miejsce |
|---|---|---|
| Zasada, którą da się sprawdzić automatycznie i która nie może zawieść | wiersz w `AGENTS.md` oraz sprawdzenie w `scripts/testy.sh` | bez wzoru |
| Wspólna zasada, także dla części plików | wiersz w głównym `AGENTS.md`, w sekcji „Decyzje”; zakres podaj na początku, np. „W `test_*.py`: …” | bez wzoru |
| Dodatkowe wskazówki dla Claude przy pracy z wybranymi plikami | zasady ze ścieżkami | `zasada.md` → `.claude/rules/<temat>.md` |
| Ta sama procedura jest potrzebna kolejny raz | skill | `skill.md` → `.agents/skills/<nazwa>/SKILL.md`; utwórz `.claude/skills/` i dodaj dowiązanie `ln -s ../../.agents/skills/<nazwa> .claude/skills/<nazwa>` |
| Coś ma się dziać zawsze, bez proszenia | hook (wzór dla Claude) | `hook.sh` → `.claude/hooks/<nazwa>.sh`; wymaga Pythona 3, `chmod +x .claude/hooks/<nazwa>.sh` i wpisu w `.claude/settings.json` |
| Zadanie poboczne zaśmieca rozmowę wynikami | subagent (wzór dla Claude) | `subagent.md` → `.claude/agents/<nazwa>.md` |
| Agent nie widzi potrzebnych danych | serwer MCP, **tylko za zgodą właściciela** | `mcp.json` → `.mcp.json` |
| Worktree potrzebuje pliku pomijanego przez Git | lista plików, **przy sekretach tylko za zgodą właściciela** | `worktreeinclude` → `.worktreeinclude` |
| Worktree uruchamia usługę, którą trzeba zatrzymać przy archiwizacji | opcjonalny skrypt i hook Orca | `worktree-processes.py` → `scripts/worktree-processes.py`; `archive.yaml` → sekcja `scripts.archive` w `orca.yaml` |

Claude wczytuje zasady ze ścieżkami i instrukcje z podfolderów przy odczycie, zapisie lub edycji pasującego pliku narzędziem Read, Write lub Edit. Działa też prosty odczyt pojedynczego pliku, np. `cat`, ale nie edycja przez `sed -i`. Codex uruchomiony w głównym folderze nie wczytuje `AGENTS.md` z podfolderów. Ważne zasady trzymaj w głównym `AGENTS.md`.

Codex ma osobne [hooki](https://learn.chatgpt.com/docs/hooks) i [subagentów](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Opcjonalną usługę uruchom poleceniem `python3 scripts/worktree-processes.py start POLECENIE [ARG...]`. Skrypt obsługuje jeden proces pomocniczy na worktree.

Prywatne wyjątki jednej osoby: `CLAUDE.local.md` i `.claude/settings.local.json`. Git je pomija.

Nie twórz pustych plików na zapas. Zasady bez `paths` i opisy skilli mogą zajmować kontekst od początku rozmowy. Do nowych poleceń używaj skilli. Istniejące pliki `.claude/commands/` nadal działają.

Dokumentacja: [kiedy co dodać](https://code.claude.com/docs/en/features-overview), [pliki Claude](https://code.claude.com/docs/en/claude-directory), [skille Codexa](https://learn.chatgpt.com/docs/build-skills).
