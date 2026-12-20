## Cel i powiązane Issue

<!-- Opisz cel. Dla gałęzi impl/* użyj Closes #...; dla eksperymentu podaj powiązane Issue bez automatycznego zamykania. -->

## Zakres zmian

<!-- Wymień istotne zmiany i ograniczenia. -->

## Weryfikacja

### Proof of Work

<!-- Podaj faktyczne wyniki i dowody; niewykonane sprawdzenia oznacz NOT_RUN. -->

| Sprawdzenie | Wynik | Dowód / uwagi |
|---|---|---|
| `./scripts/preflight.sh` | NOT_RUN | PASS / WARN / NOT_RUN |
| `./scripts/check.sh`: `git diff --check` | NOT_RUN | PASS / FAIL / NOT_RUN |
| `./scripts/check.sh`: offline `lychee` | NOT_RUN | PASS / FAIL / NOT_RUN |
| `./scripts/check.sh`: `gitleaks dir --redact` | NOT_RUN | PASS / FAIL / NOT_RUN |
| Inne właściwe testy | NOT_RUN | |

- Zmienione pliki: <!-- jawna lista -->
- Zakres testów negatywnych: <!-- wymień albo NOT_RUN z powodem -->
- [ ] Potwierdzam brak poświadczeń i kluczy w diffie oraz logach.
- Powiąż PR z odpowiednim zadaniem według zasad projektu.

## Lista kontrolna ORCA v1.3

- [ ] Brak artefaktów środowisk, zależności i wyników budowania w commicie.
- [ ] Bez `sudo` i globalnych instalacji.
- [ ] Przed pierwszym kodem na `main` spełniono próg z sekcji 3.2 ORCA v1.3; dla zmian wyłącznie dokumentacyjnych oznaczyć jako nie dotyczy.
