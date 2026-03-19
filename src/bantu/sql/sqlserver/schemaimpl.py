from datetime import datetime
from typing import List, Tuple, Optional, Any
import pymssql

from bantu.sql.Interfaces import Column, Foreign_Key
from bantu.sql.Interfaces import sqlite_to_sqlserver_types_dict 
from bantu.sql.sqlserver.connectionimpl import get_connection, get_trusted_connection

SYSTEM_DATABASES = ('master', 'model', 'tempdb', 'msdb')

def db_structure(server_ip: str, user: str, pwd: str) -> List[str]:
    
    conn = get_connection(server_ip, user, pwd)
    try:
        dbs = _get_schema(conn)
        return dbs
    finally:
        conn.close()
      
def db_structure_trusted_conn(server: str) -> None:
    
    conn = get_trusted_connection(server=server)    
    try:
        DBs = _get_schema(conn)
        print(DBs)
    finally:
        conn.close()
   
def is_database_exists(conn: pymssql.Connection, database: str) -> bool:
    
    sql = f"SELECT DB_ID('{database}');"
    
    with conn.cursor() as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
        return row and row[0]

def get_databases(conn: pymssql.Connection) -> List[Tuple[str, int, datetime]]:
    
    DBs = []
    sql = "SELECT name, database_id, create_date FROM sys.databases;"
    
    with conn.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        for DB in rows:
            if DB[0] not in SYSTEM_DATABASES:
                DBs.append(DB)
                
    return DBs

def is_table_exists(conn: pymssql.Connection, table: str) -> bool:
    
    sql = f"SELECT OBJECT_ID(N'dbo.{table}', N'U');"
    
    with conn.cursor() as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
        
        return row and row[0]

def get_tables(conn: pymssql.Connection) -> List[str]:
    
    tables = []
    sql = "SELECT name FROM sys.tables;"
    
    with conn.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        for table in rows:
            tables.append(table[0])
            
    return tables

def get_columns(conn: pymssql.Connection, table_name: str) -> List[Column]:
    
    columns = []
    sql = ''' SELECT TABLE_NAME, COLUMN_NAME, ORDINAL_POSITION, IS_NULLABLE, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, DATETIME_PRECISION
              FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = %s;
          '''
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [table_name])
            rows = cursor.fetchall()

            for item in rows:
                column = Column(
                    TABLE_NAME=item[0],    
                    COLUMN_NAME=item[1], 
                    ORDINAL_POSITION=item[2], 
                    IS_NULLABLE=item[3] != 'NO', 
                    DATA_TYPE=item[4], 
                    CHARACTER_MAXIMUM_LENGTH=item[5], 
                    DATETIME_PRECISION=item[6],
                    IS_PK=None,             
                    DEFAULT_VALUE=None      
                )
                columns.append(column)
            return columns
        
    except Exception as e:
        print(f"[!] Error fetching columns for {table_name}: {e}")
        return []

def get_primary_key(conn: pymssql.Connection, table_name: str) -> Optional[str]:
    
    sql = '''
            SELECT K.COLUMN_NAME FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS T 
            JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE K
            ON K.CONSTRAINT_NAME=T.CONSTRAINT_NAME  
            WHERE  K.TABLE_NAME= %s
            AND T.CONSTRAINT_TYPE='PRIMARY KEY';
    '''
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [table_name])
            row = cursor.fetchone()
            return row[0] if row else None
        
    except Exception as e:
        print(f"[!] Error fetching primary key for {table_name}: {e}")
        return None
    
def get_foreign_keys(conn: pymssql.Connection, table_name: str) -> List[Foreign_Key]:
    
    foreign_keys = []
    sql = '''
            SELECT KCU1.TABLE_NAME AS ReferencedTableName,    
                KCU1.COLUMN_NAME AS ReferencedColumnName,    
                KCU2.TABLE_NAME AS ReferencingTableName,    
                KCU2.COLUMN_NAME AS ReferencingColumnName,
                KCU2.CONSTRAINT_NAME AS ConstraintName
            FROM INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS AS RC
            INNER JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS KCU1 ON RC.UNIQUE_CONSTRAINT_NAME= KCU1.CONSTRAINT_NAME
            INNER JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS KCU2 ON RC.CONSTRAINT_NAME  = KCU2.CONSTRAINT_NAME
            WHERE KCU2.TABLE_NAME = %s;
        '''
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [table_name])
            rows = cursor.fetchall()

            for item in rows:
                fk = Foreign_Key(
                    REFERENCED_TABLE_NAME=item[0], 
                    REFERENCED_COLUMN_NAME=item[1], 
                    REFERENCING_TABLE_NAME=item[2], 
                    REFERENCING_COLUMN_NAME=item[3],
                    CONSTRAINT_NAME=item[4], 
                    ID=None, SEQ=None, ON_UPDATE=None, ON_DELETE=None, MATCH=None 
                ) 
                if fk.REFERENCING_TABLE_NAME == table_name:
                    foreign_keys.append(fk)
            return foreign_keys
        
    except Exception as e:
        print(f"[!] Error fetching foreign keys for {table_name}: {e}")
        return []

def enable_identity_insert(conn: pymssql.Connection, table_name: str, enable: bool) -> None:
    
    switch = 'ON' if enable else 'OFF'
    sql = f'SET IDENTITY_INSERT [{table_name}] {switch}'
    
    with conn.cursor() as cursor:
        try:
            cursor.execute(sql)
        except Exception as error:
            print(f"[!] Identity Insert Error on {table_name}: {error}")
            raise

def enable_foreign_keys(conn: pymssql.Connection, table_name: str) -> None:
    
    fks = get_foreign_keys(conn, table_name)
    for fk in fks:
        _exec_enable_foreign_key(conn, table_name, fk.CONSTRAINT_NAME, True)

def disable_foreign_keys(conn: pymssql.Connection, table_name: str) -> None:
    
    fks = get_foreign_keys(conn, table_name)
    for fk in fks:
        _exec_enable_foreign_key(conn, table_name, fk.CONSTRAINT_NAME, False)

def _exec_enable_foreign_key(conn: pymssql.Connection, table_name: str, constraint_name: str, enable: bool) -> None:
    
    action = 'CHECK' if enable else 'NOCHECK'
    sql = f'ALTER TABLE [{table_name}] {action} CONSTRAINT [{constraint_name}];'
    
    with conn.cursor() as cursor:
        try:
            cursor.execute(sql)
        except Exception as error:
            print(f"[!] FK Toggle Error: {error}")
            raise

def generate_create_table_script(database: str, table: str, columns: List[Column], primary_key: Optional[str], foreign_keys: List[Foreign_Key]) -> str:
    
    script = f"USE [{database}]\nGO\n\n"
    script += f"/****** Object:  Table [dbo].[{table}]    Script Date: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')} ******/\n"
    script += "SET ANSI_NULLS ON\nGO\n\nSET QUOTED_IDENTIFIER ON\nGO\n\n"
    script += f"CREATE TABLE [dbo].[{table}](\n"
            
    for i, column in enumerate(columns):
        script += f"\t[{column.COLUMN_NAME}] [{column.DATA_TYPE}]"
        
        if column.COLUMN_NAME == primary_key:
            script += " IDENTITY(1,1) "
        
        if column.DATA_TYPE in ('nvarchar', 'varchar', 'varbinary'):
            if column.CHARACTER_MAXIMUM_LENGTH == -1:
                script += "(max) "
            else:
                script += f"({column.CHARACTER_MAXIMUM_LENGTH}) "
        elif column.DATA_TYPE == 'datetime2':
            script += f"({column.DATETIME_PRECISION}) "
        elif column.DATA_TYPE == 'int':
            script += " "   
        
        if column.IS_NULLABLE == 'NO':
            script += "NOT NULL"
        elif column.IS_NULLABLE == 'YES':
            script += "NULL"
            
        if i < len(columns) - 1 or primary_key:
            script += ",\n"
        else:
            script += "\n"

    if primary_key:
        script += f"\tCONSTRAINT [PK_{table}] PRIMARY KEY CLUSTERED\n\t(\n\t\t[{primary_key}] ASC\n"
        script += "\t) WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON) ON [PRIMARY]\n"
        
    script += ") ON [PRIMARY]\nGO\n\n"
        
    for fk in foreign_keys:
        script += f"ALTER TABLE [dbo].[{fk.REFERENCING_TABLE_NAME}] WITH CHECK ADD CONSTRAINT [{fk.CONSTRAINT_NAME}] FOREIGN KEY([{fk.REFERENCING_COLUMN_NAME}])\n"
        script += f"REFERENCES [dbo].[{fk.REFERENCED_TABLE_NAME}] ([{fk.REFERENCED_COLUMN_NAME}])\nGO\n\n"
        script += f"ALTER TABLE [dbo].[{fk.REFERENCING_TABLE_NAME}] CHECK CONSTRAINT [{fk.CONSTRAINT_NAME}]\nGO\n\n"
    
    return script

def build_create_table_script(table: str, columns: List[Column], primary_key: Optional[str], foreign_keys: List[Foreign_Key], build_fk_constraints: bool = True) -> str:
    
    script = f'CREATE TABLE [dbo].[{table}] (\n'
    
    for column in columns:
        script += f'\t[{column.COLUMN_NAME}] '
        
        # 1. Güvenli SQLite tipini al (Büyük harfe çevir, boşsa TEXT kabul et)
        sqlite_type = column.DATA_TYPE.upper() if column.DATA_TYPE else 'TEXT'
        
        # 2. Doğrudan O(1) Sözlük Taraması (try-except bloğu tarihe karıştı)
        # Eğer tip sözlükte bulunamazsa otomatik olarak "NVARCHAR(MAX)" atayacak.
        sqlserver_type = sqlite_to_sqlserver_types_dict.get(sqlite_type, "NVARCHAR(MAX)")
        
        script += f'{sqlserver_type} '
        
        if column.COLUMN_NAME == primary_key:
            script += ' IDENTITY(1,1) '
        
        if column.IS_NULLABLE:
            script += 'NULL'
        else:
            script += 'NOT NULL'
            
        script += ',\n'

    # 3. Kapanış ve Virgül Temizliği
    if primary_key:
        script += f'\tCONSTRAINT [PK_{table}] PRIMARY KEY CLUSTERED ([{primary_key}] ASC)\n);\n'
    else:
        # PK olmayan tablolarda son sütundan sonra kalan o tehlikeli virgülü temizler
        script = script.rstrip(',\n ') + '\n);\n' 
    
    # 4. Foreign Key'lerin Eklenmesi
    if build_fk_constraints and foreign_keys:
        script += build_foreign_key_script(foreign_keys)
        
    return script

def build_foreign_key_script(foreign_keys: List[Foreign_Key]) -> str:
    
    script = ""
    
    for fk in foreign_keys:
        script += f'ALTER TABLE [dbo].[{fk.REFERENCING_TABLE_NAME}] WITH CHECK ADD CONSTRAINT [{fk.CONSTRAINT_NAME}] FOREIGN KEY([{fk.REFERENCING_COLUMN_NAME}])\n'
        script += f'REFERENCES [dbo].[{fk.REFERENCED_TABLE_NAME}] ([{fk.REFERENCED_COLUMN_NAME}]);\n'
        script += f'ALTER TABLE [dbo].[{fk.REFERENCING_TABLE_NAME}] CHECK CONSTRAINT [{fk.CONSTRAINT_NAME}];\n\n'
        
    return script

def generate_create_database_script(directory: Optional[str], database: str) -> str:
    
    return f'CREATE DATABASE [{database}]'
            
def exec_create_database(conn: pymssql.Connection, script: str) -> bool:
    
    conn.autocommit(True)
    
    with conn.cursor() as cursor:
        try:
            cursor.execute(script)
            return True
        except Exception as error:
            print(f"[!] DB Creation Error: {error}")
            return False
        finally:
            conn.autocommit(False)

def exec_script(conn: pymssql.Connection, script: str) -> None:
    
    with conn.cursor() as cursor:
        try:
            cursor.execute(script)
            conn.commit()
        except Exception as error:
            print(f"[!] Exec Script Error: {error} | SQL: {script[:200]}...")
            conn.rollback()
            raise
    
def _get_schema(conn: pymssql.Connection) -> List[str]:
    
    DBs = []
    sql = "SELECT name FROM master.dbo.sysdatabases;"
    
    with conn.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        for DB in rows:
            if DB[0] not in SYSTEM_DATABASES:
                DBs.append(DB[0])
    
    return DBs
