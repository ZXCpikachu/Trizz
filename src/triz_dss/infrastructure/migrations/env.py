from alembic import context

connection = context.config.attributes.get("connection")
if connection is None:
    raise RuntimeError("A database connection must be supplied by the application")
context.configure(connection=connection)
with context.begin_transaction():
    context.run_migrations()
