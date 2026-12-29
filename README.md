# Orbitele

A web crawler and scraper with editable, versioned extraction filters, managed from a web UI. Built with Scrapy, PostgreSQL, FastAPI and React.

## Migrations

After editing `common/models.py`:

```bash
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```
