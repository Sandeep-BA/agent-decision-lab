"""Retry MERGE on a unique violation at the unit-of-work boundary. Author: Sandeep Belgavi."""
MERGE_SQL = ("MERGE INTO book_stock AS s USING (VALUES (%s, %s)) AS v(isbn, qty) ON s.isbn = v.isbn "
             "WHEN MATCHED THEN UPDATE SET qty = s.qty + v.qty "
             "WHEN NOT MATCHED THEN INSERT (isbn, qty) VALUES (v.isbn, v.qty)")


class UniqueViolation(Exception):
    sqlstate = "23505"


def add_stock(conn, isbn, qty, attempts=3, unique_violation=UniqueViolation):
    for attempt in range(attempts):
        try:
            with conn.transaction():
                conn.execute(MERGE_SQL, (isbn, qty))
            return attempt + 1
        except unique_violation:
            if attempt == attempts - 1:
                raise
