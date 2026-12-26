"""Clean the filings and load them into a SQLite database."""

import os
import sqlite3

from sponsor_finder import ALL_LEVELS, build_employers, load_clean_filings

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def build_database(filings, path=":memory:"):
    """Create the tables, load the filings and return the open connection."""
    connection = sqlite3.connect(path)
    with open(os.path.join(ROOT, "sql", "schema.sql"), encoding="utf-8") as file:
        connection.executescript(file.read())

    ids = {}
    for number, employer in enumerate(build_employers(filings).values(), start=1):
        ids[employer.name] = number
        connection.execute("INSERT INTO employers VALUES (?, ?, ?, ?)",
                           (number, employer.name, employer.display_name(), int(employer.is_lottery_exempt())))

    rows = []
    for filing in filings:
        level = filing["level"] if filing["level"] in ALL_LEVELS else None
        rows.append((ids[filing["employer"]], filing["family"], filing["title"], filing["city"], filing["state"],
                     float(filing["wage"]), level, int(filing["new_hires"] > 0)))
    connection.executemany(
        "INSERT INTO filings (employer_id, family, title, city, state, wage, wage_level, is_new_hire) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
    connection.commit()
    return connection


def read_queries():
    """Return the queries in sql/analysis.sql as a dictionary of name -> SQL."""
    queries = {}
    with open(os.path.join(ROOT, "sql", "analysis.sql"), encoding="utf-8") as file:
        for block in file.read().split("-- name: ")[1:]:
            name, sql = block.split("\n", 1)
            queries[name.strip()] = sql
    return queries


def print_query(connection, name, sql):
    """Run one query and print it as a small table."""
    cursor = connection.execute(sql)
    titles = [column[0] for column in cursor.description]
    rows = [[f"{v:,}" if isinstance(v, (int, float)) else str(v)[:44] for v in row] for row in cursor]
    widths = [max(len(titles[i]), *(len(row[i]) for row in rows)) for i in range(len(titles))]
    print(f"\n{name}")
    print("  ".join(title.ljust(width) for title, width in zip(titles, widths)))
    for row in rows:
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)))


if __name__ == "__main__":
    kept, skipped = load_clean_filings(os.path.join(ROOT, "data"))
    path = os.path.join(ROOT, "data", "sponsors.db")
    database = build_database(kept, path)
    print(f"Saved {len(kept):,} filings to data/sponsors.db")
    for query_name, query in read_queries().items():
        print_query(database, query_name, query)
