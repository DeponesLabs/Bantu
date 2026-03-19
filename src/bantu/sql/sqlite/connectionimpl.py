import os
import sqlite3

def create_dir_if_not_exists(dirname: str) -> None:
    
    if not os.path.exists(dirname):
        try:
            os.makedirs(dirname)
            print(f"[*] Nested directories '{dirname}' created successfully.")
        except FileExistsError:
            pass # Klasör zaten varsa sorun yok
        except Exception as e:
            print(f"[!] Error creating directory '{dirname}': {e}")
            raise

def get_connection(sqlite_path: str) -> sqlite3.Connection:
    
    dirname = os.path.dirname(sqlite_path)
    
    if dirname: 
        create_dir_if_not_exists(dirname)
        
    return sqlite3.connect(sqlite_path)
