import datetime
import decimal
import contextlib
from sqlite3 import IntegrityError
from typing import List, Tuple

from bantu.bdatetime.bdatetime import to_julian
from bantu.sql.sqlite.schemaimpl import get_columns, get_primary_key

def _clean_row_data(row: Tuple, skip_pk_index: int = -1) -> Tuple:

    cleaned_data = []
    
    for k, val in enumerate(row):
        if k == skip_pk_index:
            continue
            
        if isinstance(val, datetime.datetime):
            val = to_julian(val)
            
        elif isinstance(val, decimal.Decimal):
            val = str(val) 
            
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
        placeholders.append("?")
        
    col_str = ", ".join(insert_cols)
    val_str = ", ".join(placeholders)
    
    # SQLite Syntax: INSERT INTO [tablo] ([col1], [col2]) VALUES (?, ?)
    sql = f"INSERT INTO [{table}] ({col_str}) VALUES ({val_str})"
    
    return sql, skip_pk_index

def select_all(conn, table: str) -> List[Tuple]:
    
    sql = f"SELECT * FROM [{table}]"
    
    with contextlib.closing(conn.cursor()) as cursor:
        try:
            cursor.execute(sql)
            return cursor.fetchall()
        except Exception as error:
            print(f"[!] SQLite Select All Error on {table}: {error}")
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
            
        except IntegrityError as i_error:
            print(f"[-] Integrity Error in {table}: {i_error} (Skipping bulk)")
            conn.rollback()
            return 0
        except Exception as error:
            conn.rollback()
            print(f"[!] SQLite Insert Many Error on {table}: {error} | SQL: {sql}")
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
                print(f"[-] SQLite Row skipped due to error in {table}: {error}")
                
        conn.commit()
        return rows_inserted
