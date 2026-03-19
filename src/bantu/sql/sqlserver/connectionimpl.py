import pymssql
from typing import Optional

def get_connection(server: str, user: str, pwd: str, database: Optional[str] = None) -> pymssql.Connection:
    return pymssql.connect(server=server, user=user, password=pwd, database=database)

def get_trusted_connection(server: str, database: Optional[str] = None) -> pymssql.Connection:
    return pymssql.connect(server=server, database=database)
