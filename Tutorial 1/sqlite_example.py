"""
Intro to SQLite in Python + Pretty Printing with tabulate

SQLite is a lightweight, file-based database engine that comes built into Python.
We use the built-in 'sqlite3' module to work with it, and the 'tabulate' package
to print query results in a readable table.

This example:
1) Connects to (or creates) a database file
2) Creates a 'properties' table
3) Inserts data
4) Runs a few updates/deletes
5) Prints the table after each modification using tabulate
"""

import sqlite3
from tabulate import tabulate  # pip install tabulate


def print_table(cursor, title=None, table_name="properties"):
    """
    Pretty-print the contents of a table using tabulate.
    NOTE: table_name is used directly in SQL here because it's a trusted identifier.
    Do NOT pass untrusted user input as table_name.
    """
    if title:
        print(f"\n{title}")
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    headers = [desc[0] for desc in cursor.description]
    if rows:
        print(tabulate(rows, headers=headers, tablefmt="grid"))
    else:
        print("(table is empty)")



if __name__ == "__main__":
    # 1. Connect to (or create) a database file
    #    If 'example.db' does not exist, SQLite will create it.
    #    Think of this as "opening" or "making" a spreadsheet file to store data.
    conn = sqlite3.connect("example.db")

    # 2. Create a cursor object — used to send SQL commands to the database
    cursor = conn.cursor()

    # 3. Create a table (if it doesn't already exist)
    #    In a database, a TABLE is like a spreadsheet.
    #    Each COLUMN defines a type of information we store (like "location" or "price_per_night"),
    #    and each ROW will be one record (one property) in the table.
    #    Here, we create a table named 'properties' with the following columns:
    #      - property_id: INTEGER, serves as the PRIMARY KEY (unique ID for each property)
    #      - location: TEXT (string) — where the property is located
    #      - type: TEXT (string) — type of property (e.g., "cabin", "apartment")
    #      - price_per_night: REAL (floating-point number) — nightly rental price
    #
    #    Example layout after inserting some data:
    #    ---------------------------------------------------------
    #    | property_id | location |   type   | price_per_night   |
    #    |-------------|----------|----------|-------------------|
    #    |      1      |  Banff   |  cabin   |       180.0        |
    #    |      2      | Toronto  | apartment|       120.0        |
    #    ---------------------------------------------------------
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS properties (
        property_id INTEGER PRIMARY KEY,
        location TEXT,
        type TEXT,
        price_per_night REAL
    )
    """)
    conn.commit()
    print_table(cursor, "After (potential) table creation:")

    # 4. (Optional) Clear existing rows so our demo always starts fresh
    cursor.execute("DELETE FROM properties")
    conn.commit()
    print_table(cursor, "After clearing existing rows (demo reset):")

    # 5. Insert some rows into the table
    #    Each INSERT adds one ROW (record) to the table.
    #    The VALUES (?, ?, ?) part is a placeholder pattern — the question marks
    #    get replaced by actual values provided in the tuple argument.
    cursor.execute("""
    INSERT INTO properties (location, type, price_per_night)
    VALUES (?, ?, ?)
    """, ("Banff", "cabin", 180.0))
    conn.commit()
    print_table(cursor, "After inserting Banff:")

    cursor.execute("""
    INSERT INTO properties (location, type, price_per_night)
    VALUES (?, ?, ?)
    """, ("Toronto", "apartment", 120.0))
    conn.commit()
    print_table(cursor, "After inserting Toronto:")

    # 6. Query (read from) the table
    #    SELECT * means "get all columns for all rows".
    #    The result will be a list of tuples, where each tuple is one row from the table.
    cursor.execute("SELECT * FROM properties")
    rows = cursor.fetchall()
    print("\nQuery result (raw tuples):")
    print(rows)  # Example: [(1, 'Banff', 'cabin', 180.0), (2, 'Toronto', 'apartment', 120.0)]

    # For a nicer view, we can also use our helper function:
    print_table(cursor, "Current full table after initial inserts:")

    # 7. Example UPDATE: modify existing data
    #    Here we change Toronto's nightly price from 120.0 to 130.0
    cursor.execute("""
    UPDATE properties
    SET price_per_night = ?
    WHERE location = ?
    """, (130.0, "Toronto"))
    conn.commit()
    print_table(cursor, "After updating Toronto price to 130.0:")

    # 8. Example DELETE: remove a row
    #    Here we delete the property where location is "Banff"
    cursor.execute("""
    DELETE FROM properties
    WHERE location = ?
    """, ("Banff",))
    conn.commit()
    print_table(cursor, "After deleting Banff:")

    # 9. Query with a WHERE clause (filter results)
    #    Here we only want properties where price_per_night < 150.0
    #    The ? is a placeholder in a parameterized query — this prevents SQL injection
    #    and automatically escapes values. We pass (150.0,) as a tuple to fill in the ?.
    cursor.execute("""
    SELECT property_id, location, type, price_per_night
    FROM properties
    WHERE price_per_night < ?
    """, (150.0,))  # parameter must be in a tuple, hence the comma

    # Get all matching rows from the query result.
    # fetchall() returns a list of tuples — each tuple is one row.
    filtered_rows = cursor.fetchall()

    # Get the column names from the query result.
    # cursor.description is a sequence where each item corresponds to a column,
    # and description[0] is the column's name.
    filtered_headers = [desc[0] for desc in cursor.description]

    # Display the filtered results
    print("\nProperties under $150/night:")
    if filtered_rows:
        # tabulate() prints rows in a table format with headers
        print(tabulate(filtered_rows, headers=filtered_headers, tablefmt="grid"))
    else:
        # If no rows matched the condition, print a friendly message
        print("(no rows match)")

    # 10. Always close the connection when done to free resources
    conn.close()