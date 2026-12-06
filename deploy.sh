#!/usr/bin/env bash
# Build and start the whole stack, then migrate and check that everything answers.
#
#   ./deploy.sh            build, start, migrate, wait until ready
#   ./deploy.sh --reset    also wipe volumes first (DELETES the database and Keycloak accounts)
#   ./deploy.sh --test     run the backend test suite after migrating
#
# Uses docker-compose.yml, which is the development stack (runserver, Vite, start-dev Keycloak).
set -euo pipefail
cd "$(dirname "$0")"

RESET=0 TEST=0
for arg in "$@"; do
  case "$arg" in
    --reset) RESET=1 ;;
    --test) TEST=1 ;;
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

command -v docker >/dev/null || { echo "docker is not installed or not on PATH." >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "'docker compose' (v2) is required." >&2; exit 1; }

if [ ! -f .env ]; then
  say "No .env found, copying .env.example"
  cp .env.example .env
fi

if [ "$RESET" = 1 ]; then
  read -r -p "This deletes the database and all Keycloak accounts. Type 'reset' to continue: " ans
  [ "$ans" = "reset" ] || { echo "Cancelled."; exit 1; }
  say "Removing containers and volumes"
  docker compose down -v --remove-orphans
fi

say "Building and starting containers"
docker compose up -d --build

say "Applying database migrations"
docker compose run --rm backend python manage.py migrate --noinput

say "Checking for model changes without a migration"
docker compose run --rm backend python manage.py makemigrations --check --dry-run

# wait_for NAME URL [SECONDS]: poll until URL answers with a non-error status
wait_for() {
  local name=$1 url=$2 tries=${3:-90} i
  printf 'Waiting for %s ' "$name"
  for ((i = 0; i < tries; i++)); do
    if curl -fsS -o /dev/null "$url" 2>/dev/null; then echo "ok"; return 0; fi
    printf '.'; sleep 2
  done
  echo " timed out"
  echo "Check logs with: docker compose logs $name" >&2
  return 1
}

say "Waiting for services"
wait_for keycloak "http://localhost:8080/realms/lms"
wait_for backend "http://localhost:8000/api/catalog/stats/"
wait_for frontend "http://localhost:5173/" 150

if [ "$TEST" = 1 ]; then
  say "Running backend tests"
  docker compose run --rm backend pytest -q
fi

say "Ready"
cat <<'EOF'
  App            http://localhost:5173
  API            http://localhost:8000/api/
  Keycloak       http://localhost:8080        (admin / admin)
  Mailpit inbox  http://localhost:8025

  Librarian      admin.librarian@lms.local / librarian
  Logs           docker compose logs -f backend worker beat
  Stop           docker compose down
EOF
