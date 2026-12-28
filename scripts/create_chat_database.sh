#!/usr/bin/env bash
# Create the database for the chat history in the metadata Postgres of e2e-data-platform, with a user
# that owns nothing else, and write its address to agent/.env. Running it again changes nothing.
#
#   scripts/create_chat_database.sh [container]      default: edp-postgres-meta-1
set -euo pipefail
cd "$(dirname "$0")/.."

container=${1:-edp-postgres-meta-1}
settings=agent/.env

if grep -q '^CHAT_DATABASE_URL=.' "$settings" 2>/dev/null; then
  echo "$settings already has CHAT_DATABASE_URL."
  exit 0
fi

admin=$(docker exec "$container" printenv POSTGRES_USER)
address=$(docker port "$container" 5432/tcp | head -n 1)
password=$(openssl rand -hex 24)

# The password goes in through stdin, so that it does not show in the list of processes.
docker exec -i "$container" psql -q -v ON_ERROR_STOP=1 -U "$admin" -d postgres <<SQL
SELECT 'CREATE ROLE analytics_agent' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'analytics_agent') \gexec
ALTER ROLE analytics_agent LOGIN PASSWORD '$password';
SELECT 'CREATE DATABASE analytics_agent OWNER analytics_agent' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'analytics_agent') \gexec
REVOKE ALL ON DATABASE analytics_agent FROM PUBLIC;
SQL

umask 077
if [[ ! -f "$settings" ]]; then
  printf 'OPENAI_API_KEY=\n' > "$settings"
fi
printf 'CHAT_DATABASE_URL=postgresql://analytics_agent:%s@%s/analytics_agent\n' "$password" "$address" >> "$settings"
echo "Created the database analytics_agent, and wrote its address to $settings."
