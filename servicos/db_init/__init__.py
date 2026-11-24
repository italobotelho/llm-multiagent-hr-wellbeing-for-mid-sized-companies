"""db_init — prepara o banco: papéis, migrações, permissões e dados fictícios.

Executado uma vez pelo serviço `db-init` do compose (`python -m db_init`) e pelos testes.
Usa o superusuário só para criar papéis, schemas e permissões; a carga roda com `carga_dados`.
"""
