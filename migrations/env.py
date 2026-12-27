"""Alembic receives a connection from storage.upgrade, never a plaintext URL."""

from alembic import context

context.configure(connection=context.config.attributes["connection"])
with context.begin_transaction():
    context.run_migrations()
