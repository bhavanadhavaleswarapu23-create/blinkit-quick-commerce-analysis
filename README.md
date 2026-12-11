**Blinkit Quick-Commerce Delivery Bottleneck Diagnosis**  
**MASAI Capstone Project-1** · synthetic data (seeded generator, no figure is a real company figure)

> **Executive summary.** Across 4,947 orders in eight weeks, 76.7% were delivered inside the 10-minute promise (Mumbai 74.3%, Bengaluru 78.9%). The slowdown is concentrated, not general: three (cluster, day-part) cells hold 659 of 4,947 orders (13.3%) but 468 of 1,155 late orders (40.5%). **Andheri-Bandra West / Evening** (9.2% compliant) and **Koramangala-HSR / Afternoon** (59.8%) are slowed inside the store (picking), the latter by Fresh Produce; **Whitefield-Marathahalli / Morning** (23.8%) is slowed on the rider's journey. Fixing all three to the level of the other orders (84.0%) would recover about **363 late orders** over the eight weeks. A decline of 10 to 11 points between weeks 1–2 and 7–8 remains in both cities outside these cells (H3 rejected), so the three fixes will not be the whole answer.

**Contents:** [Setup and reproduction](#setup-and-reproduction) · [Part A](#part-a) · [Part B output](#part-b-output) · [Part C](#part-c) · [D1 — Diagnosis](#d1--diagnosis) · [D2 — Dashboard specification](#d2--dashboard-specification) · [D3 — Prioritised fixes](#d3--prioritised-fixes)

# Setup and reproduction

| Item | Value |
|---|---|
| Python | 3.9 or newer (standard library only) |
| MySQL | 8.0 or later (Community Server), used through MySQL Workbench |
| Third-party Python libraries | none |
| Database | `blinkit_ops` (created by `schema.sql`) |

Repository files: `README.md`, `generate_data.py` (unchanged, as supplied), `load_data.sql` (written by `generate_data.py`, not edited), `schema.sql`, `queries.sql`, `analysis.py`.

Order in which the files were run:

1. `python generate_data.py` writes `load_data.sql` and prints the table counts.
2. `schema.sql` in MySQL Workbench (creates `blinkit_ops` and the four tables).
3. `load_data.sql` in the same session (or with `blinkit_ops` as the default schema).
4. `queries.sql` (Part C and D1-H2 queries; Part A validation queries were executed separately in MySQL Workbench).
5. `python analysis.py` (Part B; needs `generate_data.py` in the same folder).

Printed table counts from `generate_data.py` (matches the Self-check):

```text
{'clusters': 8, 'dark_stores': 17, 'categories': 6, 'orders': 4947}
```

Sums in the loaded `orders` table (matches the Self-check):

| SUM(delivery_minutes) | SUM(order_value_inr), ₹ |
|---|---|
| 45,822 | 1,826,582 |

# Part A

`schema.sql` creates `blinkit_ops` and exactly four tables, each with an `INT AUTO_INCREMENT` primary key and the specified types and NOT NULL rules. The three foreign keys are written as table-level clauses, each with `ON UPDATE CASCADE ON DELETE SET NULL`, so the three foreign-key columns are nullable:

| Foreign key | References |
|---|---|
| `dark_stores.cluster_id` | `clusters(cluster_id)` |
| `orders.store_id` | `dark_stores(store_id)` |
| `orders.category_id` | `categories(category_id)` |

**Validation summary**

| Check | Result |
|---|---|
| Rows loaded | 8 clusters, 17 dark stores, 6 categories, 4,947 orders |
| Total delivery minutes | 45,822 |
| Total order value | ₹1,826,582 |
| Orphan orders (store does not exist) | 0 |
| Dark stores with zero orders | exactly one: store 17, Thane East Pilot DS-17 |
| Transaction test (A5) | 4,947 orders before; 33 orders deleted inside the transaction (4,914 remaining); `ROLLBACK` restored 4,947 |

### A3 — Row counts and sums

```sql
-- A3
SELECT COUNT(*) AS clusters_rows FROM clusters;
SELECT COUNT(*) AS dark_stores_rows FROM dark_stores;
SELECT COUNT(*) AS categories_rows FROM categories;
SELECT COUNT(*) AS orders_rows FROM orders;
SELECT SUM(delivery_minutes) AS total_delivery_minutes, SUM(order_value_inr) AS total_order_value_inr FROM orders;
```

| table | rows | expected |
|---|---|---|
| clusters | 8 | 8 |
| dark_stores | 17 | 17 |
| categories | 6 | 6 |
| orders | 4,947 | 4,947 |

| total_delivery_minutes | total_order_value_inr (₹) |
|---|---|
| 45,822 | 1,826,582 |

All four counts and both sums equal the expected values (8, 17, 6 and 4,947 rows; 45,822 minutes and ₹1,826,582).

### A4a — Orders whose store does not exist

```sql
-- A4a
SELECT COUNT(*) AS orders_without_store
FROM orders o
LEFT JOIN dark_stores s ON o.store_id = s.store_id
WHERE s.store_id IS NULL;
```

| orders_without_store |
|---|
| 0 |

No order points to a missing store: there are zero orphan orders.

### A4b — Order count per store (`COUNT(orders.order_id)`)

```sql
-- A4b
SELECT s.store_id, s.store_name, COUNT(o.order_id) AS order_count
FROM dark_stores s
LEFT JOIN orders o ON o.store_id = s.store_id
GROUP BY s.store_id, s.store_name
ORDER BY order_count ASC, s.store_id;
```

| store_id | store_name | order_count |
|---|---|---|
| 17 | Thane East Pilot DS-17 | 0 |
| 16 | Bannerghatta DS-16 | 197 |
| 8 | Mulund DS-8 | 206 |
| 7 | Thane West DS-7 | 241 |
| 15 | Electronic City DS-15 | 242 |
| 6 | Nerul DS-6 | 267 |
| 3 | Colaba DS-3 | 284 |
| 14 | MG Road DS-14 | 308 |
| 12 | Marathahalli DS-12 | 309 |
| 5 | Vashi DS-5 | 322 |
| 4 | Worli DS-4 | 331 |
| 11 | Whitefield DS-11 | 337 |
| 1 | Andheri West DS-1 | 339 |
| 10 | HSR Layout DS-10 | 352 |
| 13 | Indiranagar DS-13 | 378 |
| 2 | Bandra West DS-2 | 413 |
| 9 | Koramangala DS-9 | 421 |

Exactly one store has zero orders: **store 17 (Thane East Pilot DS-17)**.

### A4c — Same query with `COUNT(*)`

```sql
-- A4c
SELECT s.store_id, s.store_name, COUNT(*) AS row_count
FROM dark_stores s
LEFT JOIN orders o ON o.store_id = s.store_id
GROUP BY s.store_id, s.store_name
ORDER BY row_count ASC, s.store_id;
```

First rows of the result (every other store shows the same count as in A4b):

| store_id | store_name | row_count |
|---|---|---|
| 17 | Thane East Pilot DS-17 | 1 |
| 16 | Bannerghatta DS-16 | 197 |

`COUNT(*)` counts rows, and the LEFT JOIN still returns one row for store 17 with every `orders` column set to NULL, so it reports 1. `COUNT(orders.order_id)` skips NULL values, so it ignores that placeholder row and correctly reports 0 orders.

### A5 — Transaction demonstration

```sql
-- A5
START TRANSACTION;
SELECT COUNT(*) AS store16_week8_orders FROM orders WHERE store_id = 16 AND order_week = 8;
DELETE FROM orders WHERE store_id = 16 AND order_week = 8;
SELECT COUNT(*) AS orders_after_delete FROM orders;
ROLLBACK;
SELECT COUNT(*) AS orders_after_rollback FROM orders;
```

| step | count |
|---|---|
| all orders before the transaction | 4,947 |
| orders of store 16 in week 8 (before the delete) | 33 |
| all orders after the `DELETE`, inside the transaction | 4,914 (4,947 − 33) |
| all orders after `ROLLBACK` | 4,947 |

The `DELETE` removed exactly the 33 store-16/week-8 orders, so the total fell by exactly that count to 4,914. The `ROLLBACK` undid the delete and restored the total to 4,947.

# Part B output

Full, unedited output of `python analysis.py` (core Python only; it starts with `from generate_data import build_dataset` and `data = build_dataset()`):

```text

========================================================================
TASK 1 - Day parts
========================================================================
day_part( 6) = Morning
day_part(10) = Morning
day_part(11) = Afternoon
day_part(15) = Afternoon
day_part(16) = Evening
day_part(20) = Evening
day_part(21) = Late night
day_part(23) = Late night
Orders whose stored day_part differs from day_part(order_hour): 0

========================================================================
TASK 2 - Look-ups and the store with no orders
========================================================================
Stores with no orders:
  store_id=17  store_name=Thane East Pilot DS-17  cluster=Thane-Mulund  city=Mumbai
Total number of orders loaded: 4947

========================================================================
TASK 3 - segment_stats on all orders
========================================================================
Raw tuple (n, compliance_pct, mean_delivery, std_dev, mode):
(4947, 76.6525166767738, 9.262583383869012, 2.0826807152961706, 9)
Rounded: (4947, 76.7, 9.26, 2.08, 9)
Orders where computed compliant flag disagrees with within_10_min: 0

========================================================================
TASK 4 - Segment tables
========================================================================

4a. By order_hour
order_hour                    orders compliance%   mean_min  std_dev  mode
--------------------------------------------------------------------------
6                                 61        77.0       8.95     1.79     9
7                                116        86.2       8.84     1.60    10
8                                291        77.0       9.27     2.02     9
9                                391        73.9       9.32     2.19     9
10                               222        76.6       9.35     2.04     9
11                               239        80.3       9.03     1.88     9
12                               320        79.7       9.09     1.91     8
13                               363        77.7       9.08     2.02     9
14                               226        84.1       9.05     1.88     9
15                               190        81.6       9.14     1.65     9
16                               255        75.3       9.45     2.37    10
17                               273        74.7       9.49     2.35     8
18                               428        72.9       9.41     2.23     9
19                               559        73.2       9.43     2.25     9
20                               446        74.7       9.39     2.22     8
21                               306        75.8       9.23     1.84     9
22                               170        82.9       8.99     1.77     9
23                                91        71.4       9.30     1.95     9

4b. By cluster
cluster_name                  orders compliance%   mean_min  std_dev  mode
--------------------------------------------------------------------------
Andheri-Bandra West              752        52.5      10.63     2.62    10
Electronic City-Bannerghatta     439        80.0       9.21     1.59     9
Indiranagar-CBD                  686        89.9       8.46     1.64     9
Koramangala-HSR                  773        78.3       9.13     2.01     8
Navi Mumbai                      589        82.9       9.01     1.60     9
South Mumbai                     615        92.0       8.27     1.62     8
Thane-Mulund                     447        75.2       9.32     1.90     9
Whitefield-Marathahalli          646        67.2       9.85     2.08     9

4c. By category
category_name                 orders compliance%   mean_min  std_dev  mode
--------------------------------------------------------------------------
Dairy and Eggs                   923        77.4       9.24     2.03     9
Fresh Produce                   1158        73.1       9.41     2.21     9
Home and Cleaning                552        77.0       9.36     2.08     9
Personal Care                    523        80.7       9.10     2.01     9
Snacks and Beverages            1012        78.3       9.11     2.09     9
Staples and Grains               779        76.0       9.31     1.96     9

4d. By day part
day_part                      orders compliance%   mean_min  std_dev  mode
--------------------------------------------------------------------------
Morning                         1081        76.8       9.24     2.04     9
Afternoon                       1338        80.3       9.08     1.90     9
Evening                         1961        73.9       9.43     2.27     9
Late night                       567        77.2       9.17     1.84     9

Among hours with at least 100 orders:
  Lowest compliance : hour 18 at 72.9%
  Highest compliance: hour 7 at 86.2%

========================================================================
TASK 5 - Cells and the three bottleneck patterns
========================================================================
All 32 cells (cluster_name, day_part):
cluster_name                 day_part     orders compliance%   mean_min  std_dev  mode  qualifies
-------------------------------------------------------------------------------------------------
Andheri-Bandra West          Morning         166        78.9       9.00     1.77     9  yes
Andheri-Bandra West          Afternoon       205        82.0       9.12     1.68    10  yes
Andheri-Bandra West          Evening         294         9.2      13.04     1.83    13  yes
Andheri-Bandra West          Late night       87        79.3       9.14     1.72     9  no
Electronic City-Bannerghatta Morning          79        82.3       9.22     1.65     9  no
Electronic City-Bannerghatta Afternoon       125        76.0       9.34     1.63     9  yes
Electronic City-Bannerghatta Evening         181        81.8       9.10     1.58     9  yes
Electronic City-Bannerghatta Late night       54        79.6       9.24     1.43     9  no
Indiranagar-CBD              Morning         156        92.3       8.29     1.54     8  yes
Indiranagar-CBD              Afternoon       177        91.0       8.55     1.62     9  yes
Indiranagar-CBD              Evening         271        89.7       8.45     1.66     8  yes
Indiranagar-CBD              Late night       82        84.1       8.61     1.77     8  no
Koramangala-HSR              Morning         172        88.4       8.79     1.53     9  yes
Koramangala-HSR              Afternoon       214        59.8       9.99     2.58     8  yes
Koramangala-HSR              Evening         293        83.6       8.78     1.73     8  yes
Koramangala-HSR              Late night       94        85.1       8.94     1.43     8  no
Navi Mumbai                  Morning         122        84.4       9.07     1.50     9  yes
Navi Mumbai                  Afternoon       158        80.4       9.17     1.61     8  yes
Navi Mumbai                  Evening         238        82.8       8.96     1.60     9  yes
Navi Mumbai                  Late night       71        85.9       8.72     1.65     9  no
South Mumbai                 Morning         125        88.8       8.46     1.71     9  yes
South Mumbai                 Afternoon       174        94.8       8.10     1.60     8  yes
South Mumbai                 Evening         260        91.9       8.26     1.59     8  yes
South Mumbai                 Late night       56        91.1       8.45     1.55     9  no
Thane-Mulund                 Morning         110        80.0       9.11     1.60     9  yes
Thane-Mulund                 Afternoon       111        82.9       8.98     1.67     9  yes
Thane-Mulund                 Evening         177        85.3       8.90     1.61     9  yes
Thane-Mulund                 Late night       49        10.2      12.08     1.64    11  no
Whitefield-Marathahalli      Morning         151        23.8      11.90     2.22    12  yes
Whitefield-Marathahalli      Afternoon       174        79.3       9.22     1.63     9  yes
Whitefield-Marathahalli      Evening         247        81.0       9.26     1.57    10  yes
Whitefield-Marathahalli      Late night       74        81.1       9.09     1.47     9  no

Qualifying cells (>= 100 orders): 23 of 32

The three bottleneck patterns (lowest compliance among qualifying cells):
  Rank 1: Andheri-Bandra West | Evening  orders=294  compliance=9.2%  late_orders=267
  Rank 2: Whitefield-Marathahalli | Morning  orders=151  compliance=23.8%  late_orders=115
  Rank 3: Koramangala-HSR | Afternoon  orders=214  compliance=59.8%  late_orders=86

Lowest-compliance NON-qualifying cell: Thane-Mulund | Late night  orders=49  compliance=10.2%

Share of all orders / all late orders in the three patterns:
  Total orders: 4947  Total late orders: 1155
  Three patterns: 659 orders (13.3% of all orders), 468 late orders (40.5% of all late orders)

========================================================================
TASK 6 - Python figures for the SQL reconciliation table
========================================================================
(Put the matching SQL figures from queries C5 and C9 next to these in the README.)
rank cell                                     orders (Python)  compliance % (Python) late orders (Python)
1    Andheri-Bandra West | Evening                        294                    9.2                  267
2    Whitefield-Marathahalli | Morning                    151                   23.8                  115
3    Koramangala-HSR | Afternoon                          214                   59.8                   86

========================================================================
TASK 7 - Which stage is slow, and is a category responsible?
========================================================================
Mean over ALL orders: pick_minutes=3.86  ride_minutes=5.40

Pattern 1: Andheri-Bandra West | Evening  (orders=294, compliance=9.2%)
  mean pick_minutes = 7.59  (excess over all orders = +3.73)
  mean ride_minutes = 5.45  (excess over all orders = +0.05)
  stage label: picking
  Categories with at least 20 orders in this cell:
    category                orders compliance% gap (pts)
    Dairy and Eggs              46         6.5       2.7
    Fresh Produce               71         9.9      -0.7
    Home and Cleaning           36        13.9      -4.7
    Personal Care               36        11.1      -1.9
    Snacks and Beverages        61         6.6       2.6
    Staples and Grains          44         9.1       0.1
  category-driven: no

Pattern 2: Whitefield-Marathahalli | Morning  (orders=151, compliance=23.8%)
  mean pick_minutes = 3.58  (excess over all orders = -0.28)
  mean ride_minutes = 8.32  (excess over all orders = +2.92)
  stage label: riding
  Categories with at least 20 orders in this cell:
    category                orders compliance% gap (pts)
    Dairy and Eggs              34        20.6       3.3
    Fresh Produce               37        29.7      -5.9
    Snacks and Beverages        34        20.6       3.3
  category-driven: no

Pattern 3: Koramangala-HSR | Afternoon  (orders=214, compliance=59.8%)
  mean pick_minutes = 4.83  (excess over all orders = +0.97)
  mean ride_minutes = 5.16  (excess over all orders = -0.25)
  stage label: picking
  Categories with at least 20 orders in this cell:
    category                orders compliance% gap (pts)
    Dairy and Eggs              32        90.6     -30.8
    Fresh Produce               71         8.5      51.4
    Home and Cleaning           25        76.0     -16.2
    Personal Care               20        95.0     -35.2
    Snacks and Beverages        42        88.1     -28.3
    Staples and Grains          24        75.0     -15.2
  category-driven: yes
    Fresh Produce: mean pick_minutes = 7.52  vs  other orders in the cell = 3.49

========================================================================
TASK 8 - Is the decline only these three cells?
========================================================================

City: Bengaluru
  ALL orders of the city
    Weeks 1-2: orders=  562  compliance=84.9%
    Weeks 7-8: orders=  698  compliance=72.6%
    Fall (weeks 1-2 minus weeks 7-8): 12.2 points
  Orders OUTSIDE the three bottleneck patterns
    Weeks 1-2: orders=  475  compliance=89.1%
    Weeks 7-8: orders=  590  compliance=78.0%
    Fall (weeks 1-2 minus weeks 7-8): 11.1 points

City: Mumbai
  ALL orders of the city
    Weeks 1-2: orders=  574  compliance=80.8%
    Weeks 7-8: orders=  639  compliance=66.7%
    Fall (weeks 1-2 minus weeks 7-8): 14.2 points
  Orders OUTSIDE the three bottleneck patterns
    Weeks 1-2: orders=  512  compliance=87.7%
    Weeks 7-8: orders=  547  compliance=77.5%
    Fall (weeks 1-2 minus weeks 7-8): 10.2 points
```

### Task 6 — Reconciliation of the three bottleneck patterns with SQL

Python figures are from Task 5 above. SQL figures are from C5 (orders, compliance %) and C9 (late orders).

| cell | orders (Python) | orders (SQL) | compliance % (Python) | compliance % (SQL) | late orders (Python) | late orders (SQL) | match |
|---|---|---|---|---|---|---|---|
| Andheri-Bandra West / Evening | 294 | 294 | 9.2 | 9.2 | 267 | 267 | yes |
| Whitefield-Marathahalli / Morning | 151 | 151 | 23.8 | 23.8 | 115 | 115 | yes |
| Koramangala-HSR / Afternoon | 214 | 214 | 59.8 | 59.8 | 86 | 86 | yes |

The hour, cluster and category tables (Task 4) agree row by row with C2, C3 and C4: identical order counts, compliance within 0.1 percentage points and mean delivery minutes within 0.01.

**Task 7 summary: slow stage and category test (means over all orders: pick 3.86 min, ride 5.40 min)**

| pattern | mean pick (min) | pick excess | mean ride (min) | ride excess | stage | category-driven |
|---|---|---|---|---|---|---|
| Andheri-Bandra West / Evening | 7.59 | +3.73 | 5.45 | +0.05 | picking | no |
| Whitefield-Marathahalli / Morning | 3.58 | -0.28 | 8.32 | +2.92 | riding | no |
| Koramangala-HSR / Afternoon | 4.83 | +0.97 | 5.16 | -0.25 | picking | yes: Fresh Produce |

In Koramangala-HSR / Afternoon, Fresh Produce (71 orders) is 8.5% compliant against 59.8% for the cell, a gap of 51.4 points; its mean pick time is 7.52 minutes against 3.49 minutes for the cell's other orders. In the other two cells the largest category gap is 3.3 points, far below the 20-point rule.

**Task 8 summary: weeks 1–2 against weeks 7–8**

| city | scope | weeks 1–2 orders | weeks 1–2 compliance % | weeks 7–8 orders | weeks 7–8 compliance % | fall (points) |
|---|---|---|---|---|---|---|
| Bengaluru | all orders | 562 | 84.9 | 698 | 72.6 | 12.2 |
| Bengaluru | outside the three patterns | 475 | 89.1 | 590 | 78.0 | 11.1 |
| Mumbai | all orders | 574 | 80.8 | 639 | 66.7 | 14.2 |
| Mumbai | outside the three patterns | 512 | 87.7 | 547 | 77.5 | 10.2 |

**What Part B shows**

- **Overall:** 4,947 orders, 76.7% compliant, mean 9.26 minutes, standard deviation 2.08, mode 9. The computed compliant flag agrees with `within_10_min` on every order, and every stored `day_part` matches `day_part(order_hour)`.
- **Hours:** among hours with at least 100 orders, compliance is lowest at hour 18 (72.9%) and highest at hour 7 (86.2%), a narrow range, so no single hour explains the slowdown.
- **Clusters:** Andheri-Bandra West (52.5%) and Whitefield-Marathahalli (67.2%) are far below the rest; South Mumbai (92.0%) is the best.
- **Cells:** 23 of 32 cells have at least 100 orders. The three lowest qualifying cells are the bottleneck patterns. The lowest non-qualifying cell (Thane-Mulund / Late night, 10.2% on 49 orders) is what the 100-order rule excludes.
- **Stages (Task 7):** Andheri-Bandra West / Evening is slow in picking (+3.73 min over all orders) and Koramangala-HSR / Afternoon in picking (+0.97 min); Whitefield-Marathahalli / Morning is slow in riding (+2.92 min). Only Koramangala-HSR / Afternoon is category-driven (Fresh Produce).
- **Trend (Task 8):** the fall from weeks 1–2 to weeks 7–8 is 12.2 points (Bengaluru) and 14.2 points (Mumbai) for all orders, and still 11.1 and 10.2 points outside the three patterns.

# Part C

All statements are in `queries.sql`, each under its `-- C…` label. Compliance is `ROUND(100.0 * SUM(within_10_min) / COUNT(*), 1)` and average delivery minutes is `ROUND(AVG(delivery_minutes), 2)`.

### C1

By city.

| city | orders | compliance_pct | avg_delivery_minutes |
|---|---|---|---|
| Bengaluru | 2,544 | 78.9 | 9.15 |
| Mumbai | 2,403 | 74.3 | 9.39 |

Mumbai is 4.6 points below Bengaluru.

### C2

By hour (18 rows).

| order_hour | orders | compliance_pct | avg_delivery_minutes |
|---|---|---|---|
| 6 | 61 | 77.0 | 8.95 |
| 7 | 116 | 86.2 | 8.84 |
| 8 | 291 | 77.0 | 9.27 |
| 9 | 391 | 73.9 | 9.32 |
| 10 | 222 | 76.6 | 9.35 |
| 11 | 239 | 80.3 | 9.03 |
| 12 | 320 | 79.7 | 9.09 |
| 13 | 363 | 77.7 | 9.08 |
| 14 | 226 | 84.1 | 9.05 |
| 15 | 190 | 81.6 | 9.14 |
| 16 | 255 | 75.3 | 9.45 |
| 17 | 273 | 74.7 | 9.49 |
| 18 | 428 | 72.9 | 9.41 |
| 19 | 559 | 73.2 | 9.43 |
| 20 | 446 | 74.7 | 9.39 |
| 21 | 306 | 75.8 | 9.23 |
| 22 | 170 | 82.9 | 8.99 |
| 23 | 91 | 71.4 | 9.30 |

Hourly compliance stays between 71.4% (hour 23, only 91 orders) and 86.2% (hour 7).

### C3

By cluster, lowest compliance first.

| cluster_name | city | orders | compliance_pct | avg_delivery_minutes |
|---|---|---|---|---|
| Andheri-Bandra West | Mumbai | 752 | 52.5 | 10.63 |
| Whitefield-Marathahalli | Bengaluru | 646 | 67.2 | 9.85 |
| Thane-Mulund | Mumbai | 447 | 75.2 | 9.32 |
| Koramangala-HSR | Bengaluru | 773 | 78.3 | 9.13 |
| Electronic City-Bannerghatta | Bengaluru | 439 | 80.0 | 9.21 |
| Navi Mumbai | Mumbai | 589 | 82.9 | 9.01 |
| Indiranagar-CBD | Bengaluru | 686 | 89.9 | 8.46 |
| South Mumbai | Mumbai | 615 | 92.0 | 8.27 |

Andheri-Bandra West (52.5%) and Whitefield-Marathahalli (67.2%) are the two weakest clusters.

### C4

By category, lowest compliance first.

| category_name | orders | compliance_pct | avg_delivery_minutes |
|---|---|---|---|
| Fresh Produce | 1,158 | 73.1 | 9.41 |
| Staples and Grains | 779 | 76.0 | 9.31 |
| Home and Cleaning | 552 | 77.0 | 9.36 |
| Dairy and Eggs | 923 | 77.4 | 9.24 |
| Snacks and Beverages | 1,012 | 78.3 | 9.11 |
| Personal Care | 523 | 80.7 | 9.10 |

Fresh Produce is the weakest category overall (73.1%), but H2 shows this comes from one cell.

### C5

The three bottleneck patterns: qualifying cells (at least 100 orders) ranked by compliance, using two common table expressions, `HAVING` and `RANK()`.

| cluster_name | day_part | orders | compliance_pct | rnk |
|---|---|---|---|---|
| Andheri-Bandra West | Evening | 294 | 9.2 | 1 |
| Whitefield-Marathahalli | Morning | 151 | 23.8 | 2 |
| Koramangala-HSR | Afternoon | 214 | 59.8 | 3 |

These are the three bottleneck patterns used in Part D.

### C6

Worst cluster in each city (`RANK() OVER (PARTITION BY city …)`, rank 1 only).

| city | cluster_name | orders | compliance_pct |
|---|---|---|---|
| Bengaluru | Whitefield-Marathahalli | 646 | 67.2 |
| Mumbai | Andheri-Bandra West | 752 | 52.5 |

The worst cluster in each city is also home to a bottleneck pattern.

### C7

Stores more than 20 percentage points below the overall compliance (76.7%, so the threshold is below 56.7%).

| store_id | store_name | orders | compliance_pct |
|---|---|---|---|
| 1 | Andheri West DS-1 | 339 | 52.2 |
| 2 | Bandra West DS-2 | 413 | 52.8 |

Both flagged stores (Andheri West DS-1 and Bandra West DS-2) are in the Andheri-Bandra West cluster.

### C8

Weekly trend by city (16 rows).

| city | order_week | orders | compliance_pct |
|---|---|---|---|
| Bengaluru | 1 | 273 | 85.0 |
| Bengaluru | 2 | 289 | 84.8 |
| Bengaluru | 3 | 296 | 83.1 |
| Bengaluru | 4 | 302 | 78.5 |
| Bengaluru | 5 | 339 | 80.2 |
| Bengaluru | 6 | 347 | 77.2 |
| Bengaluru | 7 | 343 | 72.6 |
| Bengaluru | 8 | 355 | 72.7 |
| Mumbai | 1 | 287 | 83.6 |
| Mumbai | 2 | 287 | 78.0 |
| Mumbai | 3 | 297 | 75.8 |
| Mumbai | 4 | 308 | 75.6 |
| Mumbai | 5 | 288 | 74.7 |
| Mumbai | 6 | 297 | 74.7 |
| Mumbai | 7 | 317 | 62.8 |
| Mumbai | 8 | 322 | 70.5 |

Compliance falls in both cities from week 1 to week 8 (85.0 to 72.7 in Bengaluru, 83.6 to 70.5 in Mumbai).

### C9

Late orders only (`delivery_minutes > 10`): top three (cluster, day part) cells by late orders.

| cluster_name | day_part | late_orders | late_order_value_inr |
|---|---|---|---|
| Andheri-Bandra West | Evening | 267 | 100,062 |
| Whitefield-Marathahalli | Morning | 115 | 39,178 |
| Koramangala-HSR | Afternoon | 86 | 28,377 |

The same three cells as C5 hold the most late orders.

### C9b

Total number of late orders in the table.

| total_late_orders |
|---|
| 1,155 |

1,155 late orders in total; the C9 cells account for 468 of them (40.5%).

### C10a

Selectivity inputs (one query).

| total_rows | distinct_order_id | distinct_store_id | distinct_category_id | distinct_order_hour | distinct_day_part |
|---|---|---|---|---|---|
| 4,947 | 4,947 | 16 | 6 | 18 | 4 |

Selectivity = distinct values ÷ total rows (4,947):

| column | distinct values | selectivity |
|---|---|---|
| order_id | 4,947 | 1.0000 |
| store_id | 16 | 0.0032 |
| category_id | 6 | 0.0012 |
| order_hour | 18 | 0.0036 |
| day_part | 4 | 0.0008 |

`day_part` has the lowest selectivity of store_id, category_id, order_hour and day_part, with 4 distinct values in 4,947 rows (0.0008). A low-selectivity column is a poor stand-alone index because each value matches a large share of the rows, so the index narrows the search very little and MySQL is likely to scan the table instead. `store_id` (0.0032) and `order_hour` (0.0036) have low selectivity too, so the composite index in C10b is justified by the pair's combined use in filters, not by either column alone.

### C10b

```sql
-- C10b
CREATE INDEX idx_orders_store_hour ON orders (store_id, order_hour);
SHOW INDEX FROM orders;
```

Rows of `SHOW INDEX FROM orders` that belong to the new index:

| Key_name | Seq_in_index | Column_name |
|---|---|---|
| idx_orders_store_hour | 1 | store_id |
| idx_orders_store_hour | 2 | order_hour |

### C10c

`EXPLAIN` was run on the three filters after `idx_orders_store_hour` was created. The index is read from its leftmost column to the right (the leftmost-prefix principle): a filter can use the index only if it constrains `store_id`, and it can use `order_hour` only together with `store_id`. The two queries with an hour filter were run with `order_hour = 18`; which hour is chosen does not change which index columns the filter can use.

| Query | Index used? | type | key_len | rows (estimate) | Served efficiently? |
|---|---|---|---|---|---|
| `SELECT * FROM orders WHERE store_id = 5` | yes | ref | 5 | 322 | Yes |
| `SELECT * FROM orders WHERE store_id = 5 AND order_hour = 18` | yes | ref | 9 | 32 | Yes (best case) |
| `SELECT * FROM orders WHERE order_hour = 18` | no (key = NULL) | ALL | NULL | 4,867 | No |

- **`store_id = 5`:** `store_id` is the leftmost column of the index, so MySQL seeks straight to the entries for store 5 and examines about 322 rows instead of 4,947 (store 5 has 322 orders, as A4b shows). `key_len` 5 means only the first column is used: `store_id` is a nullable INT (4 bytes plus 1 byte for the NULL flag).
- **`store_id = 5 AND order_hour = 18`:** both index columns are used left to right, first `store_id`, then `order_hour` inside that store's entries. `key_len` 9 is the 5 bytes of `store_id` plus the 4 bytes of the NOT NULL `order_hour`, and the estimate drops to about 32 rows.
- **`order_hour = 18`:** the filter skips the leading column. The index entries are sorted by `store_id` first, so hour 18 entries are scattered through every store's block and MySQL cannot seek to them. It chose no key (`key = NULL`) and a full table scan (`type = ALL`) of about 4,867 estimated rows.

# D1 — Diagnosis

### Pattern table

| rank | cluster | city | day part | orders | compliance % | late orders | share of all late orders (%) | slow stage | category-driven |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Andheri-Bandra West | Mumbai | Evening | 294 | 9.2 | 267 | 23.1 | picking | no |
| 2 | Whitefield-Marathahalli | Bengaluru | Morning | 151 | 23.8 | 115 | 10.0 | riding | no |
| 3 | Koramangala-HSR | Bengaluru | Afternoon | 214 | 59.8 | 86 | 7.4 | picking | yes (Fresh Produce) |

Together: 659 orders (13.3% of all orders) and 468 late orders (40.5% of all late orders).

### H1

**Hypothesis:** In each of the three bottleneck patterns the delay comes from one stage only.  
**Test:** `analysis.py`, Task 7 (stage excesses over the means of all orders, threshold 0.5 minute).  
**Numbers:**

| pattern | pick excess (min) | ride excess (min) | stages with excess ≥ 0.5 |
|---|---|---|---|
| Andheri-Bandra West / Evening | +3.73 | +0.05 | 1 |
| Whitefield-Marathahalli / Morning | -0.28 | +2.92 | 1 |
| Koramangala-HSR / Afternoon | +0.97 | -0.25 | 1 |

**Verdict:** Confirmed for all three patterns (Andheri-Bandra West / Evening: picking only; Whitefield-Marathahalli / Morning: riding only; Koramangala-HSR / Afternoon: picking only).  
Each pattern is slowed by one stage, but the stage differs between patterns, so no single network-wide fix is enough.

### H2

**Hypothesis:** Fresh Produce orders are slow in every cluster, not in one place only.  
**Test:** query `-- D1-H2` below (both groups computed outside the Koramangala-HSR Afternoon cell).  
**Numbers:**

```sql
-- D1-H2
-- Fresh Produce versus all other categories, both OUTSIDE the Koramangala-HSR Afternoon cell.
SELECT
    CASE WHEN cat.category_name = 'Fresh Produce'
         THEN 'Fresh Produce' ELSE 'All other categories' END    AS category_group,
    COUNT(*)                                                    AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)           AS compliance_pct,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 2)           AS compliance_pct_2dp
FROM orders o
JOIN dark_stores s  ON o.store_id = s.store_id
JOIN clusters c     ON s.cluster_id = c.cluster_id
JOIN categories cat ON o.category_id = cat.category_id
WHERE NOT (c.cluster_name = 'Koramangala-HSR' AND o.day_part = 'Afternoon')
GROUP BY category_group
ORDER BY category_group;
```

| category_group | orders | compliance_pct | compliance_pct_2dp |
|---|---|---|---|
| All other categories | 3,646 | 77.4 | 77.43 |
| Fresh Produce | 1,087 | 77.4 | 77.37 |

Excluding Koramangala-HSR / Afternoon, Fresh Produce has 1,087 orders at 77.37% compliance and all other categories have 3,646 orders at 77.43% compliance, a difference of only 0.06 percentage points (the Rejected threshold is under 2 points).  
**Verdict:** Rejected.  
Outside Koramangala-HSR / Afternoon, Fresh Produce is no slower than any other category, so its weak overall result in C4 comes from that one cell.

### H3

**Hypothesis:** The three bottleneck patterns explain the fall in compliance between weeks 1–2 and weeks 7–8 in both cities.  
**Test:** `analysis.py`, Task 8.  
**Numbers:**

| city | fall, all orders (points) | fall, outside the three patterns (points) | points of the fall that disappear |
|---|---|---|---|
| Bengaluru | 12.2 | 11.1 | 1.2 |
| Mumbai | 14.2 | 10.2 | 4.0 |

(The last column is computed from unrounded compliance values, so it can differ by 0.1 from the difference of the two printed falls.)

**Verdict:** Rejected (the fall outside the three patterns is 11.1 points in Bengaluru and 10.2 points in Mumbai, both 5 points or more).  
Removing the patterns takes away only 1.2 of Bengaluru's 12.2 points (9%) and 4.0 of Mumbai's 14.2 points (28%), so a decline of about 10 to 11 points remains in both cities that the three fixes do not address.

### Diagnosis summary

Three cells cause 40.5% of all late orders while holding 13.3% of all orders (659 orders, 468 late). Andheri-Bandra West in the evening is the worst: 9.2% compliant, with the delay in picking inside the store (+3.73 minutes over average); no category is responsible. Whitefield-Marathahalli in the morning is 23.8% compliant, with the delay on the rider's journey (+2.92 minutes); no category is responsible. Koramangala-HSR in the afternoon is 59.8% compliant, again slowed in picking, and Fresh Produce is responsible (8.5% compliant in that cell, picking 7.52 against 3.49 minutes for other orders). Fresh Produce is not slow elsewhere (H2 rejected). The overall decline over the eight weeks is not explained by these cells: compliance still falls by 11.1 points in Bengaluru and 10.2 points in Mumbai outside them (H3 rejected).

*(131 words)*

# D2 — Dashboard specification

**Regional Ops Review** dashboard, exactly four sheets. Nothing is built or published; every value each sheet would display is listed.

### Sheet 1 — Weekly compliance by city

- **Chart type:** line chart
- **Fields:** `order_week` — Dimension; `city` — Dimension (one coloured line per city); `compliance_pct` — Measure (aggregated as 100 × compliant orders ÷ orders).
- **Horizontal axis:** order week (1–8). **Vertical axis:** compliance %. **Colour:** city.
- **Data source:** C8

| order_week | Bengaluru compliance % | Mumbai compliance % |
|---|---|---|
| 1 | 85.0 | 83.6 |
| 2 | 84.8 | 78.0 |
| 3 | 83.1 | 75.8 |
| 4 | 78.5 | 75.6 |
| 5 | 80.2 | 74.7 |
| 6 | 77.2 | 74.7 |
| 7 | 72.6 | 62.8 |
| 8 | 72.7 | 70.5 |

**Conclusion:** compliance trends down in both cities (Bengaluru 85.0 in week 1 to 72.7 in week 8, Mumbai 83.6 to 70.5, with Mumbai's low of 62.8 in week 7), so the problem is getting worse over time and is not confined to one city.

### Sheet 2 — Compliance by hour

- **Chart type:** bar chart
- **Fields:** `order_hour` — Dimension; `compliance_pct` — Measure.
- **Horizontal axis:** order hour (6–23). **Vertical axis:** compliance %.
- **Data source:** C2

| order_hour | compliance % |
|---|---|
| 6 | 77.0 |
| 7 | 86.2 |
| 8 | 77.0 |
| 9 | 73.9 |
| 10 | 76.6 |
| 11 | 80.3 |
| 12 | 79.7 |
| 13 | 77.7 |
| 14 | 84.1 |
| 15 | 81.6 |
| 16 | 75.3 |
| 17 | 74.7 |
| 18 | 72.9 |
| 19 | 73.2 |
| 20 | 74.7 |
| 21 | 75.8 |
| 22 | 82.9 |
| 23 | 71.4 |

**Conclusion:** compliance moves only between 71.4% and 86.2% across hours (hour 23 rests on just 91 orders), so the hour of the day alone does not locate the slowdown.

### Sheet 3 — Cluster by day-part heat map

- **Chart type:** heat map
- **Fields:** `cluster_name` — Dimension (rows); `day_part` — Dimension (columns); `compliance_pct` — Measure (colour intensity); `orders` — Measure (label in each cell).
- **Rows:** clusters. **Columns:** day parts (Morning, Afternoon, Evening, Late night). **Colour:** compliance %. **Label:** order count. Cells with fewer than 100 orders are marked **†**.
- **Data source:** Part B Task 5 (all 32 cells)

Each cell shows compliance % (orders).

| cluster | Morning | Afternoon | Evening | Late night |
|---|---|---|---|---|
| Andheri-Bandra West | 78.9% (166) | 82.0% (205) | 9.2% (294) | 79.3% (87) † |
| Electronic City-Bannerghatta | 82.3% (79) † | 76.0% (125) | 81.8% (181) | 79.6% (54) † |
| Indiranagar-CBD | 92.3% (156) | 91.0% (177) | 89.7% (271) | 84.1% (82) † |
| Koramangala-HSR | 88.4% (172) | 59.8% (214) | 83.6% (293) | 85.1% (94) † |
| Navi Mumbai | 84.4% (122) | 80.4% (158) | 82.8% (238) | 85.9% (71) † |
| South Mumbai | 88.8% (125) | 94.8% (174) | 91.9% (260) | 91.1% (56) † |
| Thane-Mulund | 80.0% (110) | 82.9% (111) | 85.3% (177) | 10.2% (49) † |
| Whitefield-Marathahalli | 23.8% (151) | 79.3% (174) | 81.0% (247) | 81.1% (74) † |

† fewer than 100 orders (9 cells).

**Conclusion:** three well-populated cells stand far below the others (9.2%, 23.8% and 59.8%; the next-lowest qualifying cell is 76.0% in Electronic City-Bannerghatta / Afternoon), and the 10.2% in Thane-Mulund / Late night rests on only 49 orders and should not drive action.

### Sheet 4 — Where the late orders come from

- **Chart type:** pie chart
- **Fields:** `segment` (the three bottleneck patterns and "All other cells") — Dimension (one pie segment each); `late_orders` — Measure (segment size); share of all late orders (%) — Measure (segment label).
- **Segments:** three bottleneck patterns plus "All other cells". **Size:** late-order count. **Label:** share of all late orders (%).
- **Data source:** C9 and C9b

| segment | late orders | share of all late orders (%) |
|---|---|---|
| Andheri-Bandra West / Evening | 267 | 23.1 |
| Whitefield-Marathahalli / Morning | 115 | 10.0 |
| Koramangala-HSR / Afternoon | 86 | 7.4 |
| All other cells | 687 | 59.5 |
| **Total (C9b)** | **1,155** | **100.0** |

**Conclusion:** three of the 32 cells produce 40.5% of all late orders while holding 13.3% of orders, so fixing them first targets a large part of the problem.

# D3 — Prioritised fixes

**B** is the compliance % of all orders outside the three bottleneck patterns: 4,288 orders outside (4,947 − 659), of which 3,601 are compliant (all compliant 3,792 − compliant inside the patterns 191), so B = 3,601 ÷ 4,288 × 100 = 83.98% ≈ **84.0%**.

Expected gain = orders in the cell × (B − current compliance %) ÷ 100, rounded to whole orders (late orders recovered over the eight weeks):

- Priority 1: 294 × (84.0 − 9.2) ÷ 100 = 219.9 → **220**
- Priority 2: 151 × (84.0 − 23.8) ÷ 100 = 90.9 → **91**
- Priority 3: 214 × (84.0 − 59.8) ÷ 100 = 51.8 → **52**

Using unrounded compliance values gives the same whole-order gains. Together the three fixes recover about **363** of the 1,155 late orders (31.4%).

| priority | target cell | evidence | concrete action | target and expected gain | effort | side-effect or risk | how success will be verified |
|---|---|---|---|---|---|---|---|
| 1 | Andheri-Bandra West / Evening (Mumbai) | Slow stage: **picking** (pick +3.73 min over all orders, ride +0.05 min). Not category-driven: no category has a gap of 20 points or more. Compliance 9.2% on 294 orders; 267 late orders (23.1% of all late orders). C7 also flags both stores of this cluster (Andheri West DS-1, Bandra West DS-2). | Add picker capacity inside the Andheri West and Bandra West stores for the Evening window (more pickers per shift and staggered shifts so that evening peak hours are covered). | Raise compliance from 9.2% to 84.0%. Gain: 294 × (84.0 − 9.2) ÷ 100 = 219.9 → **220 late orders**. | **Medium**: needs extra hires or shift changes in two stores, but no change to the delivery network. | Higher labour cost, and extra pickers may not help if the packing area is the real limit. | Success metric: cell compliance (C5, Task 5) approaches 84.0% and the pick excess (Task 7) falls below 0.5 minute. |
| 2 | Whitefield-Marathahalli / Morning (Bengaluru) | Slow stage: **riding** (ride +2.92 min over all orders, pick -0.28 min). Not category-driven. Compliance 23.8% on 151 orders; 115 late orders (10.0% of all late orders). | Increase rider supply on the Whitefield-Marathahalli journeys in the Morning (rider incentives and earlier rider log-ins) and review the morning delivery radius. | Raise compliance from 23.8% to 84.0%. Gain: 151 × (84.0 − 23.8) ÷ 100 = 90.9 → **91 late orders**. | **Medium**: rider recruitment and incentives take time to tune, but the store layout is unchanged. | Incentives raise cost per order and a smaller radius would reduce the orders served. | Success metric: cell compliance (C5, Task 5) approaches 84.0% and the ride excess (Task 7) falls below 0.5 minute. |
| 3 | Koramangala-HSR / Afternoon (Bengaluru) | Slow stage: **picking** (pick +0.97 min over all orders, ride -0.25 min). **Category-driven: Fresh Produce**: 71 orders at 8.5% compliance in the cell (gap 51.4 points), mean pick 7.52 min against 3.49 min for the cell's other orders. | Change how Fresh Produce is picked in the Koramangala-HSR stores in the Afternoon: a dedicated produce picker or produce station, with produce picked first and sorted in advance. | Raise compliance from 59.8% to 84.0%. Gain: 214 × (84.0 − 59.8) ÷ 100 = 51.8 → **52 late orders**. | **Low**: a change in picking routine for one category in one cluster, with no hiring across the network. | A dedicated produce station may slow other categories' picking if it takes pickers away from them. | Success metric: the Fresh Produce category gap in the cell (Task 7) falls below 20 points and its mean pick time moves toward the other orders' 3.49 min. |

These three fixes address the three patterns only. The decline of about 10 to 11 points outside them (H3) is a separate problem that none of these fixes covers.