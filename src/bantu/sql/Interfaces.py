from collections import namedtuple

Column = namedtuple('Column', ['TABLE_NAME', 'COLUMN_NAME', 'ORDINAL_POSITION', 'IS_NULLABLE', 'DATA_TYPE', 'CHARACTER_MAXIMUM_LENGTH', 'DATETIME_PRECISION', 'IS_PK', 'DEFAULT_VALUE'])
Foreign_Key = namedtuple('Foreign_Key', ['ID', 'SEQ', 'REFERENCING_TABLE_NAME', 'REFERENCED_TABLE_NAME', 'REFERENCING_COLUMN_NAME', 'REFERENCED_COLUMN_NAME', 'CONSTRAINT_NAME', 'ON_UPDATE', 'ON_DELETE', 'MATCH'])


# SQLite -> MSSQL Map (Default Types)
sqlite_to_sqlserver_types_dict = {
    "TEXT": "NVARCHAR(MAX)",
    "INTEGER": "INT",
    "REAL": "DATETIME2(7)",
    "NUMERIC": "DECIMAL(18,2)",
    "BLOB": "VARBINARY(MAX)",
    "NONE": "NVARCHAR(MAX)"  # A safe haven in case an unexpected type arrives
}

# MSSQL -> SQLite Map (O(1) Lookup)
sqlserver_to_sqlite_types_dict = {
    # TEXT Type Family
    "varchar": "TEXT", "nvarchar": "TEXT", "char": "TEXT", "nchar": "TEXT", 
    "text": "TEXT", "ntext": "TEXT", "uniqueidentifier": "TEXT", "json": "TEXT", "xml": "TEXT",
    
    # INTEGER Type Family
    "tinyint": "INTEGER", "smallint": "INTEGER", "int": "INTEGER", "bigint": "INTEGER", "bit": "INTEGER",
    
    # REAL (Date ve Floating Number) Type Family
    "date": "REAL", "time": "REAL", "datetime": "REAL", "datetime2": "REAL", 
    "datetimeoffset": "REAL", "smalldatetime": "REAL", "float": "REAL", "real": "REAL",
    
    # NUMERIC Type Family (Sensitive Financial Data)
    "decimal": "NUMERIC", "numeric": "NUMERIC", "money": "NUMERIC", "smallmoney": "NUMERIC",
    
    # BLOB Type Family (Binary Data)
    "binary": "BLOB", "varbinary": "BLOB", "image": "BLOB",
    
    # Other complex types can also be received as TEXT (or BLOB) for security reasons.
    "hierarchyid": "TEXT", "geography": "TEXT", "geometry": "TEXT"
}
