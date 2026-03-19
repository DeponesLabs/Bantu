import argparse

from sql.SchemaClone import SchemaClone
from sql.DataClone import DataClone
    

def execute(source_db_type: str, dest_db_type: str, 
            mssql_trusted: bool = True, mssql_server_name: str = None, mssql_database_name: str = None, mssql_username: str = None, mssql_password: str = None,
            sqlite_path: str = None, schema_clone: bool = True, data_clone: bool = False):
    
    if not mssql_trusted:
        raise NotImplementedError("SQL-Server connection without trusted-connection is not implemented yet.")
        
    if source_db_type == "mssql" and dest_db_type == "sqlite":
        if schema_clone:
            SchemaClone.sqlserver_to_sqlite(sqlserver_name=mssql_server_name, sqlserver_database=mssql_database_name, 
                                            sqlserver_username=mssql_username, sqlserver_password=mssql_password, 
                                            sqlite_path=sqlite_path, mssql_trusted=False)
        if data_clone:
            DataClone.sqlserver_to_sqlite(mssql_server_name, mssql_database_name, sqlite_path)
        
    elif source_db_type == "sqlite" and dest_db_type == "mssql":
        if schema_clone:
            SchemaClone.sqlite_to_sqlserver(sqlite_path, mssql_server_name, mssql_database_name)
        if data_clone:
            DataClone.sqlite_to_sqlserver(sqlite_path, mssql_server_name, mssql_database_name)
            SchemaClone.sqlite_to_sqlserver_add_constraints(sqlite_path, mssql_server_name, mssql_database_name)

    else:
        print("No-clone option selected.")

def main():
    
    parser = argparse.ArgumentParser(prog="Sql Schema/Data Migrate", 
                                     usage='%(prog)s [options]',
                                     description="Migrate schema and/or data from one database to another.",
                                     epilog="Thanks for using %(prog)s")
    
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
    sqlite_args.add_argument("--sqlite-path", type=str, help="Path to .db file")
    
    
    try:
        args = parser.parse_args()
        execute(source_db_type=args.db_type1, 
                dest_db_type=args.db_type2, 
                mssql_server_name=args.mssql_server_name, 
                mssql_database_name=args.mssql_database_name, 
                mssql_username=args.mssql_username,
                mssql_password=args.mssql_password,
                sqlite_path=args.sqlite_path, 
                mssql_trusted=args.mssql_trusted,
                schema_clone=args.schema_clone, 
                data_clone=args.data_clone)
        
    except Exception as error:
        print(f"ArgParse Error | {error}")
    
    
if __name__ == '__main__':    
    main()
