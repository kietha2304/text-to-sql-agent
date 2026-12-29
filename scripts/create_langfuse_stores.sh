#!/usr/bin/env bash
# Prepare e2e-data-platform for Langfuse: a database in its metadata Postgres, a database in its
# ClickHouse and a bucket in its RustFS, each with a user that can reach nothing else. The passwords
# go to infra/deploy/langfuse/.env, and what the agent needs to send traces to agent/.env.
# Running it again keeps the passwords and all traces, and repairs what is missing.
#
#   scripts/create_langfuse_stores.sh
set -euo pipefail
cd "$(dirname "$0")/.."

postgres=${POSTGRES_CONTAINER:-edp-postgres-meta-1}
clickhouse=${CLICKHOUSE_CONTAINER:-edp-clickhouse-1}
rustfs=${RUSTFS_CONTAINER:-edp-rustfs-1}
settings=infra/deploy/langfuse/.env
agent_settings=agent/.env

umask 077
if [[ ! -f "$settings" ]]; then
  # Only letters and digits: some of these become part of an address.
  secret() { openssl rand -hex "$1"; }
  cat > "$settings" <<ENV
# Written by scripts/create_langfuse_stores.sh. ENCRYPTION_KEY and SALT must stay the same.
LOGIN_EMAIL=admin@example.com
LOGIN_PASSWORD=$(secret 12)
LANGFUSE_PUBLIC_KEY=pk-lf-$(secret 16)
LANGFUSE_SECRET_KEY=sk-lf-$(secret 24)
POSTGRES_PASSWORD=$(secret 24)
CLICKHOUSE_PASSWORD=$(secret 24)
S3_SECRET_KEY=$(secret 20)
REDIS_PASSWORD=$(secret 24)
SALT=$(secret 24)
ENCRYPTION_KEY=$(secret 32)
NEXTAUTH_SECRET=$(secret 32)
ENV
fi
# shellcheck disable=SC1090
source "$settings"

# Passwords go in through stdin, so that they do not show in the list of processes.
admin=$(docker exec "$postgres" printenv POSTGRES_USER)
docker exec -i "$postgres" psql -q -v ON_ERROR_STOP=1 -U "$admin" -d postgres <<SQL
SELECT 'CREATE ROLE langfuse' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'langfuse') \gexec
ALTER ROLE langfuse LOGIN PASSWORD '$POSTGRES_PASSWORD';
SELECT 'CREATE DATABASE langfuse OWNER langfuse' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'langfuse') \gexec
REVOKE ALL ON DATABASE langfuse FROM PUBLIC;
SQL
echo "Postgres: database langfuse"

# The memory limit is for one query. The server also answers the insights app and the agent.
# Langfuse reads the sizes of its own tables in system.parts, which shows it no others.
docker exec -i "$clickhouse" clickhouse-client --multiquery <<SQL
CREATE DATABASE IF NOT EXISTS langfuse COMMENT 'Traces of the text-to-sql agent, written by Langfuse';
CREATE USER IF NOT EXISTS langfuse;
ALTER USER langfuse IDENTIFIED WITH sha256_password BY '$CLICKHOUSE_PASSWORD' DEFAULT DATABASE langfuse
  SETTINGS max_memory_usage = 1000000000;
GRANT ALL ON langfuse.* TO langfuse;
GRANT SELECT ON system.parts TO langfuse;
SQL
echo "ClickHouse: database langfuse"

docker exec -i "$rustfs" sh -s <<SH
set -eu
export HOME=\$(mktemp -d)
trap 'rm -rf "\$HOME"' EXIT
rc alias set admin http://127.0.0.1:9000 "\$RUSTFS_ACCESS_KEY" "\$RUSTFS_SECRET_KEY" >/dev/null
rc bucket list admin | grep -qw langfuse || rc bucket create admin/langfuse >/dev/null
cat > "\$HOME/policy.json" <<'JSON'
{"Version": "2012-10-17", "Statement": [
  {"Effect": "Allow", "Resource": ["arn:aws:s3:::langfuse"],
   "Action": ["s3:ListBucket", "s3:GetBucketLocation", "s3:ListBucketMultipartUploads"]},
  {"Effect": "Allow", "Resource": ["arn:aws:s3:::langfuse/*"],
   "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"]}
]}
JSON
rc admin policy create admin langfuse "\$HOME/policy.json" >/dev/null
rc admin user add admin langfuse '$S3_SECRET_KEY' >/dev/null
rc admin policy attach admin langfuse --user langfuse >/dev/null
rc alias set own http://127.0.0.1:9000 langfuse '$S3_SECRET_KEY' >/dev/null
rc bucket list own/langfuse >/dev/null 2>&1 || rc object list own/langfuse >/dev/null
SH
echo "RustFS: bucket langfuse"

if ! grep -q '^LANGFUSE_SECRET_KEY=.' "$agent_settings" 2>/dev/null; then
  # The last line of a file edited by hand may not have ended.
  if [[ -n "$(tail -c 1 "$agent_settings" 2>/dev/null)" ]]; then echo >> "$agent_settings"; fi
  cat >> "$agent_settings" <<ENV
LANGFUSE_BASE_URL=http://localhost:3000
LANGFUSE_PUBLIC_KEY=$LANGFUSE_PUBLIC_KEY
LANGFUSE_SECRET_KEY=$LANGFUSE_SECRET_KEY
ENV
  echo "The agent's keys are in $agent_settings."
fi
echo "The login for http://localhost:3000 is in $settings."
