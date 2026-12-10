# Stan po laboratorium 7

Referencyjny stan projektu TaskBoard po zakończeniu części głównej laboratorium 7. Zadania z sekcji „Dla chętnych” nie są tu uwzględnione.

Ten katalog jest jednocześnie katalogiem `starter/` laboratorium 8.

## Co zmieniło się względem laboratorium 6

| Element | Zmiana |
|---|---|
| `app/main.py` | `StaticFiles` zamontowany pod `/` na końcu pliku, usunięte `CORSMiddleware` i `GET /` |
| `app/config.py`, `.env.example` | usunięte `cors_origins` |
| `frontend/vendor/vue.esm-browser.js` | Vue 3.5.46, importowany ścieżką do pliku |
| `frontend/index.html` | `<body>` zawiera tylko `<div id="app">` |
| `frontend/js/api.js` | ścieżki względne, `describeError`, `fetchProjects`, `updateTask`, uproszczone `fetchTasks(projectId)` |
| `frontend/js/main.js` | `createApp(App).mount("#app")` |
| `frontend/js/App.js` | stan aplikacji, szablon, wszystkie zapytania do API (138 linii) |
| `frontend/js/TaskItem.js` | komponent jednego zadania: props `task`, zdarzenia `status-change` i `remove` (18 linii) |
| `frontend/js/ui.js` | usunięty |
| `frontend/styles.css` | bez zmian |
| `check-api.sh` | `GET /` i `GET /vendor/vue.esm-browser.js` |

`pyproject.toml` i `uv.lock` bez zmian: `StaticFiles` jest częścią Starlette.

## Plik Vue

`frontend/vendor/vue.esm-browser.js` to plik `dist/vue.esm-browser.js` z pakietu `vue@3.5.46`, bez zmian.

```text
SHA-256: 14515b8651dc1b89d82c256c02532163751cf47b2acfb1ac1b1d888a6de2e0fe
rozmiar: 578 925 bajtów
```

Suma jest identyczna dla pliku z tarballa rejestru npm, z unpkg i z jsDelivr. W grudniu 2026 najnowszą stabilną wersją jest 3.5.46, gałąź 3.6 ma wyłącznie wydania kandydujące.

## Zweryfikowane zachowanie

Środowisko: osobny kontener `postgres:18` na porcie 5442, migracja i seed z laboratorium 6, serwer `uvicorn`. Testy interfejsu w Chrome 158 przez Playwright.

| Sprawdzenie | Wynik |
|---|---|
| `check-api.sh` | 38 zgodnych, 0 niezgodnych |
| start strony | `GET /projects`, `GET /tasks?project_id=1`, trzy zadania, „Zadań w projekcie: 3” |
| zmiana projektu | `GET /tasks?project_id=2`, jedno zadanie |
| dodanie zadania z priorytetem `high` | `POST /tasks` 201, pole tytułu puste, priorytet zachowany |
| duplikat tytułu, same spacje | komunikaty z kodem 409 i 422, tytuł zostaje w polu |
| zmiana statusu | `PATCH /tasks/{id}`, klasa `task-done`, komunikat błędu znika po udanym pobraniu listy |
| usunięcie wszystkich zadań projektu | `DELETE` i `GET` po każdym, komunikat „Brak zadań w tym projekcie.”, licznik 0 |
| konsola | informacja o wersji deweloperskiej Vue, 404 dla `favicon.ico`, odpowiedzi 409/422 z celowych prób. Brak `[Vue warn]` |

Instrukcja sprawdzona krok po kroku: bloki kodu z `instructions.md` zastosowane kolejno do kopii `starter/` dają stan zgodny z tym katalogiem, z dokładnością do kolejności deklaracji w `App.js` i `api.js`. Każdy stan pośredni (po krokach 1-6) uruchomiono w przeglądarce bez ostrzeżeń Vue.

Komunikaty z „Typowych problemów”, sprawdzone w Chrome 158:

| Sytuacja | Komunikat |
|---|---|
| `import ... from "vue"` | `Failed to resolve module specifier "vue". Relative references must start with either "/", "./", or "../".` |
| ścieżka `./vendor/...` w `main.js` | tylko 404 dla pliku w konsoli i w Network |
| brak `components: { TaskItem }` | `[Vue warn]: Failed to resolve component: TaskItem` |
| wariant `vue.runtime.esm-browser.js` | `Component provided template option but runtime compilation is not supported in this build of Vue` |
| `.env` z `TASKBOARD_CORS_ORIGINS` | `Extra inputs are not permitted` przy imporcie `app.config` |
| `app.mount("/", ...)` przed `include_router` | `GET /tasks` zwraca 404 `application/problem+json` |

Zadania „Dla chętnych”, rozwiązane na kopiach katalogu:

| Zadanie | Wynik |
|---|---|
| 1. filtr statusu | `GET /tasks?project_id=1&status=done`, filtr zachowany po zmianie projektu, komunikat „Brak zadań o statusie done.” |
| 2. `PaginationBar` | 15 zadań: „Strona 1 z 3”, `limit=5&offset=0`, przyciski blokowane na końcach, zmiana projektu wraca do strony 1 |
| 3. nowy projekt | projekt wybrany po utworzeniu, pusta lista, duplikat nazwy: 409 |
| 4. Vite 8.4.1, `@vitejs/plugin-vue`, Node.js 24 | lista i `PATCH` przez `proxy`, zmiana w `TaskItem.vue` widoczna bez przeładowania strony i bez utraty wybranego projektu. `npx vite build`: jeden plik JS 185 kB (68 kB gzip) z hashem w nazwie |
| 5. opóźnienie 2 s dla `project_id == 1` | bez poprawki: wybrany `Praca dyplomowa`, lista z 3 zadaniami projektu `TaskBoard`. Z licznikiem `lastRequest`: 1 zadanie |

`ruff check --select E,F,I --line-length 130 app` bez uwag.

## Wersje użyte przy weryfikacji

| Komponent | Wersja |
|---|---|
| Python | 3.14.10 |
| FastAPI | 0.141.1 |
| Starlette | 1.6.0 |
| Pydantic | 2.13.5 |
| SQLAlchemy | 2.1.9 |
| PostgreSQL (obraz `postgres:18`) | 18.7 |
| Vue | 3.5.46 |
| Vite (zadanie dla chętnych) | 8.4.1 |
| Chrome | 158 |

## Uwagi dla prowadzącego

**Wersja deweloperska Vue.** Ostrzeżenia `[Vue warn]` są na laboratorium głównym narzędziem diagnostycznym. Plik produkcyjny (`vue.esm-browser.prod.js`, około 179 kB zamiast 579 kB) można podmienić przy wdrożeniu (zajęcia 12-13), zmieniając ścieżkę importu w `main.js` i `App.js`.

**Import bez import map.** Ścieżka do pliku Vue jest zapisana w dwóch modułach. Przy większej liczbie modułów albo bibliotek zależnych od Vue (np. router) potrzebna byłaby import map z wpisem `"vue"`.

**Jedno pole `error`.** Błąd formularza i błąd pobierania listy trafiają do tego samego komunikatu. Udane pobranie listy go czyści. Rozdzielenie błędów formularza i listy to naturalne rozszerzenie, nie jest potrzebne na zajęciach.

**Brak `Cache-Control` dla plików statycznych.** Przeglądarka może przez chwilę używać kopii z cache. Na zajęciach wystarczy „Disable cache”. Mechanizm wraca na wykładzie 10.

**`GET /` zwraca HTML.** Endpoint `Hello Web` z laboratorium 1 został usunięty. `GET /health` pozostaje i wróci jako health check na zajęciach 12 i 13.
