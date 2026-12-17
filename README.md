# TaskBoard

System zarzadzania projektami i zadaniami rozwijany na laboratoriach przedmiotu
Podstawy programowania aplikacji webowych.

## Uruchomienie

Baza danych PostgreSQL w kontenerze, jednorazowo:

```bash
docker run -d --name taskboard-db \
  -e POSTGRES_USER=taskboard \
  -e POSTGRES_PASSWORD=taskboard \
  -e POSTGRES_DB=taskboard \
  -p 127.0.0.1:5432:5432 \
  -v taskboard-pgdata:/var/lib/postgresql \
  postgres:18
```

Po ponownym uruchomieniu komputera wystarczy `docker start taskboard-db`.

Schemat bazy i dane startowe:

```bash
uv sync
uv run alembic upgrade head
uv run python -m app.seed
```

Aplikacja (API i frontend):

```bash
uv run fastapi dev app/main.py
```

Interfejs: http://127.0.0.1:8000/, dokumentacja API: http://127.0.0.1:8000/docs

FastAPI serwuje pliki z katalogu `frontend/` pod tym samym originem co API, dlatego
konfiguracja CORS nie jest potrzebna.

Konfiguracja: zmienne srodowiskowe z prefiksem `TASKBOARD_` albo plik `.env`
(wzor w `.env.example`). Bez konfiguracji obowiazuja wartosci domyslne.

| Zmienna | Domyslnie |
|---|---|
| `TASKBOARD_APP_TITLE` | `TaskBoard` |
| `TASKBOARD_DATABASE_URL` | `postgresql+psycopg://taskboard:taskboard@127.0.0.1:5432/taskboard` |
| `TASKBOARD_DATABASE_ECHO` | `false`, `true` wypisuje wysylane zapytania SQL |
| `TASKBOARD_SESSION_COOKIE_SECURE` | `true`, ustawia atrybut `Secure` cookie sesji |
| `TASKBOARD_SESSION_TTL_MINUTES` | `1440` (24h), czas waznosci sesji i cookie w minutach |

Kontrola kontraktu, przy uruchomionym API:

```bash
./check-api.sh
```

Konsola bazy danych:

```bash
docker exec -it taskboard-db psql -U taskboard
```

## Migracje

| Polecenie | Dzialanie |
|---|---|
| `uv run alembic upgrade head` | zastosowanie wszystkich migracji |
| `uv run alembic upgrade head --sql` | SQL migracji bez wykonywania |
| `uv run alembic current` | rewizja zastosowana w bazie |
| `uv run alembic history` | lista rewizji |
| `uv run alembic revision --autogenerate -m "opis"` | nowa migracja z roznicy miedzy modelami a baza |
| `uv run alembic downgrade -1` | cofniecie ostatniej migracji |

## Zasoby

Wszystkie endpointy `/projects`, `/tasks` oraz `/users` wymagaja aktywnej sesji
(cookie `taskboard_session`); bez zalogowania zwracaja `401 Unauthorized`.
Dostep do projektow i zadan jest ograniczony do czlonkow projektu (`403 Forbidden`
w przypadku braku uprawnien).

| Metoda | Sciezka | Sukces | Bledy |
|---|---|---|---|
| POST | `/auth/register` | 201 | 403, 409, 422 |
| POST | `/auth/login` | 200 | 401, 403, 422, 429 |
| GET | `/auth/me` | 200 | 401 |
| POST | `/auth/logout` | 204 | 403 |
| POST | `/auth/logout-all` | 204 | 401, 403 |
| GET | `/projects` | 200 | 401 |
| POST | `/projects` | 201 | 401, 403, 409, 422 |
| GET | `/projects/{project_id}` | 200 | 401, 403, 404 |
| PATCH | `/projects/{project_id}` | 200 | 401, 403, 404, 409, 422 |
| DELETE | `/projects/{project_id}` | 204 | 401, 403, 404, 409 |
| GET | `/projects/{project_id}/members` | 200 | 401, 403, 404 |
| POST | `/projects/{project_id}/members` | 201 | 401, 403, 404, 409, 422 |
| DELETE | `/projects/{project_id}/members/{user_id}` | 204 | 401, 403, 404, 409 |
| GET | `/users` | 200 | 401 |
| GET | `/users/{user_id}` | 200 | 401, 404 |
| GET | `/tasks` | 200 | 401, 422 |
| POST | `/tasks` | 201 | 400, 401, 403, 409, 422 |
| GET | `/tasks/{task_id}` | 200 | 401, 403, 404 |
| PATCH | `/tasks/{task_id}` | 200 | 400, 401, 403, 404, 409, 422 |
| DELETE | `/tasks/{task_id}` | 204 | 401, 403, 404 |

Parametry `GET /tasks`: `status`, `project_id`, `assignee_id`, `limit` (1-100, domyslnie 20),
`offset` (od 0, domyslnie 0). Zadania sa zwracane w kolejnosci `id`. Pole `total` i naglowek
`X-Total-Count` podaja liczbe wszystkich zadan spelniajacych filtry.

Pomocnicze: `GET /health`, dokumentacja `GET /docs`. Pozostale sciezki `GET` obsluguje
`StaticFiles`: `GET /` zwraca `frontend/index.html`, nieznany plik konczy sie 404.

### Decyzje projektowe

- Zadanie nalezy do projektu. Relacje wyraza filtr `GET /tasks?project_id=1`, a nie zagniezdzenie `/projects/1/tasks`.
- Zadanie zmieniamy przez PATCH. PUT zostal usuniety.
- Konta zaklada sie przez `POST /auth/register` (haslo 15-128 znakow hashowane Argon2id z losowa sola). Przy logowaniu przestarzale hashe (np. sprzed podniesienia `time_cost=4`) sa automatycznie przeliczane. Uzytkownicy startowi z `app.seed` nie maja hasla i nie moga sie zalogowac.
- Limit prob logowania: po 5 nieudanych probach dla tego samego adresu e-mail w ciagu 15 minut `POST /auth/login` zwraca `429 Too Many Requests` z naglowkiem `Retry-After` (stan w pamieci serwera; poprawne logowanie zeruje licznik).
- Sesje sa przechowywane w tabeli `sessions` (256-bitowy losowy token jako klucz glowny, czas wygasniecia `expires_at` ustawiany wg `TASKBOARD_SESSION_TTL_MINUTES`, oraz niezalezny `csrf_token`). Przegladarka otrzymuje token sesji w cookie `taskboard_session` (`HttpOnly`, `Secure`, `SameSite=Lax`, `Max-Age`).
- Ochrona CSRF (synchronizer token + weryfikacja pochodzenia): endpointy `POST /auth/login` i `GET /auth/me` zwracaja `AuthUserOut` z polem `csrf_token`, ktore frontend przechowuje w pamieci (nigdy w URL ani w logach) i dolacza w naglowku `X-CSRF-Token` do wszystkich zadan zmieniajacych stan (w tym `POST /auth/logout` i `POST /auth/logout-all`). Dodatkowo middleware sprawdza naglowki `Sec-Fetch-Site`, `Origin` i `Referer` dla metod zmieniajacych stan (chroniac rowniez operacje przed zalogowaniem, jak `/auth/login` i `/auth/register`, przed formularzami z innych portow/originow; klienci CLI typu `curl` bez tych naglowkow nadal wymagaja poprawnego `X-CSRF-Token` przy aktywnej sesji).
- Endpointy danych wymagaja zalogowania poprzez zaleznosc `get_current_user` i walidacji tokenu CSRF poprzez `require_csrf` na poziomie routerow.
- Autoryzacja na poziomie projektow (`app/access.py`): tworca projektu otrzymuje role `owner` w tabeli `project_members`, pozostali dodawani uzytkownicy role `member`. `GET /projects` i `GET /tasks` zwracaja wylacznie zasoby projektow, do ktorych uzytkownik nalezy. Odczyt projektu, lista czlonkow i praca na zadaniach wymagaja czlonkostwa (`require_member`), natomiast zmiana/usuniecie projektu oraz dodawanie/usuwanie czlonkow wymagaja roli wlasciciela (`require_owner`, wlasciciela nie mozna usunac: `409`).
- Dla nieistniejacego obiektu serwer zwraca `404` przed sprawdzeniem uprawnien (`403` tylko dla istniejacych obiektow bez dostepu).
- Tytul zadania jest unikalny w obrebie projektu. Pilnuje tego serwis (409) i ograniczenie `UNIQUE` w bazie.
- Projektu z zadaniami nie mozna usunac (409). Klucz obcy w bazie rowniez na to nie pozwala.
- Odwolanie w ciele zadania lub czlonka do nieistniejacego projektu lub uzytkownika (albo przypisanie zadania do uzytkownika niebedacego czlonkiem tego projektu) to 422, a nie 404.
- Wszystkie bledy maja format Problem Details (RFC 9457).
- Transakcja konczy sie `session.commit()` w metodzie serwisu, przed zbudowaniem odpowiedzi.
- Naglowek `Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-eval'` ogranicza ladowanie zasobow do biezacego originu (z `'unsafe-eval'` wymaganym przez kompilator szablonow Vue bez build stepu).

## Struktura backendu

| Modul | Odpowiedzialnosc | Zalezy od |
|---|---|---|
| `app/main.py` | utworzenie aplikacji, rejestracja routerow i handlerow, ochrona routerow (`require_csrf`), naglowki CSP i weryfikacja `Origin`, pliki frontendu | wszystkich |
| `app/routers/` | HTTP: sciezki, statusy, naglowki, cookie sesji (`auth.py`) | `dependencies`, `schemas`, `security`, `config` |
| `app/schemas.py` | kontrakt danych wejscia i wyjscia (`UserRegister`, `LoginRequest`, `AuthUserOut`, `MemberAdd`, `MemberOut`) | Pydantic |
| `app/services.py` | reguly domeny, zapytania, granice transakcji, `AuthService` (z limitem prob logowania), autoryzacja w `ProjectService` i `TaskService` | `access`, `models`, `schemas`, `errors`, `security` |
| `app/access.py` | role w projekcie (`owner`, `member`), `require_member`, `require_owner`, `member_project_ids` | `models`, `errors` |
| `app/security.py` | hashowanie, weryfikacja i rehash Argon2id (`time_cost=4`), tokeny sesji i CSRF | `argon2-cffi`, `secrets` |
| `app/models.py` | tabele bazy jako klasy SQLAlchemy (`User.password_hash`, `UserSession.csrf_token`, `ProjectMember`) | SQLAlchemy |
| `app/db.py` | engine, sesja na czas zadania | `config` |
| `app/dependencies.py` | dostarczanie sesji, `get_current_session`, `get_current_user`, `require_csrf`, `verify_request_origin` oraz serwisow z biezacym uzytkownikiem | `db`, `services`, `security`, `errors` |
| `app/errors.py` | wyjatki domenowe (`UnauthorizedError`, `ForbiddenError`, `TooManyRequestsError`), Problem Details | `schemas` |
| `app/config.py` | konfiguracja ze zmiennych `TASKBOARD_*` | pydantic-settings |
| `app/seed.py` | dane startowe (w tym czlonkostwa projektow), uruchamiane recznie | `db`, `models` |
| `migrations/` | historia schematu bazy (Alembic) | `db`, `models` |

Nic nie importuje `app.main`. Serwisy nie importuja FastAPI.

## Frontend

Vue 3 bez build stepu i bez npm. Plik `frontend/vendor/vue.esm-browser.js` (Vue 3.5.46,
wariant z kompilatorem szablonow) jest czescia repozytorium i jest importowany wprost
sciezka do pliku, jak kazdy inny modul ES.

| Plik | Odpowiedzialnosc |
|---|---|
| `frontend/js/main.js` | utworzenie aplikacji Vue |
| `frontend/js/api.js` | komunikacja z API (`createProject`, `fetchCurrentUser`, `register`, `login`, `logout`, `logoutAll`), token CSRF w naglowku `X-CSRF-Token`, opis bledow |
| `frontend/js/LoginForm.js` | formularz logowania i rejestracji |
| `frontend/js/App.js` | stan aplikacji i sesji uzytkownika, tworzenie projektu, komunikat o braku projektow, wylogowanie, obsluga 401 |
| `frontend/js/TaskItem.js` | jedno zadanie (bezpieczna interpolacja `{{ task.title }}`), zdarzenia `status-change` i `remove` |

`TaskItem` dostaje zadanie przez props i zglasza zdarzenia. Nie wysyla zapytan do API.

## Stan projektu

Po laboratorium 9 (z zadaniami dodatkowymi): czlonkostwo w projektach (`project_members`
z rolami `owner` i `member`), autoryzacja dostepu do projektow, zadan i zarzadzania
zespolem (403/404), formularz zakladania nowego projektu w interfejsie Vue, naglowek
`Content-Security-Policy`, ochrona CSRF (synchronizer token `X-CSRF-Token` + weryfikacja
`Origin`/`Sec-Fetch-Site`), limit nieudanych prob logowania (429 + `Retry-After`) oraz
ograniczenie przypisania zadania wylacznie do czlonkow projektu (422).
