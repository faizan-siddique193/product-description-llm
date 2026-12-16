---
description: Add a new API endpoint end to end with tests and generated web types
---
1. Read docs/02-architecture.md sections on API conventions and data model.
2. Write the Pydantic request and response schemas in apps/api/app/schemas.
3. Write the route in apps/api/app/api/v1 with auth dependency and user_id scoping.
4. Add an Alembic migration if the data model changes. Update db/schema.sql.
5. Write tests: happy path, validation error, unauthorized, and cross-user access denied.
6. Run `uv run pytest`, `uv run ruff check .`, `uv run pyright`.
7. Regenerate web types with `pnpm --filter web gen:api`.
8. Add or update the TanStack Query hook in apps/web/src/lib/api.
