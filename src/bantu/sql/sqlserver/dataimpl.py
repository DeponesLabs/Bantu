from datetime import datetime
import decimal
import codecs
import pymssql
import contextlib
from typing import List, Tuple, Any

from bantu.sql.sqlserver.schemaimpl import get_columns, get_primary_key
from bantu.bdatetime.bdatetime import is_valid_dt_format, is_julian, from_julian

def _clean_row_data(row: Tuple, skip_pk_index: int = -1) -> Tuple:
    
    cleaned_data = []
    
    for k, val in enumerate(row):
        if k == skip_pk_index:
            continue
            
        if isinstance(val, float) or isinstance(val, decimal.Decimal):
            if is_julian(val):
                val = from_julian(val)
            elif hasattr(val, 'strftime'): 
                val = val.strftime('%Y-%m-%d %H:%M:%S')
                
        elif isinstance(val, bytes):
            val = codecs.decode(val, encoding='UTF-8', errors='ignore')
            
        cleaned_data.append(val)
        
    return tuple(cleaned_data)

def _build_insert_query(conn, table: str, skip_primary_key: bool = False) -> Tuple[str, int]:

    columns = get_columns(conn, table)
    pk_name = get_primary_key(conn, table) if skip_primary_key else None
    
    insert_cols = []
    placeholders = []
    skip_pk_index = -1
    
    for i, col in enumerate(columns):
        if skip_primary_key and col.COLUMN_NAME == pk_name:
            skip_pk_index = i
            continue
            
        insert_cols.append(f"[{col.COLUMN_NAME}]")
        placeholders.append("%s")
        
    col_str = ", ".join(insert_cols)
    val_str = ", ".join(placeholders)
    
    sql = f"INSERT INTO [{table}] ({col_str}) VALUES ({val_str})"
    
    return sql, skip_pk_index

def select_all(conn, table: str) -> List[Tuple]:
    
    sql = f"SELECT * FROM [{table}]"
    
    with contextlib.closing(conn.cursor()) as cursor:
        try:
            cursor.execute(sql)
            return cursor.fetchall()
        except Exception as error:
            print(f"[!] Select All Error on {table}: {error}")
            return []

def insert_many(conn, table: str, rows: List[Tuple], skip_primary_key: bool = False) -> int:
    
    if not rows:
        return 0

    sql, skip_pk_index = _build_insert_query(conn, table, skip_primary_key)
    cleaned_rows = [_clean_row_data(row, skip_pk_index) for row in rows]
    
    with contextlib.closing(conn.cursor()) as cursor:
        try:
            cursor.executemany(sql, cleaned_rows)
            conn.commit()
            
            return len(cleaned_rows)
            
        except pymssql.OperationalError as o_error:
            if o_error.args[0] in (1767, 2714): # FK and Object exists errors
                conn.rollback()
                pass
            else:
                conn.rollback()
                print(f"[!] Operational Error on {table}: {o_error}")
                raise
        except Exception as error:
            conn.rollback()
            print(f"[!] Insert Many Error on {table}: {error} | SQL: {sql}")
            raise

def insert_one_by_one(conn, table: str, rows: List[Tuple], skip_primary_key: bool = False) -> int:

    if not rows:
        return 0
        
    sql, skip_pk_index = _build_insert_query(conn, table, skip_primary_key)
    rows_inserted = 0
    
    with contextlib.closing(conn.cursor()) as cursor:
        for row in rows:
            cleaned_row = _clean_row_data(row, skip_pk_index)
            try:
                cursor.execute(sql, cleaned_row)
                rows_inserted += 1
            except Exception as error:
                print(f"[-] Row skipped due to error in {table}: {error}")
                
        conn.commit()
        return rows_inserted
