#!/usr/bin/env sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compose_file=${COMPOSE_FILE:-"$script_dir/compose.harbor.yml"}
env_file=${ENV_FILE:-"$script_dir/.env"}

if [ ! -f "$env_file" ]; then
  echo "missing $env_file; copy .env.example and set secrets" >&2
  exit 1
fi

compose() {
  if docker compose version >/dev/null 2>&1; then
    docker compose --env-file "$env_file" -f "$compose_file" "$@"
  else
    docker-compose --env-file "$env_file" -f "$compose_file" "$@"
  fi
}

mkdir -p "$script_dir/runtime"/{db,binlog,backups,alerts,logrotate,logs/web,logs/laravel}
compose config >/dev/null
compose pull
compose up -d db
echo "waiting for database health"
i=0
while [ "$i" -lt 60 ]; do
  if compose ps --status running db | grep -q db; then break; fi
  i=$((i + 1)); sleep 2
done
if [ "$i" -ge 60 ]; then
  compose ps
  exit 1
fi

# Replace this command if the application uses a different migration mechanism.
compose run --rm app php artisan migrate --force
compose up -d
compose ps
