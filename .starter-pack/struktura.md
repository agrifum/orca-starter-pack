# Co gdzie dodać

Dodawaj element dopiero wtedy, gdy wystąpi jego powód. Skopiuj wzór z `.starter-pack/wzory/` w podane miejsce, wypełnij go i usuń komentarze. Wzorów nie zmieniaj. Wybierz pierwszy pasujący wiersz.

| Powód | Element | Wzór i miejsce |
|---|---|---|
| Zasada, także tylko dla części plików | wiersz w `AGENTS.md`, w sekcji „Decyzje” (dodaj ją, jeśli jej nie ma); zakres podaj na początku, np. „W `test_*.py`: …” | bez wzoru |
| Zasada, którą da się sprawdzić automatycznie i która nie może zawieść | wiersz w `AGENTS.md` oraz sprawdzenie w `scripts/testy.sh` | bez wzoru |
| Ponad 10 zasad dla jednego typu plików | zasady ze ścieżkami (czyta je tylko Claude i nie zawsze, patrz niżej) | `zasada.md` → `.claude/rules/<temat>.md` |
| Ta sama procedura jest potrzebna kolejny raz | skill | `skill.md` → `.agents/skills/<nazwa>/SKILL.md` oraz dowiązanie dla Claude: `ln -s ../../.agents/skills/<nazwa> .claude/skills/<nazwa>` |
| Coś ma się dziać zawsze, bez proszenia | hook (tylko Claude) | `hook.sh` → `.claude/hooks/<nazwa>.sh` oraz wpis w `.claude/settings.json` |
| Zadanie poboczne zaśmieca rozmowę wynikami | subagent (tylko Claude) | `subagent.md` → `.claude/agents/<nazwa>.md` |
| Agent nie widzi potrzebnych danych | serwer MCP, **tylko za zgodą właściciela** | `mcp.json` → `.mcp.json` |
| Worktree potrzebuje pliku pomijanego przez Git | lista plików, **przy sekretach tylko za zgodą właściciela** | `worktreeinclude` → `.worktreeinclude` |

Zasady z `.claude/rules/` i `CLAUDE.md` w podfolderach wczytują się dopiero, gdy Claude otworzy pasujący plik narzędziem Read lub prostym `cat`. Przy złożonych poleceniach powłoki się nie wczytują. Codex uruchomiony w głównym folderze nie czyta `AGENTS.md` z podfolderów. Ważne zasady trzymaj więc w głównym `AGENTS.md`.

Prywatne wyjątki jednej osoby: `CLAUDE.local.md` i `.claude/settings.local.json`. Git je pomija.

Nie twórz pustych plików na zapas: zasady bez `paths` i opisy skilli zajmują kontekst w każdej rozmowie. Folder `.claude/commands/` zastąpiły skille.

Dokumentacja: [kiedy co dodać](https://code.claude.com/docs/en/features-overview), [pliki Claude](https://code.claude.com/docs/en/claude-directory), [skille Codexa](https://learn.chatgpt.com/docs/build-skills).
