import pymssql

from bantu.sql.sqlite import connectionimpl as sqlite_connection
from bantu.sql.sqlite import schemaimpl as sqlite_schema
from bantu.sql.sqlserver import connectionimpl as sqlserver_connection
from bantu.sql.sqlserver import schemaimpl as sqlserver_schema

class SchemaClone:
    
    @staticmethod
    def sqlserver_to_sqlite(*, sqlserver_name: str, sqlserver_database: str, 
                            sqlserver_username: str = None, sqlserver_password: str = None, 
                            mssql_trusted: bool = True, sqlite_path: str):
        
        if mssql_trusted:
            conn_src = sqlserver_connection.get_trusted_connection(sqlserver_name, sqlserver_database)
        else:
            conn_src = sqlserver_connection.get_connection(sqlserver_name, sqlserver_username, sqlserver_password, sqlserver_database)
            
        if not conn_src:
            print(f"[!] Cannot connect to SQL Server: {sqlserver_name}, DB: {sqlserver_database}")
            return
            
        conn_dest = sqlite_connection.get_connection(sqlite_path)

        try:
            conn_dest.execute("PRAGMA foreign_keys = OFF;")
            
            tables = sqlserver_schema.get_tables(conn_src)
            
            for table in tables:
                if sqlite_schema.is_table_exists(conn_dest, table):
                    continue
                
                columns = sqlserver_schema.get_columns(conn_src, table)
                pk = sqlserver_schema.get_primary_key(conn_src, table)
                fks = sqlserver_schema.get_foreign_keys(conn_src, table)
                
                build_create_script = sqlite_schema.build_create_table_script(conn_dest, table, columns, pk, fks)
                
                try:
                    sqlite_schema.exec_create_table(conn_dest, build_create_script)
                    print(f"[*] Table '{table}' created in SQLite.")
                except Exception as error:
                    print(f"[!] Error creating table '{table}': {error}")
                    
        finally:
            conn_src.close()
            conn_dest.close()
            print(f"\n[+] Schema clone completed from {sqlserver_database} to {sqlite_path}.")

    @staticmethod
    def sqlite_to_sqlserver(sqlite_path: str, sqlserver_name: str, sqlserver_database: str,
                            sqlserver_username: str = None, sqlserver_password: str = None,
                            mssql_trusted: bool = True):
        
        conn_src = sqlite_connection.get_connection(sqlite_path)
        if not conn_src:
            print(f"[!] Cannot connect to sqlite file: {sqlite_path}")
            return
            
        if mssql_trusted:
            conn_master = sqlserver_connection.get_trusted_connection(sqlserver_name, 'master')
        else:
            conn_master = sqlserver_connection.get_connection(sqlserver_name, sqlserver_username, sqlserver_password, 'master')

        try:
            if not sqlserver_schema.is_database_exists(conn_master, sqlserver_database):
                create_db_script = sqlserver_schema.generate_create_database_script(None, sqlserver_database)
                if not sqlserver_schema.exec_create_database(conn_master, create_db_script):
                    print(f"[!] Cannot create database: {sqlserver_database}")
                    return
                print(f"[*] Database '{sqlserver_database}' initialized.")
        finally:
            conn_master.close()

        if mssql_trusted:
            conn_dest = sqlserver_connection.get_trusted_connection(sqlserver_name, sqlserver_database)
        else:
            conn_dest = sqlserver_connection.get_connection(sqlserver_name, sqlserver_username, sqlserver_password, sqlserver_database)

        if not conn_dest:
            print(f"[!] Cannot connect to destination database: {sqlserver_database}")
            return

        try:
            tables = sqlite_schema.get_tables(conn_src)
            
            for table in tables:
                if sqlserver_schema.is_table_exists(conn_dest, table):
                    continue
                
                columns = sqlite_schema.get_columns(conn_src, table)
                pk = sqlite_schema.get_primary_key(conn_src, table)
                
                build_create_script = sqlserver_schema.build_create_table_script(table, columns, pk, fks=[], build_fk_constraints=False)
                
                try:
                    sqlserver_schema.exec_script(conn_dest, build_create_script)
                    conn_dest.commit()
                    print(f"[*] Table '{table}' structure created.")
                except Exception as error:
                    print(f"[!] Failed to create '{table}': {error}")
                    
        finally:
            conn_src.close()
            conn_dest.close()

    @staticmethod
    def sqlite_to_sqlserver_add_constraints(sqlite_path: str, sqlserver_name: str, sqlserver_database: str,
                                            sqlserver_username: str = None, sqlserver_password: str = None,
                                            mssql_trusted: bool = True):
        
        conn_src = sqlite_connection.get_connection(sqlite_path)
        if mssql_trusted:
            conn_dest = sqlserver_connection.get_trusted_connection(sqlserver_name, sqlserver_database)
        else:
            conn_dest = sqlserver_connection.get_connection(sqlserver_name, sqlserver_username, sqlserver_password, sqlserver_database)

        if not conn_src or not conn_dest:
            print("[!] Connection failed during constraint phase.")
            return

        try:
            tables = sqlserver_schema.get_tables(conn_dest)
            
            for table in tables:
                fks = sqlite_schema.get_foreign_keys(conn_src, table)
                if not fks or len(fks) == 0:
                    continue
                
                build_fk_script = sqlserver_schema.build_foreign_key_script(table, fks) 
                
                try:
                    sqlserver_schema.exec_script(conn_dest, build_fk_script)
                    conn_dest.commit()
                    print(f"[*] Foreign key constraints for '{table}' applied.")
                except Exception as error:
                    print(f"[!] Error applying FK to '{table}': {error}")
                    
        finally:
            conn_src.close()
            conn_dest.close()
            print("\n[+] All constraints added successfully.")
