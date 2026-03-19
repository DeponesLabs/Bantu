import contextlib
from typing import List, Optional

from bantu.sql.sqlite.connectionimpl import get_connection
from bantu.sql.Interfaces import Column, Foreign_Key
from bantu.sql.Interfaces import sqlserver_to_sqlite_types_dict

_system_databases = ('sqlite_sequence',) 

def is_table_exists(conn, table: str) -> bool:
    
    sql = f"SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='{table}';"
    
    with contextlib.closing(conn.cursor()) as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
        
        return (row and len(row) > 0 and int(row[0]) > 0)
    
def get_tables(conn) -> List[str]:
    
    tables = []    
    cmd = "SELECT name FROM sqlite_master WHERE type='table';"

    with contextlib.closing(conn.cursor()) as curr:
        curr.execute(cmd)
        rows = curr.fetchall()
        
        for table in rows:
            tables.append(table[0])
            
    for sys_db in _system_databases:
        if sys_db in tables:
            tables.remove(sys_db)
            
    return tables

def get_columns(conn, table_name: str) -> List[Column]:

    columns = []
    cmd = 'PRAGMA table_info(?);' 
    
    with contextlib.closing(conn.cursor()) as curr:
        curr.execute(cmd, (table_name, ))
        rows = curr.fetchall()
        
        for item in rows:
            is_nullable = item[3] != 1      
            is_pk = item[5] == 1

            column = Column(                    
                TABLE_NAME=table_name,          
                ORDINAL_POSITION=item[0],       
                COLUMN_NAME=item[1],            
                DATA_TYPE=item[2],              
                IS_NULLABLE=is_nullable,        
                DEFAULT_VALUE=item[4],          
                IS_PK=is_pk,                    
                CHARACTER_MAXIMUM_LENGTH=None,  
                DATETIME_PRECISION=None         
            )
            columns.append(column)
            
    return columns

def get_primary_key(conn, table_name: str) -> Optional[str]:
    
    cmd = 'SELECT name FROM pragma_table_info(?) WHERE pk = 1;'
    
    with contextlib.closing(conn.cursor()) as curr:
        curr.execute(cmd, (table_name, ))
        row = curr.fetchone()
        return row[0] if row else None

def get_foreign_keys(conn, table_name: str) -> List[Foreign_Key]:
    
    foreign_keys = []
    cmd = 'PRAGMA foreign_key_list(?);'
    
    with contextlib.closing(conn.cursor()) as cursor:
        cursor.execute(cmd, [table_name])
        rows = cursor.fetchall()

        for item in rows:
            fk = Foreign_Key(                                   
                ID=item[0],                                     
                SEQ=item[1],                                    
                REFERENCING_TABLE_NAME=table_name,              
                REFERENCED_TABLE_NAME=item[2],                  
                REFERENCING_COLUMN_NAME=item[3],                
                REFERENCED_COLUMN_NAME=item[4],                 
                ON_UPDATE=item[5],                              
                ON_DELETE=item[6],                              
                MATCH=item[7],                                  
                CONSTRAINT_NAME=f'FK_{table_name}_{item[3]}'    
            )
            foreign_keys.append(fk)
            
    return foreign_keys

def get_create_table_script(conn, table_name: str) -> str:
    
    cmd = "SELECT sql FROM sqlite_master WHERE type='table' AND tbl_name = ?;"
    
    with contextlib.closing(conn.cursor()) as curr:
        curr.execute(cmd, (table_name, ))
        row = curr.fetchone()
        return row[0] if row else ""

def build_create_table_script(table_name: str, columns: List[Column], primary_key: str = None, foreign_keys: List[Foreign_Key] = None) -> str:
    
    script = f'CREATE TABLE "{table_name}" (\n'
    col_defs = []
    
    for column in columns:
        col_str = f'\t"{column.COLUMN_NAME}" '
        
        mssql_type = column.DATA_TYPE.lower() if column.DATA_TYPE else 'nvarchar'
        sqlite_type = sqlserver_to_sqlite_types_dict.get(mssql_type, "TEXT")
        
        # SQLite AUTOINCREMENT Rule, only INTEGER PRIMARY KEYs are allowed
        is_pk = (column.COLUMN_NAME == primary_key)
        if is_pk and sqlite_type == "INTEGER":
            col_str += "INTEGER PRIMARY KEY AUTOINCREMENT"
        else:
            col_str += f"{sqlite_type} "
            if is_pk:
                col_str += "PRIMARY KEY "
                
            if not column.IS_NULLABLE:
                col_str += "NOT NULL"
                
        col_defs.append(col_str.strip())
          
    if foreign_keys:
        for fk in foreign_keys:
            fk_str = f'\tFOREIGN KEY("{fk.REFERENCING_COLUMN_NAME}") REFERENCES "{fk.REFERENCED_TABLE_NAME}"("{fk.REFERENCED_COLUMN_NAME}")'
            col_defs.append(fk_str)
            
    script += ",\n".join(col_defs)
    script += '\n);'
        
    return script

def exec_create_database(path: str) -> bool:
    
    conn = get_connection(path)
    
    if conn:
        conn.close()
        return True
    return False

def exec_create_table(conn, script: str):
    
    with contextlib.closing(conn.cursor()) as cursor:
        try:
            cursor.execute(script)
            conn.commit()
        except Exception as error:
            print(f"[!] SQLite Exec Error: {error} | SQL: {script[:200]}")
            conn.rollback()
            raise