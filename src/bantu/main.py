import sys
import argparse

from bantu.sql import SchemaClone, DataClone

def execute(source_db_type: str, dest_db_type: str, mssql_trusted: bool = True, mssql_server_name: str = None, 
            mssql_database_name: str = None, mssql_username: str = None, mssql_password: str = None,
            sqlite_path: str = None, schema_clone: bool = True, data_clone: bool = False):
    
    if not mssql_trusted and not (mssql_username and mssql_password):
        raise ValueError("MSSQL SQL Authentication requires both 'mssql_username' and 'mssql_password'. "
                         "Please provide credentials or use --trusted for Windows Authentication.")
        
    if not mssql_server_name or not mssql_database_name:
        raise ValueError("MSSQL server name and database name are required for migration.")
    
    if not sqlite_path:
        raise ValueError("SQLite path is required.")

    common_args = {"sqlserver_name": mssql_server_name,
                   "sqlserver_database": mssql_database_name,
                   "sqlserver_username": mssql_username,
                   "sqlserver_password": mssql_password,
                   "mssql_trusted": mssql_trusted,
                   "sqlite_path": sqlite_path
                   }

    if source_db_type == "mssql" and dest_db_type == "sqlite":
        if schema_clone:
            print("Schema Migration (MSSQL -> SQLite)")
            SchemaClone.sqlserver_to_sqlite(**common_args)
            
        if data_clone:
            print("Data Migration (MSSQL -> SQLite)")
            DataClone.sqlserver_to_sqlite(**common_args)
            
    elif source_db_type == "sqlite" and dest_db_type == "mssql":
        if schema_clone:
            print("Schema Migration without FKs (SQLite -> MSSQL)")
            SchemaClone.sqlite_to_sqlserver(**common_args)
            
        if data_clone:
            print("Data Migration (SQLite -> MSSQL)")
            DataClone.sqlite_to_sqlserver(**common_args)
            
        # Constraints must be added after the schema is cloned, whether or not data_clone is used.
        if schema_clone or data_clone:
            print("Starting Phase 3: Applying Foreign Key Constraints")
            SchemaClone.sqlite_to_sqlserver_add_constraints(**common_args)
            
    else:
        raise ValueError(f"Invalid migration path selected: {source_db_type} -> {dest_db_type}")

def main():
    
    parser = argparse.ArgumentParser(
        prog="Bantu Migrate", 
        usage='%(prog)s [options]',
        description="Migrate schema and/or data from one database to another.",
        epilog="Thanks for using Bantu!",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    # Core Arguments
    required_args = parser.add_argument_group('Migration Config')
    required_args.add_argument("-s", "--source", dest="source_type", choices=["mssql", "sqlite"], required=True, help='Source database engine')
    required_args.add_argument("-t", "--target", dest="dest_type", choices=["mssql", "sqlite"], required=True, help="Destination database engine")
    
    # What to migrate (Flags)
    action_args = parser.add_argument_group('Actions')
    action_args.add_argument("--schema", dest="schema_clone", action="store_true", default=False, help="Migrate schema structure")
    action_args.add_argument("--data", dest="data_clone", action="store_true", default=False, help="Migrate data rows")
    
    # MS-SQL Connection Details
    mssql_args = parser.add_argument_group('MSSQL Settings')
    mssql_args.add_argument("--mssql-host", dest="mssql_server_name", type=str, help="Server address/name")
    mssql_args.add_argument("--mssql-db", dest="mssql_database_name", type=str, help="Database name")
    mssql_args.add_argument("--mssql-user", dest="mssql_username", type=str, help="User")
    mssql_args.add_argument("--mssql-pass", dest="mssql_password", type=str, help="Password")
    mssql_args.add_argument("--trusted", dest="mssql_trusted", action="store_true", default=False, help="Use Windows Authentication (Trusted Connection)")
    
    # SQLite Settings
    sqlite_args = parser.add_argument_group('SQLite Settings')
    sqlite_args.add_argument("--sqlite-path", dest="sqlite_path", type=str, help="Path to .db file")
    
    try:
        args = parser.parse_args()
        
        if not (args.schema_clone or args.data_clone):
            print("[!] Error: You must specify at least --schema or --data.")
            parser.print_help()
            sys.exit(1)
        
        execute(source_db_type=args.source_type, 
                dest_db_type=args.dest_type, 
                mssql_server_name=args.mssql_server_name, 
                mssql_database_name=args.mssql_database_name, 
                mssql_username=args.mssql_username,
                mssql_password=args.mssql_password,
                sqlite_path=args.sqlite_path, 
                mssql_trusted=args.mssql_trusted,
                schema_clone=args.schema_clone, 
                data_clone=args.data_clone)
        
        print("\n[+] Migration completed successfully!")
        
    except Exception as error:
        print(f"Bantu Execution Error | {error}")
        sys.exit(1)

if __name__ == '__main__':    
    main()
