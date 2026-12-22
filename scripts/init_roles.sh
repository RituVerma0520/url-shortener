# Sourced by the official postgres entrypoint on an empty PGDATA only.
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv reader READ_PASSWORD
\getenv writer WRITE_PASSWORD
CREATE ROLE url_reader LOGIN PASSWORD :'reader';
CREATE ROLE url_writer LOGIN PASSWORD :'writer';
SQL
