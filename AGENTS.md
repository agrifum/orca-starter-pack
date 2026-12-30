# Zasady pracy

<!-- PROJEKT-NIEOPISANY -->
**Ten projekt nie ma jeszcze opisu.** Gdy zadanie zmienia pliki, uzupełnij ten plik: przed pierwszą zmianą, jeśli projekt ma już kod, albo przed końcem zadania, jeśli kod dopiero powstaje. Przy samych pytaniach niczego nie zapisuj.

1. Claude: uruchom `/init` narzędziem Skill. Inne narzędzia: przejrzyj projekt samodzielnie.
2. Wynik zapisz w sekcjach poniżej, nie w `CLAUDE.md`. Plik `CLAUDE.md` ma zawierać tylko `@AGENTS.md`.
3. Wpisz tylko to, czego nie widać od razu w kodzie i README: sprawdzone polecenia, decyzje, pułapki. Bez zgadywania i bez powtarzania README. Pustą sekcję usuń.
4. Wpisz polecenie testów do `scripts/testy.sh`. Jeśli README nadal opisuje Orca Starter Pack, zastąp je opisem projektu.
5. Usuń cały ten blok razem z oboma komentarzami HTML: pierwszym i ostatnim.
<!-- KONIEC-BLOKU -->

## Projekt

## Polecenia

## Pułapki

## Zasady wspólne

- Zmiany rób w osobnym worktree lub na osobnej gałęzi, chyba że zlecenie mówi inaczej.
- Przed zmianami uruchom `scripts/preflight.sh`, a przed zakończeniem zmian i przed PR `scripts/check.sh`.
- Nie zapisuj sekretów ani artefaktów w repozytorium.
- Niewykonane sprawdzenie oznacz `NOT_RUN`, nigdy `PASS`.
- Gdy ten sam błąd lub ta sama poprawka powtórzy się, dopisz krótką zasadę w „Pułapkach”.
