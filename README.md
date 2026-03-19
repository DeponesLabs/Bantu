# Bantu 🐘
**A Robust, Memory-Efficient Database Migration Engine (MSSQL ↔ SQLite)**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

Bantu is a high-performance Python CLI tool designed to flawlessly migrate database schemas and millions of rows of data between Microsoft SQL Server and SQLite. Built with enterprise-grade architectural patterns, Bantu avoids common migration pitfalls like Out-Of-Memory (OOM) crashes, circular dependencies, and parameter limits.

> **🎯 Version 1.0 Note:**
> The current stable release is laser-focused on bi-directional migrations between **Microsoft SQL Server (MSSQL)** and **SQLite**. 
> *Roadmap for v2.0:* Native engine support for **PostgreSQL, MySQL, and DuckDB** is currently in active development.

## ✨ Key Features & Architecture

* 🧠 **Dynamic Memory Chunking:** Never crash on `VARBINARY(MAX)` or massive tables. Bantu yields data chunks dynamically by calculating actual byte sizes in RAM, flushing to the database only when the row count or memory threshold (e.g., 50MB) is reached.
* ⚡ **True Bulk Operations (`executemany`):** Bypasses SQL Server's 2100 parameter limit and SQLite's batch constraints by utilizing C-level driver bulk inserts for maximum network throughput.
* 🚀 **$O(1)$ Type Mapping:** Translates over 30+ complex MSSQL data types into SQLite's dynamic types (and vice versa) using direct dictionary lookups, eliminating nested loops and regex overhead.
* 🛡️ **Two-Phase Schema Construction:** Eliminates "Error 1767" (Circular Foreign Key Dependency). Bantu generates tables in Phase 1 and alters them to add Foreign Key constraints in Phase 2.
* 🔒 **Safe Identity Management:** Wraps MSSQL's `IDENTITY_INSERT` states in strict `try...finally` context managers, ensuring live tables are never left orphaned or locked in case of data type errors.

### 🕒 Important Note on Date/Time Handling

SQLite does not have a native `DATETIME` storage class. To guarantee microsecond precision and avoid string-parsing bottlenecks during migration, Bantu automatically converts Microsoft SQL Server `DATETIME` and `DATETIME2` values into **Julian Dates (JD)**.

* **Storage Format:** Stored as `REAL` (Float) in SQLite (e.g., `2460829.104`).
* **Standard Used:** Standard Astronomical Julian Date (representing the continuous count of days since the beginning of the Julian Period).
* **Bidirectional Safety:** When migrating data back from SQLite to SQL Server, Bantu seamlessly translates these float values back into native `datetime` objects, ensuring absolutely zero data or precision loss.

#### 🔭 Why Standard Astronomical Julian Date (JD)?

The Standard Astronomical Julian Date represents the continuous count of days and fractions of a day since noon Universal Time on January 1, 4713 BC. By converting complex SQL Server datetime structures into this single, standardized `REAL` value, Bantu achieves:

* **Zero Parsing Overhead:** Eliminates the CPU-heavy process of parsing ISO-8601 strings during massive bulk inserts.
* **Flawless Precision:** The fractional part of the JD perfectly preserves hours, minutes, seconds, and microseconds without rounding errors.
* **Native SQLite Synergy:** SQLite possesses built-in, highly optimized functions (like `julianday()` and `datetime(..., 'julianday')`) that natively understand this format, making your post-migration date arithmetic and queries lightning fast.

-----

## 🛠️ Installation & Prerequisites

To run Bantu from the source code, you need Python 3.10+ and the required database drivers.

1. Clone the repository:
```bash
   git clone [https://github.com/berkacunas/Bantu.git](https://github.com/berkacunas/Bantu.git)
   cd Bantu
```

2.  Create and activate a virtual environment:

```bash
    python -m venv .venv

    # On Windows:
    .\.venv\Scripts\activate

    # On Linux/macOS:
    source .venv/bin/activate
```

3.  Install dependencies:

```bash
    pip install pymssql
```

-----

## 🚀 Usage

Bantu provides a clean, self-documenting Command Line Interface (CLI) via `argparse`.

### 1. Migrate from MSSQL to SQLite (Schema & Data)
```bash
python main.py -s mssql -t sqlite --schema --data \
    --mssql-host "localhost\SQLEXPRESS" \
    --mssql-db "MyLegacyDB" \
    --trusted \
    --sqlite-path "./output/migrated_db.db"
```

### 2. Migrate from SQLite to MSSQL (Data Only with SQL Auth)
```bash
python main.py -s sqlite -t mssql --data \
    --sqlite-path "./source/app_data.db" \
    --mssql-host "192.168.1.100" \
    --mssql-db "ProductionDB" \
    --mssql-user "sa" \
    --mssql-pass "SuperSecret123"
```

### Options Flag Reference
* `-s, --source`: Source database engine (`mssql` or `sqlite`)
* `-t, --target`: Target database engine (`mssql` or `sqlite`)
* `--schema`: Flag to migrate schema structure (DDL)
* `--data`: Flag to migrate data rows (DML)
* `--trusted`: Flag to use Windows Authentication for SQL Server

-----

## ⚖️ License

Bantu is free and open-source software licensed under the **Apache License 2.0**. You are free to use, modify, distribute, and sell this software, provided that you include the original copyright notice and state any significant changes made to the code. See the `LICENSE` file for details.

-----

## ❤️ Support the Project

Bantu is developed and maintained by an independent developer (DeponesLabs). If you find this tool useful for your production migrations and want to support its continued development (like the upcoming PostgreSQL and DuckDB engines), please consider making a donation\!

\<a href="https://github.com/sponsors/berkacunas"\>
\<img src="https://img.shields.io/badge/Sponsor-GitHub-pink?style=for-the-badge\&logo=github-sponsors" height="50" alt="Sponsor on GitHub"\>
\</a\>

\<a href="https://www.buymeacoffee.com/depones" target="\_blank"\>\<img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px \!important;width: 217px \!important;" \>\</a\>

----

*Bantu is Copyright (C) 2025-2026 Berk Acunaş, and is licensed under the Apache License 2.0. The full license text is available in the [LICENSE](LICENSE) file.*
