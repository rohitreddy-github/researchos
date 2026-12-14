# Deployment

## Settings

All settings are in `.env`; [.env.example](../.env.example) explains them. Before anyone else
can reach the server, set these:

```ini
ENVIRONMENT=production
SECRET_KEY=        # openssl rand -hex 32
POSTGRES_PASSWORD=
MINIO_SECRET_KEY=
```

With `ENVIRONMENT=production` the API refuses to start without a proper `SECRET_KEY`. Anyone
who knows the key can sign in as any user. PostgreSQL keeps the password of its first start:
to change it later, also run `ALTER USER postgres PASSWORD '...'` in the database.

Anyone who can open the website can create an account. Limit who can reach it, for example
with a VPN or a sign-in at your proxy, if that is not what you want.

## HTTPS

The website listens on `127.0.0.1:3000` and does not handle certificates itself. Put a proxy
in front of it, for example [Caddy](https://caddyserver.com/), which gets certificates by
itself:

```text
research.example.com {
    reverse_proxy 127.0.0.1:3000 {
        flush_interval -1
    }
}
```

Other proxies need to allow uploads of 60 MB, wait 300 seconds for an answer, and not buffer
responses, because answers are streamed. Limits for visitors who are not signed in count per
address; behind your own proxy they share one.

## Size

| | Memory |
|---|---|
| Default model, two papers at a time | about 8 GB |
| `EMBEDDING_MODEL=BAAI/bge-small-en-v1.5`, `WORKER_CONCURRENCY=1` | about 4 GB |

A graphics card is not needed, but the default model takes its time without one. Measured on a
laptop with 11 threads:

| `EMBEDDING_MODEL` | One paper (about 40 passages) |
|---|---|
| `BAAI/bge-large-en-v1.5` (default, most accurate) | 2 minutes |
| `BAAI/bge-base-en-v1.5` | 30 seconds |
| `BAAI/bge-small-en-v1.5` | 10 seconds |

Processing stops after 30 minutes per paper, so choose a smaller model for whole books. After
changing the model on existing data, run `reprocess-all`.

## Google sign-in

Create an OAuth client id for a web application in the Google Cloud console, add the address
of your website as an authorised JavaScript origin, and set `GOOGLE_CLIENT_ID`.

## Monitoring

```bash
docker compose --profile monitoring up -d
```

Grafana runs on <http://localhost:3001> (user `admin`, password `GRAFANA_PASSWORD`) with a
ready dashboard. Alert rules are in `docker/monitoring/alerts.yml`; connect an Alertmanager
to be notified. `/health` tells whether the API runs. `/health/ready`, inside the network
only, also checks the services it needs. The admin pages show the same, with recent errors.

Logs are JSON lines: `docker compose logs -f backend worker`. An error message on the website
carries a request id that can be found there.

## Backups

```bash
scripts/backup.sh                       # saves to backups/<date>
scripts/restore.sh backups/<date>       # replaces the current data
```

A backup holds the database and the PDFs. The search index is built again when restoring.
Copy backups to another computer, and try a restore before you need one.

## Updating

```bash
scripts/backup.sh
git pull
docker compose up -d --build
```

Database changes are applied at every start.

## Upgrading from 0.1

The same volumes are used, and the old database is recognised and migrated. Two things need
attention:

1. **Reindex.** The knowledge that 0.1 stored about papers was made up, and search between
   papers is new. After the first start, run
   `docker compose exec backend python -m app.cli reprocess-all`.
2. **Addresses.** The website moved from port 5173 to 3000, and the databases no longer have
   ports on your computer. Use `docker-compose.dev.yml` if you need them.

Save the old volumes first. The backup script needs version 1.0, so copy them directly:

```bash
docker compose down
for v in postgres_data minio_data qdrant_data; do
  docker run --rm -v "$(basename "$PWD" | tr A-Z a-z)_$v:/from:ro" -v "$PWD/backups:/to" \
    alpine tar czf "/to/$v-0.1.tar.gz" -C /from .
done
```
