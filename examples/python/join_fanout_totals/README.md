# join_fanout_totals

**Author: Sandeep Belgavi**

Companion to the guide *Joining Two Child Tables Multiplies Both Totals in SQL* on aicassindra.com
(https://aicassindra.com/blogs/databases/sql_join_two_child_tables_inflates_sums.html).

`totals.py` adds up order lines and payments per order with five queries and prints them next to the totals computed in Python. One more query names the orders that the double join counts wrongly. SQLite runs everything; PostgreSQL is optional.

Files: totals.py, test_totals.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The PostgreSQL part needs psycopg 3.2.10 and a database; recorded on PostgreSQL 18.4. It uses temporary tables only.

## Run

```
python totals.py
python -m unittest -v
python -m pip install -r requirements.txt
export DATABASE_URL="host=127.0.0.1 port=5432 user=postgres dbname=lab"
python totals.py
python -m unittest -v
```

## Expected output

```
order, lines total, paid total
truth           [(1, 2500, 2500), (2, 1800, 1800), (3, 700, 0), (4, 1500, 1500)]
two joins       [(1, 5000, 7500), (2, 1800, 3600), (4, 3000, 1500)]
left joins      [(1, 5000, 7500), (2, 1800, 3600), (3, 700, None), (4, 3000, 1500)]
sum(distinct)   [(1, 2500, 1250), (2, 900, 1800), (3, 700, None), (4, 1500, 1500)]
aggregate first [(1, 2500, 2500), (2, 1800, 1800), (3, 700, 0), (4, 1500, 1500)]
union all       [(1, 2500, 2500), (2, 1800, 1800), (3, 700, 0), (4, 1500, 1500)]
fan-out check   [(1, 6, 3, 2), (2, 2, 2, 1), (4, 2, 1, 2)]
PostgreSQL gives the same rows: True
Aggregate (actual rows=1.00 loops=1)
  ->  Merge Join (actual rows=1000000.00 loops=1)
        Merge Cond: (p.order_id = l.order_id)
        ->  Sort (actual rows=500.00 loops=1)
              Sort Key: p.order_id
              Sort Method: quicksort  Memory: 36kB
              ->  Seq Scan on big_p p (actual rows=500.00 loops=1)
        ->  Sort (actual rows=999501.00 loops=1)
              Sort Key: l.order_id
              Sort Method: quicksort  Memory: 95kB
              ->  Seq Scan on big_l l (actual rows=2000.00 loops=1)
```

## Tests

Six tests: each total is multiplied by the other count, the unpaid order disappears, distinct loses equal amounts, both repairs match, the check names exactly the wrong orders, and PostgreSQL agrees. The last one is skipped without DATABASE_URL.

## Limitations

- Amounts are integer cents in one currency.
- The row count of one million is a constructed order with 2,000 lines and 500 payments.
- Window functions and LATERAL joins are not shown.
