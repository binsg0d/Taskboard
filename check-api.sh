#!/usr/bin/env bash
set -u

BASE="${1:-http://127.0.0.1:8000}"
RUN="$$"
PASSED=0
FAILED=0
JAR="$(mktemp)"
OTHER="$(mktemp)"
trap 'rm -f "$JAR" "$OTHER"' EXIT
EMAIL="check-$RUN@example.com"
OTHER_EMAIL="other-$RUN@example.com"
PASSWORD="haslo kontrolne check-api"
CSRF=""
OTHER_CSRF=""

check() {
  local expected="$1"
  local method="$2"
  local path="$3"
  local body="${4:-}"
  local jar="${AS:-$JAR}"
  local csrf="$CSRF"
  if [ "$jar" = "$OTHER" ]; then
    csrf="$OTHER_CSRF"
  fi
  if [ -n "${CSRF_OVERRIDE+x}" ]; then
    csrf="$CSRF_OVERRIDE"
  fi
  local args=(-s -o /dev/null -w "%{http_code}" -b "$jar" -c "$jar" -X "$method" "$BASE$path")
  if [ -n "$csrf" ] && [ "$method" != "GET" ] && [ "$method" != "HEAD" ]; then
    args+=(-H "X-CSRF-Token: $csrf")
  fi
  if [ -n "${ORIGIN_HEADER:-}" ]; then
    args+=(-H "Origin: $ORIGIN_HEADER")
  fi
  if [ -n "${FETCH_SITE_HEADER:-}" ]; then
    args+=(-H "Sec-Fetch-Site: $FETCH_SITE_HEADER")
  fi
  if [ -n "$body" ]; then
    args+=(-H "Content-Type: application/json" -d "$body")
  fi
  local actual
  actual=$(curl "${args[@]}")
  if [ "$actual" = "$expected" ]; then
    PASSED=$((PASSED + 1))
    echo "OK    $expected  $method $path"
  else
    FAILED=$((FAILED + 1))
    echo "BLAD  oczekiwano $expected, otrzymano $actual  $method $path $body"
  fi
}

created_id() {
  curl -s -D - -o /dev/null -b "$JAR" -X POST "$BASE$1" -H "Content-Type: application/json" -H "X-CSRF-Token: $CSRF" -d "$2" \
    | tr -d '\r' | awk -F/ 'tolower($0) ~ /^location:/ {print $NF}'
}

check 401 GET /tasks
check 401 GET /auth/me
ORIGIN_HEADER="http://127.0.0.1:9000" check 403 POST /auth/register "{\"name\": \"CSRF $RUN\", \"email\": \"csrf-$RUN@example.com\", \"password\": \"$PASSWORD\"}"
check 201 POST /auth/register "{\"name\": \"Kontrola $RUN\", \"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}"
check 409 POST /auth/register "{\"name\": \"Kontrola $RUN\", \"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}"
check 422 POST /auth/register "{\"name\": \"Kontrola $RUN\", \"email\": \"krotkie-$EMAIL\", \"password\": \"krotkie\"}"
check 422 POST /auth/register "{\"name\": \"Kontrola $RUN\", \"email\": \"to-nie-email\", \"password\": \"$PASSWORD\"}"
check 401 POST /auth/login "{\"email\": \"$EMAIL\", \"password\": \"inne haslo niz przy rejestracji\"}"
ORIGIN_HEADER="http://127.0.0.1:9000" check 403 POST /auth/login "{\"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}"
FETCH_SITE_HEADER="same-site" check 403 POST /auth/login "{\"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}"
check 200 POST /auth/login "{\"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}"
check 200 GET /auth/me
ME_JSON=$(curl -s -b "$JAR" "$BASE/auth/me")
ME=$(echo "$ME_JSON" | sed -E 's/.*"id":([0-9]+).*/\1/')
CSRF=$(echo "$ME_JSON" | sed -E 's/.*"csrf_token":"([^"]+)".*/\1/')

PROJECT=$(created_id /projects "{\"name\": \"Kontrola $RUN\"}")
TASK=$(created_id /tasks "{\"project_id\": $PROJECT, \"title\": \"Zadanie kontrolne\"}")

OTHER_ID=$(curl -s -X POST "$BASE/auth/register" -H "Content-Type: application/json" \
  -d "{\"name\": \"Inne konto $RUN\", \"email\": \"$OTHER_EMAIL\", \"password\": \"$PASSWORD\"}" \
  | sed -E 's/.*"id":([0-9]+).*/\1/')
AS="$OTHER" check 200 POST /auth/login "{\"email\": \"$OTHER_EMAIL\", \"password\": \"$PASSWORD\"}"
OTHER_ME_JSON=$(curl -s -b "$OTHER" "$BASE/auth/me")
OTHER_CSRF=$(echo "$OTHER_ME_JSON" | sed -E 's/.*"csrf_token":"([^"]+)".*/\1/')
echo "Projekt testowy: $PROJECT, zadanie testowe: $TASK, drugie konto: $OTHER_ID"
echo

check 200 GET /
check 200 GET /vendor/vue.esm-browser.js

check 200 GET /users
check 200 GET /users/1
check 404 GET /users/999

check 200 GET /projects
check 201 POST /projects "{\"name\": \"Drugi $RUN\"}"
check 409 POST /projects "{\"name\": \"Kontrola $RUN\"}"
check 422 POST /projects '{"name": "   "}'
check 200 GET "/projects/$PROJECT"
check 404 GET /projects/999
check 200 PATCH "/projects/$PROJECT" '{"description": "Projekt utworzony przez check-api.sh"}'
check 409 PATCH "/projects/$PROJECT" "{\"name\": \"Drugi $RUN\"}"
check 409 DELETE "/projects/$PROJECT"

check 200 GET /tasks
check 200 GET "/tasks?project_id=$PROJECT&status=open"
check 422 GET "/tasks?status=unknown"
check 422 GET "/tasks?limit=0"
check 200 GET "/tasks?limit=2&offset=2"
check 422 GET "/tasks?offset=-1"
check 201 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Drugie zadanie\"}"
check 400 POST /tasks '{"title": '
check 409 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Zadanie kontrolne\"}"
check 422 POST /tasks '{"title": "Bez projektu"}'
check 422 POST /tasks '{"project_id": 999, "title": "Nieistniejacy projekt"}'
check 422 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"   \"}"
check 422 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Pole id\", \"id\": 1}"
check 422 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Zly status\", \"status\": \"closed\"}"
check 422 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Zly uzytkownik\", \"assignee_id\": 999}"
check 200 GET "/tasks/$TASK"
check 404 GET /tasks/999
check 200 PATCH "/tasks/$TASK" "{\"status\": \"in_progress\", \"assignee_id\": $ME}"
check 200 PATCH "/tasks/$TASK" '{"assignee_id": null}'
check 409 PATCH "/tasks/$TASK" '{"title": "Drugie zadanie"}'
check 422 PATCH "/tasks/$TASK" '{"title": null}'
check 404 PATCH /tasks/999 '{"status": "done"}'

AS="$OTHER" check 403 GET "/projects/$PROJECT"
AS="$OTHER" check 403 PATCH "/projects/$PROJECT" '{"description": "Cudzy projekt"}'
AS="$OTHER" check 403 DELETE "/projects/$PROJECT"
AS="$OTHER" check 403 GET "/projects/$PROJECT/members"
AS="$OTHER" check 403 POST "/projects/$PROJECT/members" "{\"user_id\": $OTHER_ID}"
AS="$OTHER" check 403 GET "/tasks/$TASK"
AS="$OTHER" check 403 PATCH "/tasks/$TASK" '{"status": "done"}'
AS="$OTHER" check 403 DELETE "/tasks/$TASK"
AS="$OTHER" check 403 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Cudze zadanie\"}"
AS="$OTHER" check 404 GET /projects/999
check 422 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Nieczlonek\", \"assignee_id\": $OTHER_ID}"
check 422 PATCH "/tasks/$TASK" "{\"assignee_id\": $OTHER_ID}"

check 200 GET "/projects/$PROJECT/members"
check 201 POST "/projects/$PROJECT/members" "{\"user_id\": $OTHER_ID}"
check 409 POST "/projects/$PROJECT/members" "{\"user_id\": $OTHER_ID}"
check 422 POST "/projects/$PROJECT/members" '{"user_id": 999999}'
AS="$OTHER" check 200 GET "/projects/$PROJECT"
AS="$OTHER" check 200 GET "/tasks/$TASK"
AS="$OTHER" check 201 POST /tasks "{\"project_id\": $PROJECT, \"title\": \"Zadanie czlonka\"}"
check 200 PATCH "/tasks/$TASK" "{\"assignee_id\": $OTHER_ID}"
check 200 PATCH "/tasks/$TASK" '{"assignee_id": null}'
AS="$OTHER" check 403 PATCH "/projects/$PROJECT" '{"description": "Tylko wlasciciel"}'
AS="$OTHER" check 403 DELETE "/projects/$PROJECT/members/$OTHER_ID"
check 204 DELETE "/projects/$PROJECT/members/$OTHER_ID"
check 404 DELETE "/projects/$PROJECT/members/$OTHER_ID"
check 409 DELETE "/projects/$PROJECT/members/$ME"
AS="$OTHER" check 403 GET "/projects/$PROJECT"

check 204 DELETE "/tasks/$TASK"
check 404 DELETE "/tasks/$TASK"

CSRF_OVERRIDE="" check 403 POST /projects "{\"name\": \"Bez CSRF $RUN\"}"
CSRF_OVERRIDE="zly-token-csrf" check 403 POST /projects "{\"name\": \"Zly CSRF $RUN\"}"
CSRF_OVERRIDE="$OTHER_CSRF" check 403 POST /projects "{\"name\": \"Cudzy CSRF $RUN\"}"
ORIGIN_HEADER="http://127.0.0.1:9000" check 403 POST /auth/logout
CSRF_OVERRIDE="" check 403 POST /auth/logout
CSRF_OVERRIDE="zly-token-csrf" check 403 POST /auth/logout
CSRF_OVERRIDE="$OTHER_CSRF" check 403 POST /auth/logout
check 200 GET /auth/me

check 204 POST /auth/logout
CSRF=""
check 401 GET /auth/me
check 401 GET /projects

for _ in 1 2 3 4 5; do
  check 401 POST /auth/login "{\"email\": \"ratelimit-$RUN@example.com\", \"password\": \"zle haslo\"}"
done
check 429 POST /auth/login "{\"email\": \"ratelimit-$RUN@example.com\", \"password\": \"zle haslo\"}"

echo
echo "Zgodnych: $PASSED, niezgodnych: $FAILED"
[ "$FAILED" -eq 0 ]
