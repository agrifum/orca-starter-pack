# Co gdzie dodać

Dodawaj element dopiero wtedy, gdy wystąpi jego powód. Skopiuj wzór z `.starter-pack/wzory/` w podane miejsce, wypełnij go i usuń komentarze. Wzorów nie zmieniaj. Wybierz pierwszy pasujący wiersz.

| Powód | Element | Wzór i miejsce |
|---|---|---|
| Zasada dotyczy całego projektu | wiersz w `AGENTS.md` | bez wzoru |
| Zasada dotyczy jednego folderu | `AGENTS.md` w tym folderze, a obok `CLAUDE.md` z treścią `@AGENTS.md` | bez wzoru |
| Zasada dotyczy typu plików z różnych folderów | zasada ze ścieżkami (czyta ją tylko Claude) | `zasada.md` → `.claude/rules/<temat>.md` |
| Ta sama procedura jest potrzebna kolejny raz | skill | `skill.md` → `.agents/skills/<nazwa>/SKILL.md` oraz dowiązanie dla Claude: `ln -s ../../.agents/skills/<nazwa> .claude/skills/<nazwa>` |
| Coś ma się dziać zawsze, bez proszenia | hook (tylko Claude) | `hook.sh` → `.claude/hooks/<nazwa>.sh` oraz wpis w `.claude/settings.json` |
| Zadanie poboczne zaśmieca rozmowę wynikami | subagent (tylko Claude) | `subagent.md` → `.claude/agents/<nazwa>.md` |
| Agent nie widzi potrzebnych danych | serwer MCP, **tylko za zgodą właściciela** | `mcp.json` → `.mcp.json` |
| Worktree potrzebuje pliku pomijanego przez Git | lista plików, **przy sekretach tylko za zgodą właściciela** | `worktreeinclude` → `.worktreeinclude` |

Prywatne wyjątki jednej osoby: `CLAUDE.local.md` i `.claude/settings.local.json`. Git je pomija.

Nie twórz pustych plików na zapas: zasady bez `paths` i opisy skilli zajmują kontekst w każdej rozmowie. Folder `.claude/commands/` zastąpiły skille.

Dokumentacja: [kiedy co dodać](https://code.claude.com/docs/en/features-overview), [pliki Claude](https://code.claude.com/docs/en/claude-directory), [skille Codexa](https://learn.chatgpt.com/docs/build-skills).
