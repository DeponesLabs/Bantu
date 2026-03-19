import sys
from typing import Generator, List, Tuple, Any, Optional
import pymssql

from bantu.sql.sqlite import connectionimpl as sqlite_connection
from bantu.sql.sqlite import schemaimpl as sqlite_schema
from bantu.sql.sqlite import dataimpl as sqlite_data

from bantu.sql.sqlserver import connectionimpl as sqlserver_connection
from bantu.sql.sqlserver import schemaimpl as sqlserver_schema
from bantu.sql.sqlserver import dataimpl as sqlserver_data

class DataClone:
    
    @staticmethod
    def _dynamic_chunk_generator(cursor: pymssql.Cursor, max_rows: int = 10000, max_memory_bytes: int = 50 * 1024 * 1024) -> Generator[List[Tuple[Any, ...]], None, None]:
        
        chunk = []
        current_chunk_bytes = 0
        
        while True:
            row = cursor.fetchone()
            if not row:
                if chunk:
                    yield chunk # Send last chunk
                break
                
            chunk.append(row)
            
            # To find the actual size of a tuple, sum  its elements
            row_bytes = sum(sys.getsizeof(col) for col in row)
            current_chunk_bytes += row_bytes
            
            # Send chunk if limit has been reached
            if len(chunk) >= max_rows or current_chunk_bytes >= max_memory_bytes:
                yield chunk
                chunk = []
                current_chunk_bytes = 0

    @staticmethod
    def sqlserver_to_sqlite(*, sqlserver_name: str, sqlserver_database: str, sqlserver_username: Optional[str] = None, sqlserver_password: Optional[str] = None, mssql_trusted: bool = True, sqlite_path: str) -> None:
        
        if mssql_trusted:
            conn_src = sqlserver_connection.get_trusted_connection(sqlserver_name, sqlserver_database)
        else:
            conn_src = sqlserver_connection.get_connection(sqlserver_name, sqlserver_username, sqlserver_password, sqlserver_database)
            
        conn_dest = sqlite_connection.get_connection(sqlite_path)
        
        if not conn_src or not conn_dest:
            print(f"[!] Connection failed during SQL Server -> SQLite data clone.")
            return

        try:
            cursor_src = conn_src.cursor()
            tables = sqlserver_schema.get_tables(conn_src)
            
            for table in tables:
                if not sqlite_schema.is_table_exists(conn_dest, table):
                    print(f"[-] Table {table} does not exist in SQLite. Skipping data clone.")
                    continue
                
                cursor_src.execute(f"SELECT * FROM [{table}]")
                total_inserted = 0
                
                for chunk in DataClone._dynamic_chunk_generator(cursor_src):
                    inserted = sqlite_data.insert_many(conn_dest, table, chunk)
                    total_inserted += (inserted or len(chunk)) # If the framework isn't returning, get the chunk size.
                    
                if total_inserted > 0:
                    print(f"[*] {total_inserted} rows inserted into SQLite table '{table}'.")
                    
        finally:
            conn_src.close()
            conn_dest.close()

    @staticmethod
    def sqlite_to_sqlserver(*, sqlite_path: str, sqlserver_name: str, sqlserver_database: str, sqlserver_username: Optional[str] = None, sqlserver_password: Optional[str] = None, mssql_trusted: bool = True) -> None:
        
        conn_src = sqlite_connection.get_connection(sqlite_path)
        if mssql_trusted:
            conn_dest = sqlserver_connection.get_trusted_connection(sqlserver_name, sqlserver_database)
        else:
            conn_dest = sqlserver_connection.get_connection(sqlserver_name, sqlserver_username, sqlserver_password, sqlserver_database)
        
        if not conn_src or not conn_dest:
            print(f"[!] Connection failed during SQLite -> SQL Server data clone.")
            return
        
        try:
            cursor_src = conn_src.cursor()
            tables = sqlite_schema.get_tables(conn_src)
            
            for table in tables:
                if not sqlserver_schema.is_table_exists(conn_dest, table):
                    print(f"[-] Table {table} does not exist in SQL Server. Skipping data clone.")
                    continue
                
                cursor_src.execute(f"SELECT * FROM [{table}]")
                total_inserted = 0
                
                # secure IDENTITY_INSERT.
                identity_enabled = False
                try:
                    # Try opening `identity insert`; if it gives an error, the table does not have an `identity` column, continue.
                    sqlserver_schema.enable_identity_insert(conn_dest, table, True)
                    identity_enabled = True
                except Exception:
                    pass 
                
                try:
                    # Bulk insert with dynamic packaging
                    for chunk in DataClone._dynamic_chunk_generator(cursor_src):
                        inserted = sqlserver_data.insert_many(conn_dest, table, chunk)
                        total_inserted += (inserted or len(chunk))
                        
                    conn_dest.commit()
                    
                    if total_inserted > 0:
                        print(f"[*] {total_inserted} rows inserted into SQL Server table '{table}'.")
                        
                except Exception as error:
                    conn_dest.rollback()
                    print(f"[!] Error inserting data into '{table}': {error}")
                    
                finally:
                    if identity_enabled:
                        try:
                            sqlserver_schema.enable_identity_insert(conn_dest, table, False)
                        except Exception as e:
                            print(f"[!] Failed to disable IDENTITY_INSERT for '{table}': {e}")
                            
        finally:
            conn_src.close()
            conn_dest.close()
