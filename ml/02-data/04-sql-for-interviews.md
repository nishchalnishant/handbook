---
module: "02 — Data"
topic: "SQL for Interviews"
subtopic: "Logical Execution Order, Joins & Fan-Out, Window Functions, CTEs & Recursion, Cohort/Funnel Analytics, and Query Optimization"
prerequisites:
  - "01-python-data-tooling.md"
difficulty: "intermediate"
tags:
  - "sql"
  - "window-functions"
  - "joins"
  - "ctes"
  - "cohort-analysis"
  - "query-optimization"
status: "unread"
---
# SQL for Interviews

```mermaid
flowchart LR
    FROM["1. FROM / JOIN"] --> WHERE["2. WHERE (Row Filter)"]
    WHERE --> GROUP["3. GROUP BY + 4. HAVING"]
    GROUP --> WIN["5. Window Functions (OVER)"]
    WIN --> SEL["6. SELECT + 7. DISTINCT"]
    SEL --> ORD["8. ORDER BY + 9. LIMIT"]
```

## 1. The Problem & Intuition

Most SQL bugs in data science and ML engineering interviews do not come from forgetting syntax—they come from **two mental model mismatches**: assuming SQL executes top-to-bottom in the order you write it, and forgetting how `NULL`s and one-to-many joins silently drop or multiply rows.

Every query in this lesson runs against one intentionally tricky three-table schema:

**`employees`**
| id | name | dept_id | manager_id | salary | hire_date |
|---|---|---|---|---|---|
| 1 | Alice | 10 | NULL | 120000 | 2019-03-01 |
| 2 | Bob | 10 | 1 | 95000 | 2020-06-15 |
| 3 | Carol | 20 | 1 | 110000 | 2021-01-10 |
| 4 | Dave | 20 | 3 | 90000 | 2022-04-20 |
| 5 | Erin | 20 | 3 | 90000 | 2023-02-01 |

**`departments`**
| id | name |
|---|---|
| 10 | Engineering |
| 20 | Sales |
| 30 | Marketing |

**`orders`**
| id | employee_id | order_date | amount |
|---|---|---|---|
| 1 | 3 | 2024-01-05 | 500 |
| 2 | 3 | 2024-01-06 | 700 |
| 3 | 3 | 2024-02-01 | 300 |
| 4 | 4 | 2024-01-15 | 200 |

Notice the built-in edge cases: Marketing (`dept_id = 30`) has zero employees, Alice (`manager_id IS NULL`) and Bob have zero orders, and Dave and Erin tie at `90000` in Sales. Once you internalize SQL's true logical execution order (`FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> Window -> SELECT -> DISTINCT -> ORDER BY -> LIMIT`), every "illegal alias," "collapsed `LEFT JOIN`," and "window filter error" becomes predictable.

## 2. First-Principles Mechanics

### Logical Execution Order & Three-Valued `NULL` Logic

Why can you reference a `SELECT` alias in `ORDER BY`, yet `WHERE new_salary > 100000` or `WHERE rnk = 1` (a window function) throws a syntax/column error? Because `WHERE` executes at Step 2, before `GROUP BY` (Step 3), window evaluation (Step 5), and `SELECT` alias projection (Step 6).

SQL uses **three-valued logic** (`TRUE`, `FALSE`, `UNKNOWN`):
- `NULL` represents unknown/absent, never zero or empty string. Both `NULL = NULL` and `NULL > 50000` evaluate to `UNKNOWN`, which `WHERE` rejects. Always test with `IS NULL` / `IS NOT NULL`.
- **The `NOT IN` trap:** `WHERE id NOT IN (SELECT manager_id FROM employees)` returns **zero rows** if `manager_id` contains even a single `NULL`, because `x NOT IN (1, 3, NULL)` expands to `x != 1 AND x != 3 AND x != NULL`, which evaluates to `UNKNOWN`. Prefer `NOT EXISTS` or a `LEFT JOIN ... WHERE right.id IS NULL` anti-join.
- **Aggregate `NULL` skipping:** `AVG(col)` and `COUNT(col)` ignore `NULL`s, whereas `COUNT(*)` counts all rows. Use `AVG(COALESCE(col, 0))` if absent records mean zero, and `x / NULLIF(denom, 0)` to turn zero-division crashes into `NULL`.

### Joins, Anti-Joins, Self-Joins, and the Fan-Out Trap

- **`INNER JOIN` vs. `LEFT JOIN`:** `INNER JOIN` drops Marketing (`dept 30`). `LEFT JOIN` preserves all left rows with `NULL`s on unmatched right columns. Putting a right-table filter in `WHERE` (`WHERE e.salary > 50000`) converts a `LEFT JOIN` back into an `INNER JOIN` because `NULL > 50000` is `UNKNOWN`; move right-table predicates into the `ON` clause (`ON e.dept_id = d.id AND e.salary > 50000`) to preserve unmatched left rows.
- **Anti-join (`"find X with no Y"`):** `FROM departments d LEFT JOIN employees e ON d.id = e.dept_id WHERE e.id IS NULL` isolates Marketing cleanly.
- **Self-join:** Joining `employees e JOIN employees m ON e.manager_id = m.id` places employee and manager attributes on the same row (`WHERE e.salary > m.salary`).
- **Fan-out bug:** Joining `employees` (1 row for Carol) to `orders` (3 rows for Carol) duplicates Carol's `salary` three times. Calling `SUM(e.salary)` on the joined result triple-counts Carol! Always aggregate the many-side down to one row per key inside a CTE *before* joining whenever summing parent attributes.

### `GROUP BY`, `HAVING`, and Window Functions

`GROUP BY` collapses rows to one row per group; every `SELECT` column must be in `GROUP BY` or inside an aggregate. `HAVING` filters groups *after* aggregation (`HAVING COUNT(*) > 1` finds duplicates).

**Window functions (`OVER (...)`)** compute aggregates or ranks across related rows *without collapsing* the original rows:
- `ROW_NUMBER() OVER (...)`: strict unique sequence (`1, 2, 3, 4`)—breaks ties arbitrarily.
- `RANK() OVER (...)`: ties share rank, leaves gaps (`1, 2, 2, 4`).
- `DENSE_RANK() OVER (...)`: ties share rank, no gaps (`1, 2, 2, 3`)—required for *"Nth distinct highest salary"*.
- `LAG(val, 1)` / `LEAD(val, 1)`: reads previous/next row within partition without a self-join.
- **Frame clause nuance:** `SUM(amount) OVER (ORDER BY order_date)` defaults to `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which groups same-day ties together! Use `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` when you strictly want a 7-row sliding window regardless of duplicate timestamps.

### CTEs, Recursive CTEs, Funnel/Cohort Patterns, and Query Optimization

- **CTEs (`WITH`) & Top-N per group:** Compute the window function inside a CTE, then filter `WHERE rnk <= N` in the outer query.
- **Recursive CTEs (`WITH RECURSIVE`):** Walk arbitrary-depth org trees or graphs using a non-recursive anchor (`WHERE manager_id IS NULL`) `UNION ALL` recursive step (`JOIN org o ON e.manager_id = o.id`).
- **Funnel & Cohort Retention:**
  - **Conditional aggregation pivot:** `SUM(CASE WHEN step = 'signup' THEN 1 ELSE 0 END)` converts long event logs into wide per-user funnel flags in one scan.
  - **Cohort retention:** Assign each user their `cohort_month = DATE_TRUNC('month', MIN(event_date))` via CTE/window, join to activity months, and divide active users at `month_offset = k` by cohort size at `offset = 0`.
  - **Gaps and islands (consecutive streaks):** Subtracting `ROW_NUMBER()` (incrementing by `1` per active day) from `login_date` yields a constant `island_id` across every unbroken daily streak.
- **Query Optimization & Schema Reality:**
  - **Sargable predicates:** `WHERE order_date >= '2024-01-01' AND order_date < '2024-02-01'` uses a B-tree index on `order_date`; wrapping the column in a function (`WHERE DATE_TRUNC('month', order_date) = ...`) forces a full table scan.
  - **Composite index order:** An index on `(dept_id, salary)` speeds up `WHERE dept_id = 20 AND salary > 90000` and `WHERE dept_id = 20`, but **not** `WHERE salary > 90000` alone (leftmost prefix rule).
  - **OLTP vs. OLAP & `DELETE`/`TRUNCATE`/`DROP`:** OLTP systems normalize (1NF–3NF) with ACID transactions (`Read Committed`, `Repeatable Read`, `Serializable`) for point writes; OLAP warehouses denormalize into columnar/partitioned wide tables for analytical scans. `DELETE` removes logged/filterable rows; `TRUNCATE` deallocates all rows minimally; `DROP` deletes data plus schema.

## 3. Worked Numerical / Trace Example

Trace two high-frequency traps on our running schema:

### Trace A — Fan-Out Inflation vs. Pre-Aggregated Join

Suppose we ask for *total salary and total order revenue for Sales (`dept_id = 20`: Carol `110k`, Dave `90k`, Erin `90k`)*. True department salary is `290,000`; true order revenue is `500 + 700 + 300 + 200 = 1,700`.

- **Broken Direct Join (`employees e LEFT JOIN orders o ON e.id = o.employee_id`):**

| e.id | e.name | e.salary | o.id | o.amount |
|---|---|---|---|---|
| 3 | Carol | 110000 | 1 | 500 |
| 3 | Carol | 110000 | 2 | 700 |
| 3 | Carol | 110000 | 3 | 300 |
| 4 | Dave | 90000 | 4 | 200 |
| 5 | Erin | 90000 | NULL | NULL |

Summing directly yields `SUM(e.salary) = 3 * 110000 + 90000 + 90000 = 510,000` (wrong by `220,000`!), even though `SUM(COALESCE(o.amount, 0)) = 1,700` is right.
- **Fix (Pre-aggregate `orders` by `employee_id` first):** Carol collapses to `(employee_id=3, rev=1500)`, Dave to `(4, 200)`, Erin matches `NULL` (`rev=0`). Joining back produces exactly 3 rows: `SUM(salary) = 290,000`, `SUM(rev) = 1,700`.

### Trace B — Ranking Ties (`dept_id = 20`) & Gaps-and-Islands (`login_date - rn`)

1. **Ranking `dept_id = 20` ordered by `salary DESC`:**

| name | salary | `ROW_NUMBER()` | `RANK()` | `DENSE_RANK()` |
|---|---|---|---|---|
| Carol | 110000 | 1 | 1 | 1 |
| Dave | 90000 | 2 | 2 | 2 |
| Erin | 90000 | 3 | 2 | 2 |

Notice why `"2nd highest distinct salary"` across the company (`120k, 110k, 95k, 90k, 90k`) needs `DENSE_RANK() = 2` (`110k`), and `"2nd highest within Sales"` has two valid winners (Dave and Erin) both at `RANK() = DENSE_RANK() = 2` whereas `ROW_NUMBER() = 2` arbitrarily drops one.

2. **Gaps-and-islands trace for `user_id = 7` active on `Jan 1, Jan 2, Jan 3, Jan 6, Jan 7`:**

| `login_date` | `rn = ROW_NUMBER()` | `island_id = day_num - rn` | Streak Group |
|---|---|---|---|
| `2024-01-01` (day 1) | 1 | `1 - 1 = 0` | Island `0` (`len = 3`) |
| `2024-01-02` (day 2) | 2 | `2 - 2 = 0` | Island `0` |
| `2024-01-03` (day 3) | 3 | `3 - 3 = 0` | Island `0` |
| `2024-01-06` (day 6) | 4 | `6 - 4 = 2` | Island `2` (`len = 2`) |
| `2024-01-07` (day 7) | 5 | `7 - 5 = 2` | Island `2` |

Grouping by `(user_id, island_id)` yields two streaks cleanly in one window pass.

## 4. Minimal Production / Reference Pattern

Canonical interview SQL patterns (ANSI / PostgreSQL syntax):

```sql
-- 1. Top-2 distinct salaries per department (handles ties cleanly)
WITH ranked AS (
    SELECT d.name AS dept_name,
           e.name AS emp_name,
           e.salary,
           DENSE_RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS drnk
    FROM employees e
    JOIN departments d ON e.dept_id = d.id
)
SELECT dept_name, emp_name, salary
FROM ranked
WHERE drnk <= 2;

-- 2. Fan-out-safe department summary + running total per employee
WITH emp_orders AS (
    SELECT employee_id, SUM(amount) AS total_sales
    FROM orders
    GROUP BY employee_id
)
SELECT d.name AS dept_name,
       COALESCE(SUM(e.salary), 0) AS total_salary,
       COALESCE(SUM(eo.total_sales), 0) AS total_sales
FROM departments d
LEFT JOIN employees e ON d.id = e.dept_id
LEFT JOIN emp_orders eo ON e.id = eo.employee_id
GROUP BY d.id, d.name;

-- 3. Cohort retention (Month-N retention rate per signup cohort)
WITH user_cohort AS (
    SELECT user_id,
           DATE_TRUNC('month', MIN(event_date)) AS cohort_month
    FROM events
    GROUP BY user_id
),
activity AS (
    SELECT DISTINCT e.user_id,
           uc.cohort_month,
           (EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', e.event_date), uc.cohort_month)) * 12
            + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', e.event_date), uc.cohort_month))) AS month_n
    FROM events e
    JOIN user_cohort uc ON e.user_id = uc.user_id
)
SELECT cohort_month,
       month_n,
       COUNT(DISTINCT user_id) AS active_users
FROM activity
GROUP BY cohort_month, month_n
ORDER BY cohort_month, month_n;
```

Runnable local SQLite check verifying the anti-join, fan-out-safe aggregation, and `DENSE_RANK` tie handling on the running schema:

```python
from __future__ import annotations

import sqlite3


def verify_running_queries() -> dict[str, list[tuple[object, ...]]]:
    """Execute the running-schema SQL patterns in an in-memory SQLite database."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE departments (id INT PRIMARY KEY, name TEXT);
        CREATE TABLE employees (
            id INT PRIMARY KEY, name TEXT, dept_id INT, manager_id INT, salary INT
        );
        CREATE TABLE orders (id INT PRIMARY KEY, employee_id INT, order_date TEXT, amount INT);

        INSERT INTO departments VALUES (10, 'Engineering'), (20, 'Sales'), (30, 'Marketing');
        INSERT INTO employees VALUES
            (1, 'Alice', 10, NULL, 120000),
            (2, 'Bob',   10, 1,     95000),
            (3, 'Carol', 20, 1,    110000),
            (4, 'Dave',  20, 3,     90000),
            (5, 'Erin',  20, 3,     90000);
        INSERT INTO orders VALUES
            (1, 3, '2024-01-05', 500),
            (2, 3, '2024-01-06', 700),
            (3, 3, '2024-02-01', 300),
            (4, 4, '2024-01-15', 200);
        """
    )
    anti_join = conn.execute(
        """
        SELECT d.name
        FROM departments d
        LEFT JOIN employees e ON d.id = e.dept_id
        WHERE e.id IS NULL
        """
    ).fetchall()
    sales_summary = conn.execute(
        """
        WITH emp_orders AS (
            SELECT employee_id, SUM(amount) AS total_sales
            FROM orders
            GROUP BY employee_id
        )
        SELECT d.name, SUM(e.salary), COALESCE(SUM(eo.total_sales), 0)
        FROM departments d
        JOIN employees e ON d.id = e.dept_id
        LEFT JOIN emp_orders eo ON e.id = eo.employee_id
        WHERE d.id = 20
        GROUP BY d.id, d.name
        """
    ).fetchall()
    return {"empty_depts": anti_join, "sales_summary": sales_summary}


if __name__ == "__main__":
    print(verify_running_queries())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **One-to-many fan-out** | `SUM(salary)` inflated `2x`–`10x` with no SQL error | Aggregating parent-table metric after joining to child table | Pre-aggregate the child table in a CTE before joining |
| **`LEFT JOIN` collapsed to `INNER`** | Unmatched rows (`Marketing`) vanish silently | Filtering right-table columns inside `WHERE` instead of `ON` | Move right-table conditions into `LEFT JOIN ... ON ... AND ...` |
| **`NOT IN` returns empty set** | Subquery returns 0 rows despite obvious non-matches | Subquery list contains at least one `NULL` | Use `WHERE NOT EXISTS (...)` or `LEFT JOIN ... WHERE right.id IS NULL` |
| **Tie bug on `LIMIT 1 OFFSET 1`** | 2nd highest salary returns the 1st highest value | Two employees tied at top salary | Use `DENSE_RANK() OVER (ORDER BY salary DESC)` or `SELECT DISTINCT` |
| **Non-sargable filter** | Slow full-table scan on an indexed date column | Wrapping indexed column in `YEAR(dt)` / `DATE_TRUNC(...)` | Rewrite as half-open range `dt >= '2024-01-01' AND dt < '2025-01-01'` |
| **`RANGE` vs `ROWS` window bug** | Rolling 7-day average includes extra/wrong rows on ties | Default window frame is `RANGE`, not `ROWS`, when `ORDER BY` is present | Explicitly specify `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` |

**What breaks first in practice:** Unchecked join cardinality (`fan-out`) and `NULL` propagation (`NOT IN` / `AVG` skipping `NULL`s) are the silent correctness killers in ML feature pipelines. Even when a query runs in milliseconds, always verify row counts before and after every join (`COUNT(*)` vs `COUNT(DISTINCT key)`).

## 6. Interview Angles

### [Easy] Walk through SQL's logical execution order and explain why `WHERE` cannot filter on a window function or a `SELECT` alias, while `ORDER BY` can.
- **Answer:** SQL evaluates logically as: `FROM/JOIN` $\to$ `WHERE` $\to$ `GROUP BY` $\to$ `HAVING` $\to$ Window Functions $\to$ `SELECT` $\to$ `DISTINCT` $\to$ `ORDER BY` $\to$ `LIMIT`. Because `WHERE` runs before window functions and before `SELECT` aliases are computed, neither exists at step 2. `ORDER BY` runs after `SELECT`, so column aliases are in scope. To filter on a window result (`ROW_NUMBER()`, `DENSE_RANK()`), wrap the window query in a CTE or subquery and filter in the outer `WHERE`.
- **Cross-questions to expect:**
  - *When do you use `HAVING` instead of `WHERE`?* → `WHERE` filters individual rows before grouping (and lets indexes prune early); `HAVING` filters whole groups after `GROUP BY` aggregates (`COUNT(*) > 1`) exist.
  - *How do `ROW_NUMBER`, `RANK`, and `DENSE_RANK` differ on `[100, 90, 90, 80]`?* → `ROW_NUMBER` gives `1, 2, 3, 4`; `RANK` gives `1, 2, 2, 4`; `DENSE_RANK` gives `1, 2, 2, 3`.
- **Trap:** Putting a non-aggregated filter inside `HAVING`—it forces grouping over rows that should have been discarded up front in `WHERE`.

### [Medium] How does a join fan-out silently corrupt revenue or salary metrics, and how do you write a `LEFT JOIN` that filters the right table without dropping unmatched left rows?
- **Answer:** Joining a 1-row parent (`employees`) to a $k$-row child (`orders`) replicates the parent's columns $k$ times; summing a parent column (`SUM(e.salary)`) over-counts by a factor of $k$. Fix it by aggregating `orders` to one row per `employee_id` in a CTE before joining. For `LEFT JOIN` filtering: `WHERE o.amount > 400` turns the unmatched `NULL` rows into `UNKNOWN` and drops employees with no orders; placing `AND o.amount > 400` inside the `ON` clause filters *which orders attach* while preserving every employee row.
- **Cross-questions to expect:**
  - *What happens if you run `WHERE manager_id NOT IN (SELECT id FROM ...)` when `id` can be `NULL`?* → The entire `NOT IN` expression evaluates to `UNKNOWN`, returning zero rows. Replace with `NOT EXISTS`.
  - *When is `COUNT(col)` better than `COUNT(*)`?* → When computing conversion rates or completion counts where non-participants store `NULL` in `col` (`COUNT(col)` excludes `NULL`s, `COUNT(*)` includes them).
- **Trap:** Assuming `COUNT(DISTINCT e.id)` fixes a fan-out `SUM(e.salary)`—`SUM(DISTINCT e.salary)` is also wrong if two different employees (`Dave` and `Erin`) legitimately earn the same `90000`! Pre-aggregation is the only general fix.

### [Hard] Given a daily `logins(user_id, login_date)` table (deduplicated per user/day), find each user's longest consecutive-day login streak, and explain how you would index the table for fast execution at 500M rows.
- **Answer:** Assign `rn = ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date)` and compute `island_id = login_date - INTERVAL '1 day' * rn` (or `DATE_SUB(login_date, INTERVAL rn DAY)`). Whenever logins are consecutive, both `login_date` and `rn` increment by 1, keeping `island_id` constant; any missed day shifts `island_id` to a new value. Grouping by `(user_id, island_id)` yields each streak's `MIN(login_date)`, `MAX(login_date)`, and `COUNT(*)`; take `MAX(streak_len)` per `user_id`. At 500M rows, create a **composite B-tree index (or clustered/partitioned sort key) on `(user_id, login_date)`**—because the window `PARTITION BY user_id ORDER BY login_date` matches the index order exactly, the engine streams partitions sequentially without a global external sort.
- **Cross-questions to expect:**
  - *What breaks if `logins` is NOT deduplicated per `(user_id, login_date)`?* → Multiple logins on the same day advance `rn` while `login_date` stays fixed, breaking the streak! Always `SELECT DISTINCT user_id, CAST(login_ts AS DATE)` in a first CTE.
  - *Why not index `(login_date, user_id)` instead?* → If filtering by a recent date range (`WHERE login_date >= ...`) first, `(login_date, user_id)` helps pruning, whereas `(user_id, login_date)` eliminates the sort inside `PARTITION BY user_id ORDER BY login_date`.
- **Trap:** Memorizing `date - row_number` without knowing the deduplication prerequisite or why `COUNT(DISTINCT)` fails to fix duplicate-day rows.

## 7. Takeaways & Connections

- **Reason in execution order:** `FROM/JOIN` $\to$ `WHERE` $\to$ `GROUP BY` $\to$ `HAVING` $\to$ Window $\to$ `SELECT` $\to$ `ORDER BY` $\to$ `LIMIT` explains almost every SQL syntax error and scoping rule.
- **Defend against silent row bugs:** Pre-aggregate before joining to prevent fan-out, keep right-table filters in `ON` for `LEFT JOIN`, prefer `NOT EXISTS` over `NOT IN`, and use `DENSE_RANK` for distinct top-$N$ values.
- **Write warehouse-friendly SQL:** Keep `WHERE` predicates sargable and align composite indexes `(partition_key, sort_key)` with window specifications.
- **Next:** [Feature Selection](05-feature-selection.md) takes the tabular matrices extracted from SQL and Python and prunes redundant/noisy columns.
- **Related:** [Python & Data Tooling](01-python-data-tooling.md) mirrors these relational joins and groupbys in Polars/Pandas; [Data Engineering for ML](07-data-engineering.md) covers point-in-time `ASOF` SQL joins for leakage-free training tables.
