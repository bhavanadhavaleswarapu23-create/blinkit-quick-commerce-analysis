from generate_data import build_dataset
data = build_dataset()

# =====================================================================
# MASAI Capstone Project-1: Blinkit Quick-Commerce Delivery Bottleneck
# Part B - Segmenting delivery times in Python (core Python only)
# =====================================================================

clusters = data["clusters"]
dark_stores = data["dark_stores"]
categories = data["categories"]
orders = data["orders"]

DAY_PART_ORDER = ["Morning", "Afternoon", "Evening", "Late night"]
QUALIFY_MIN_ORDERS = 100      # a qualifying cell has at least 100 orders
CATEGORY_MIN_ORDERS = 20      # a category needs at least 20 orders in a cell
STAGE_MIN_EXCESS = 0.5        # minutes
CATEGORY_GAP_POINTS = 20      # percentage points


def heading(text):
    print()
    print("=" * 72)
    print(text)
    print("=" * 72)


# ---------------------------------------------------------------------
# Task 1. Day parts
# ---------------------------------------------------------------------
def day_part(hour):
    if 6 <= hour <= 10:
        return "Morning"
    elif 11 <= hour <= 15:
        return "Afternoon"
    elif 16 <= hour <= 20:
        return "Evening"
    elif 21 <= hour <= 23:
        return "Late night"
    else:
        return "Unknown"


heading("TASK 1 - Day parts")
for h in [6, 10, 11, 15, 16, 20, 21, 23]:
    print("day_part({:>2}) = {}".format(h, day_part(h)))

daypart_mismatches = 0
for o in orders:
    if o["day_part"] != day_part(o["order_hour"]):
        daypart_mismatches += 1
print("Orders whose stored day_part differs from day_part(order_hour):", daypart_mismatches)

# ---------------------------------------------------------------------
# Task 2. Look-ups and the store with no orders
# ---------------------------------------------------------------------
heading("TASK 2 - Look-ups and the store with no orders")

cluster_lookup = {}   # cluster_id -> (cluster_name, city)
for c in clusters:
    cluster_lookup[c["cluster_id"]] = (c["cluster_name"], c["city"])

store_lookup = {}     # store_id -> (store_name, cluster_name, city)
for s in dark_stores:
    cluster_name, city = cluster_lookup[s["cluster_id"]]
    store_lookup[s["store_id"]] = (s["store_name"], cluster_name, city)

category_lookup = {}  # category_id -> category_name
for c in categories:
    category_lookup[c["category_id"]] = c["category_name"]

stores_with_orders = set()
for o in orders:
    stores_with_orders.add(o["store_id"])

print("Stores with no orders:")
no_order_found = False
for s in dark_stores:
    if s["store_id"] not in stores_with_orders:
        no_order_found = True
        info = store_lookup[s["store_id"]]
        print("  store_id={}  store_name={}  cluster={}  city={}".format(
            s["store_id"], info[0], info[1], info[2]))
if not no_order_found:
    print("  (none)")
print("Total number of orders loaded:", len(orders))


# ---------------------------------------------------------------------
# Task 3. Reusable statistics function
# ---------------------------------------------------------------------
def segment_stats(rows):
    """Return (n, compliance_pct, mean_delivery, std_dev, mode). Values are unrounded."""
    n = len(rows)
    if n == 0:
        return (0, 0.0, 0.0, 0.0, None)

    compliant = 0
    total = 0
    counts = {}
    for r in rows:
        minutes = r["delivery_minutes"]
        if minutes <= 10:                      # computed flag, not within_10_min
            compliant += 1
        total += minutes
        if minutes in counts:
            counts[minutes] += 1
        else:
            counts[minutes] = 1

    compliance_pct = 100 * compliant / n
    mean = total / n

    squared_sum = 0.0
    for r in rows:
        squared_sum += (r["delivery_minutes"] - mean) ** 2
    std_dev = (squared_sum / n) ** 0.5         # population standard deviation

    mode = None
    best_count = 0
    for minutes in sorted(counts):             # ascending, so ties keep the smallest
        if counts[minutes] > best_count:
            best_count = counts[minutes]
            mode = minutes

    return (n, compliance_pct, mean, std_dev, mode)


heading("TASK 3 - segment_stats on all orders")
all_stats = segment_stats(orders)
print("Raw tuple (n, compliance_pct, mean_delivery, std_dev, mode):")
print(all_stats)
print("Rounded: ({}, {:.1f}, {:.2f}, {:.2f}, {})".format(
    all_stats[0], all_stats[1], all_stats[2], all_stats[3], all_stats[4]))

flag_disagreements = 0
for o in orders:
    computed_flag = 1 if o["delivery_minutes"] <= 10 else 0
    if computed_flag != o["within_10_min"]:
        flag_disagreements += 1
print("Orders where computed compliant flag disagrees with within_10_min:", flag_disagreements)

# ---------------------------------------------------------------------
# Helpers for grouping (cluster / city / category per order)
# ---------------------------------------------------------------------
for o in orders:
    store_name, cluster_name, city = store_lookup[o["store_id"]]
    o["_cluster"] = cluster_name
    o["_city"] = city
    o["_category"] = category_lookup[o["category_id"]]

# ---------------------------------------------------------------------
# Task 4. Segment tables
# ---------------------------------------------------------------------
by_hour = {}
by_cluster = {}
by_category = {}
by_daypart = {}
for o in orders:
    by_hour.setdefault(o["order_hour"], []).append(o)
    by_cluster.setdefault(o["_cluster"], []).append(o)
    by_category.setdefault(o["_category"], []).append(o)
    by_daypart.setdefault(o["day_part"], []).append(o)


def print_segment_table(title, groups, key_order, label):
    print()
    print(title)
    header = "{:<28} {:>7} {:>11} {:>10} {:>8} {:>5}".format(
        label, "orders", "compliance%", "mean_min", "std_dev", "mode")
    print(header)
    print("-" * len(header))
    for key in key_order:
        n, comp, mean, std, mode = segment_stats(groups[key])
        print("{:<28} {:>7} {:>11.1f} {:>10.2f} {:>8.2f} {:>5}".format(
            str(key), n, comp, mean, std, mode))


heading("TASK 4 - Segment tables")
print_segment_table("4a. By order_hour", by_hour, sorted(by_hour), "order_hour")
print_segment_table("4b. By cluster", by_cluster, sorted(by_cluster), "cluster_name")
print_segment_table("4c. By category", by_category, sorted(by_category), "category_name")
print_segment_table("4d. By day part", by_daypart,
                    [d for d in DAY_PART_ORDER if d in by_daypart], "day_part")

# Hours with at least 100 orders: lowest and highest compliance
low_hour = None
high_hour = None
low_val = None
high_val = None
for hour in sorted(by_hour):
    n, comp, mean, std, mode = segment_stats(by_hour[hour])
    if n >= QUALIFY_MIN_ORDERS:
        if low_val is None or comp < low_val:
            low_val = comp
            low_hour = hour
        if high_val is None or comp > high_val:
            high_val = comp
            high_hour = hour
print()
print("Among hours with at least {} orders:".format(QUALIFY_MIN_ORDERS))
print("  Lowest compliance : hour {} at {:.1f}%".format(low_hour, low_val))
print("  Highest compliance: hour {} at {:.1f}%".format(high_hour, high_val))

# ---------------------------------------------------------------------
# Task 5. Cells and the three bottleneck patterns
# ---------------------------------------------------------------------
cells = {}
for o in orders:
    cells.setdefault((o["_cluster"], o["day_part"]), []).append(o)

cell_stats = {}
for key in cells:
    cell_stats[key] = segment_stats(cells[key])

heading("TASK 5 - Cells and the three bottleneck patterns")
header = "{:<28} {:<11} {:>7} {:>11} {:>10} {:>8} {:>5}  {}".format(
    "cluster_name", "day_part", "orders", "compliance%", "mean_min", "std_dev", "mode", "qualifies")
print("All {} cells (cluster_name, day_part):".format(len(cells)))
print(header)
print("-" * len(header))
cell_keys_sorted = []
for cluster_name in sorted(by_cluster):
    for part in DAY_PART_ORDER:
        if (cluster_name, part) in cells:
            cell_keys_sorted.append((cluster_name, part))
for key in cell_keys_sorted:
    n, comp, mean, std, mode = cell_stats[key]
    print("{:<28} {:<11} {:>7} {:>11.1f} {:>10.2f} {:>8.2f} {:>5}  {}".format(
        key[0], key[1], n, comp, mean, std, mode, "yes" if n >= QUALIFY_MIN_ORDERS else "no"))

qualifying = []
non_qualifying = []
for key in cell_keys_sorted:
    if cell_stats[key][0] >= QUALIFY_MIN_ORDERS:
        qualifying.append(key)
    else:
        non_qualifying.append(key)
print()
print("Qualifying cells (>= {} orders): {} of {}".format(
    QUALIFY_MIN_ORDERS, len(qualifying), len(cells)))

# Find the minimum three times (a cell already chosen is skipped)
bottlenecks = []
for rank in range(3):
    best_key = None
    best_comp = None
    for key in qualifying:
        if key in bottlenecks:
            continue
        comp = cell_stats[key][1]
        if best_comp is None or comp < best_comp:
            best_comp = comp
            best_key = key
    bottlenecks.append(best_key)

total_late = 0
for o in orders:
    if o["delivery_minutes"] > 10:
        total_late += 1

print()
print("The three bottleneck patterns (lowest compliance among qualifying cells):")
bottleneck_late = {}
bottleneck_orders_total = 0
bottleneck_late_total = 0
for rank, key in enumerate(bottlenecks, start=1):
    n, comp, mean, std, mode = cell_stats[key]
    late = 0
    for o in cells[key]:
        if o["delivery_minutes"] > 10:
            late += 1
    bottleneck_late[key] = late
    bottleneck_orders_total += n
    bottleneck_late_total += late
    print("  Rank {}: {} | {}  orders={}  compliance={:.1f}%  late_orders={}".format(
        rank, key[0], key[1], n, comp, late))

lowest_non = None
lowest_non_comp = None
for key in non_qualifying:
    comp = cell_stats[key][1]
    if lowest_non_comp is None or comp < lowest_non_comp:
        lowest_non_comp = comp
        lowest_non = key
print()
if lowest_non is None:
    print("Every cell qualifies, so the 100-order rule excludes nothing.")
else:
    print("Lowest-compliance NON-qualifying cell: {} | {}  orders={}  compliance={:.1f}%".format(
        lowest_non[0], lowest_non[1], cell_stats[lowest_non][0], lowest_non_comp))

print()
print("Share of all orders / all late orders in the three patterns:")
print("  Total orders: {}  Total late orders: {}".format(len(orders), total_late))
print("  Three patterns: {} orders ({:.1f}% of all orders), {} late orders ({:.1f}% of all late orders)".format(
    bottleneck_orders_total, 100 * bottleneck_orders_total / len(orders),
    bottleneck_late_total, 100 * bottleneck_late_total / total_late))

# ---------------------------------------------------------------------
# Task 6. Reconcile with SQL (Python side of the README table)
# ---------------------------------------------------------------------
heading("TASK 6 - Python figures for the SQL reconciliation table")
print("(Put the matching SQL figures from queries C5 and C9 next to these in the README.)")
print("{:<4} {:<40} {:>15} {:>22} {:>20}".format(
    "rank", "cell", "orders (Python)", "compliance % (Python)", "late orders (Python)"))
for rank, key in enumerate(bottlenecks, start=1):
    n, comp, mean, std, mode = cell_stats[key]
    print("{:<4} {:<40} {:>15} {:>22.1f} {:>20}".format(
        rank, key[0] + " | " + key[1], n, comp, bottleneck_late[key]))

# ---------------------------------------------------------------------
# Task 7. Which stage is slow, and is a category responsible?
# ---------------------------------------------------------------------


def mean_of(rows, field):
    total = 0
    for r in rows:
        total += r[field]
    return total / len(rows)


heading("TASK 7 - Which stage is slow, and is a category responsible?")
all_pick_mean = mean_of(orders, "pick_minutes")
all_ride_mean = mean_of(orders, "ride_minutes")
print("Mean over ALL orders: pick_minutes={:.2f}  ride_minutes={:.2f}".format(
    all_pick_mean, all_ride_mean))

for rank, key in enumerate(bottlenecks, start=1):
    rows = cells[key]
    cell_comp = cell_stats[key][1]
    pick_mean = mean_of(rows, "pick_minutes")
    ride_mean = mean_of(rows, "ride_minutes")
    pick_excess = pick_mean - all_pick_mean
    ride_excess = ride_mean - all_ride_mean

    if pick_excess >= STAGE_MIN_EXCESS and pick_excess > ride_excess:
        stage = "picking"
    elif ride_excess >= STAGE_MIN_EXCESS and ride_excess > pick_excess:
        stage = "riding"
    else:
        stage = "neither"

    print()
    print("Pattern {}: {} | {}  (orders={}, compliance={:.1f}%)".format(
        rank, key[0], key[1], len(rows), cell_comp))
    print("  mean pick_minutes = {:.2f}  (excess over all orders = {:+.2f})".format(pick_mean, pick_excess))
    print("  mean ride_minutes = {:.2f}  (excess over all orders = {:+.2f})".format(ride_mean, ride_excess))
    print("  stage label: {}".format(stage))

    # Categories inside this cell
    cell_by_category = {}
    for o in rows:
        cell_by_category.setdefault(o["_category"], []).append(o)

    print("  Categories with at least {} orders in this cell:".format(CATEGORY_MIN_ORDERS))
    print("    {:<22} {:>7} {:>11} {:>9}".format("category", "orders", "compliance%", "gap (pts)"))
    driven_categories = []
    any_category_shown = False
    for cat_name in sorted(cell_by_category):
        cat_rows = cell_by_category[cat_name]
        if len(cat_rows) >= CATEGORY_MIN_ORDERS:
            any_category_shown = True
            cat_comp = segment_stats(cat_rows)[1]
            gap = cell_comp - cat_comp
            print("    {:<22} {:>7} {:>11.1f} {:>9.1f}".format(cat_name, len(cat_rows), cat_comp, gap))
            if gap >= CATEGORY_GAP_POINTS:
                driven_categories.append(cat_name)
    if not any_category_shown:
        print("    (no category reaches {} orders in this cell)".format(CATEGORY_MIN_ORDERS))

    if len(driven_categories) > 0:
        print("  category-driven: yes")
        for cat_name in driven_categories:
            in_cat = cell_by_category[cat_name]
            others = []
            for o in rows:
                if o["_category"] != cat_name:
                    others.append(o)
            print("    {}: mean pick_minutes = {:.2f}  vs  other orders in the cell = {:.2f}".format(
                cat_name, mean_of(in_cat, "pick_minutes"), mean_of(others, "pick_minutes")))
    else:
        print("  category-driven: no")

# ---------------------------------------------------------------------
# Task 8. Is the decline only these three cells?
# ---------------------------------------------------------------------
heading("TASK 8 - Is the decline only these three cells?")


def compliance_pct(rows):
    if len(rows) == 0:
        return None
    ok = 0
    for r in rows:
        if r["delivery_minutes"] <= 10:
            ok += 1
    return 100 * ok / len(rows)


def fmt_pct(value):
    if value is None:
        return "n/a"
    return "{:.1f}".format(value)


pattern_cells = set(bottlenecks)
cities = sorted(set(o["_city"] for o in orders))

for city in cities:
    city_rows = [o for o in orders if o["_city"] == city]
    early_all = [o for o in city_rows if o["order_week"] in (1, 2)]
    late_all = [o for o in city_rows if o["order_week"] in (7, 8)]
    outside = [o for o in city_rows if (o["_cluster"], o["day_part"]) not in pattern_cells]
    early_out = [o for o in outside if o["order_week"] in (1, 2)]
    late_out = [o for o in outside if o["order_week"] in (7, 8)]

    c_early_all = compliance_pct(early_all)
    c_late_all = compliance_pct(late_all)
    c_early_out = compliance_pct(early_out)
    c_late_out = compliance_pct(late_out)
    fall_all = c_early_all - c_late_all
    fall_out = c_early_out - c_late_out

    print()
    print("City: {}".format(city))
    print("  ALL orders of the city")
    print("    Weeks 1-2: orders={:>5}  compliance={}%".format(len(early_all), fmt_pct(c_early_all)))
    print("    Weeks 7-8: orders={:>5}  compliance={}%".format(len(late_all), fmt_pct(c_late_all)))
    print("    Fall (weeks 1-2 minus weeks 7-8): {:.1f} points".format(fall_all))
    print("  Orders OUTSIDE the three bottleneck patterns")
    print("    Weeks 1-2: orders={:>5}  compliance={}%".format(len(early_out), fmt_pct(c_early_out)))
    print("    Weeks 7-8: orders={:>5}  compliance={}%".format(len(late_out), fmt_pct(c_late_out)))
    print("    Fall (weeks 1-2 minus weeks 7-8): {:.1f} points".format(fall_out))