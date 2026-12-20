# Zasady Starter Packa

**Status:** ewoluuje w trakcie prac, baza do późniejszej ekstrakcji Starter Packa. Zasady należy dostosować do projektu; część to wnioski procesowe, a nie osobne pomiary.

1. **Preflight:** sprawdź porty, obrazy narzędzi i worktree przed startem.
2. **Konfiguracja jako SSOT:** zapisuj środowisko, ograniczenia i procedury odtwarzania w jednym aktualizowanym standardzie.
3. **Modele i uprawnienia:** dobieraj je do zadania, unikaj nadmiernych uprawnień i nie używaj Yolo.
4. **Kill-switch spike:** jeden minimalny ekran oraz pomiary startu, RAM i ergonomii poprzedzają pełny prototyp.
5. **Izolacja i dowód:** eksperymentuj w osobnym worktree, zapisuj wynik i zachowuj gałąź dowodową.
6. **Selektywne sprzątanie:** usuwaj tylko zidentyfikowane pozostałości; aktywne usługi i środowiska zachowuj.
7. **Cykl życia agentów i cache:** zamykaj długie sesje po fazie pracy; w krótkiej aktywnej pętli korzystaj z ciepłego kontekstu.
8. **Cienki orkiestrator na pętlę:** deleguj atomowo, odbieraj zwięzłe wyniki, zatrzymuj się przed decyzją właściciela i resetuj po zamknięciu Issue.
9. **Krótkie prompty oparte na faktach:** podawaj zweryfikowane ścieżki, ograniczenia i kryteria zamiast przenosić surowe logi.
10. **`NOT_RUN`:** nie zamieniaj braku sprawdzenia na `PASS`; zapisuj ograniczenia pomiaru.

## Warstwy kontroli agentów (agent control plane)

1. Topologia wykonania i izolacja: odróżniaj granicę UI od hosta wykonawczego.
2. Orkiestracja i kontrola ryzyka: uwzględniaj nadzór człowieka (HITL).
3. Ekonomia kontekstu i cykl sesji: uwzględniaj TTL cache i minimalne środowisko procesu.
4. Przepływ Git/PR i deterministyczna higiena zapisu.
5. Powierzchnia narzędzi: najpierw natywne skille i CLI (*Native Skills & CLI First*).
6. Routing sieciowy i lekka weryfikacja UI.

## Uniwersalne reguły audytu

* **Rozdział stanu narzędzia od stanu projektu:** w Gicie przechowuj reguły i kod; bazę stanu IDE weryfikuj wyłącznie read-only.
* **Kontrakt środowiska i audyt dryfu bezpieczeństwa (Runtime Config Drift Check):** zakazy w `AGENTS.md` weryfikuj względem rzeczywistych flag środowiska uruchomieniowego.
* **Spójność właściciela przestrzeni roboczej (Platform-Native Creation):** worktrees i sesje twórz natywnym CLI platformy albo jawnie konfiguruj adopcję zasobów zewnętrznych.
