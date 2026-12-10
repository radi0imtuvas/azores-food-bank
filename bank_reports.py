"""Console listings, history reports and a text chart."""

# Ownership comments describe responsibilities from the Trello project plan.

from bank_data import quantity_text


# Sort using lowercase names, with product codes breaking ties.
# Trello plan: Haris | Inventory sorting, listings, and stock summaries.
def products_by_name(products):
    sort_keys = []
    for product in products.values():
        sort_keys.append((product["name"].lower(), product["code"]))
    sort_keys.sort()
    result = []
    for name, code in sort_keys:
        result.append(products[code])
    return result


# Print the heading and rows for a collection of products.
def print_products(products):
    print("Code | Name | Category | Quantity | Unit | Minimum stock")
    for product in products:
        quantity = quantity_text(product["quantity"])
        minimum = quantity_text(product["minimum"])
        print(f"{product['code']} | {product['name']} | {product['category']} | "
              f"{quantity} | {product['unit']} | {minimum}")


# Calculate summary counts from the rows in the selected inventory view.
def show_inventory(products, grouped=False):
    if len(products) == 0:
        print("No matching products.")
    elif grouped:
        # Lowercase keys merge category spellings that differ only by letter case.
        groups = {}
        for product in products:
            category = product["category"].lower()
            if category not in groups:
                groups[category] = []
            groups[category].append(product)
        for category in sorted(groups):
            print(f"\n[{groups[category][0]['category']}]")
            print_products(groups[category])
    else:
        print_products(products)

    total = 0
    out_of_stock = 0
    low_stock = 0
    for product in products:
        total += product["quantity"]
        if product["quantity"] == 0:
            out_of_stock += 1
        if product["quantity"] < product["minimum"]:
            low_stock += 1
    print(f"Distinct products: {len(products)} | Quantity sum: {quantity_text(total)} "
          f"| Out of stock: {out_of_stock} | Below minimum: {low_stock}")


# Print one operation with its owner, product lines, and total quantity.
# Trello plan: Aurimas | Donation and basket summaries used during confirmation.
def show_operation(operation):
    print(f"\n#{operation['number']} | {operation['date']} | "
          f"{operation['owner_code']} | {operation['owner_name']}")
    # The assignment asks for a numeric sum across the displayed units.
    total = 0
    for item in operation["items"]:
        print(f"  {item['code']} | {item['name']} | "
              f"{quantity_text(item['quantity'])} {item['unit']}")
        total += item["quantity"]
    print(f"Quantity sum: {quantity_text(total)} (numeric sum across units)")


# Accumulate amounts by product code so repeated appearances contribute to one total.
# Trello plan: Justas | Product totals, history reports, and the text chart.
def operation_totals(history):
    totals = {}
    for operation in history:
        for item in operation["items"]:
            code = item["code"]
            totals[code] = totals.get(code, 0) + item["quantity"]
    return totals


# Print received or distributed totals for every current product.
def show_product_totals(history, products):
    totals = operation_totals(history)
    if len(products) == 0:
        print("No products.")
    for code in sorted(products):
        product = products[code]
        print(f"{code} | {product['name']} | "
              f"{quantity_text(totals.get(code, 0))} {product['unit']}")


# Print every recorded operation belonging to one donor or family.
def show_owner_history(history, code):
    matched = False
    for operation in history:
        if operation["owner_code"] == code:
            show_operation(operation)
            matched = True
    if not matched:
        print("No operations on record.")


# Count and print records grouped by a selected text field.
def show_counts(records, field):
    counts = {}
    labels = {}
    for record in records.values():
        label = record[field]
        # Combine labels that differ only in case and keep the first spelling for display.
        key = label.lower()
        counts[key] = counts.get(key, 0) + 1
        if key not in labels:
            labels[key] = label
    if len(counts) == 0:
        print("No records.")
    for key in sorted(counts):
        print(f"{labels[key]}: {counts[key]}")


# Rank and display the three most-distributed products as a text chart.
def show_top_products(distributions, products):
    totals = operation_totals(distributions)
    if len(totals) == 0:
        print("No distributed products.")
        return
    ranking = []
    for code in totals:
        # Negative values make an ascending sort rank the largest totals first.
        ranking.append((-totals[code], code))
    ranking.sort()
    maximum = -ranking[0][0]
    width = 30
    for negative_quantity, code in ranking[:3]:
        quantity = -negative_quantity
        # Scale the largest amount to the full bar width and round the rest to whole marks.
        bar_length = (quantity * width + maximum // 2) // maximum
        bar = "#" * bar_length
        product = products[code]
        print(f"{code} {product['name']:<18} | {bar:<30} "
              f"{quantity_text(quantity)} {product['unit']}")


# Print products that appear in donations but never in distributions.
# Trello plan: Justas | Set comparisons and date-range reports.
def show_received_only(data):
    received = set(operation_totals(data["donations"]))
    distributed = set(operation_totals(data["distributions"]))
    # Set difference returns codes that occur in the donation history only.
    received_only = received - distributed
    if len(received_only) == 0:
        print("No products were received without also being distributed.")
    for code in sorted(received_only):
        print(f"{code} | {data['products'][code]['name']}")


# Collect unique, case-insensitive categories from an operation history.
def operation_categories(history):
    categories = set()
    for operation in history:
        for item in operation["items"]:
            categories.add(item["category"].lower())
    return categories


# Print categories found in both donation and distribution histories.
def show_common_categories(data):
    received = operation_categories(data["donations"])
    distributed = operation_categories(data["distributions"])
    # Set intersection returns categories that appear in both histories.
    common = received & distributed
    if len(common) == 0:
        print("No categories occur in both histories.")
    for category in sorted(common):
        print(category)


# Summarize operation count, quantity, and distinct owners for a date range.
def activity_totals(history, start, end):
    count = 0
    quantity = 0
    owners = set()
    for operation in history:
        # YYYY-MM-DD strings sort chronologically. Both endpoints are included.
        if start <= operation["date"] <= end:
            count += 1
            # A set counts each donor or family once, even across several operations.
            owners.add(operation["owner_code"])
            for item in operation["items"]:
                quantity += item["quantity"]
    return count, quantity, len(owners)


# Print donation and distribution activity between two dates.
def show_activity(data, start, end):
    donations, received, donors = activity_totals(data["donations"], start, end)
    distributions, distributed, families = activity_totals(data["distributions"], start, end)
    print(f"\nActivity from {start} to {end} (inclusive)")
    print(f"Donations: {donations}")
    print(f"Distributions: {distributions}")
    print(f"Quantity received: {quantity_text(received)}")
    print(f"Quantity distributed: {quantity_text(distributed)}")
    print(f"Distinct families supported: {families}")
    print(f"Distinct donors who contributed: {donors}")
