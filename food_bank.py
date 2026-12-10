"""Run with: python3 food_bank.py, from the project directory."""

# Ownership comments describe responsibilities from the Trello project plan.
# Justas: project design, reports, report testing, and final submission.
# Haris: menus, products, inventory, file storage, and related tests.
# Aurimas: donors, families, donations, baskets, demo data, and operation tests.

import bank_data
import bank_reports


DATA_FILE = "food_bank.txt"


# Menu options are numbered from 1. Submenus also accept 0 to go back.
# Trello plan: Haris | Console menus and shared input checks.
def menu(title, choices, back=True):
    # Keep displaying the menu until the user enters a number in its valid range.
    print(f"\n=== {title} ===")
    for index in range(len(choices)):
        print(f"{index + 1}. {choices[index]}")
    if back:
        print("0. Back")
    minimum = 1
    if back:
        minimum = 0
    while True:
        answer = input("Option: ").strip()
        if answer.isdigit():
            try:
                number = int(answer)
                if minimum <= number <= len(choices):
                    return number
            except ValueError:
                pass
        print("Choose one of the menu numbers.")


# A blank answer during editing keeps the current value.
def ask_text(prompt, default=""):
    while True:
        value = input(prompt + ": ").strip()
        if value == "" and default != "":
            return default
        try:
            return bank_data.clean_text(value)
        except ValueError as error:
            print(error)


# Reuse the text prompt while showing the current value as the editing default.
def edit_text(label, value):
    return ask_text(f"{label} [{value}]", value)


# Ask for a whole number that is not below the supplied minimum.
def ask_number(label, minimum, default=""):
    while True:
        value = input(label + ": ").strip()
        if value == "" and default != "":
            value = default
        try:
            return bank_data.whole_number(value, minimum)
        except ValueError as error:
            print(error)


# Ask for a stock quantity, allowing up to three decimal places.
def ask_quantity(label, default=""):
    while True:
        value = input(label + ": ").strip()
        if value == "" and default != "":
            value = default
        try:
            return bank_data.read_quantity(value)
        except ValueError as error:
            print(error)


# Ask for a valid date and optionally recognize /cancel.
def ask_date(label, allow_cancel=False):
    while True:
        value = input(label + " (YYYY-MM-DD): ").strip()
        if allow_cancel and value.lower() == "/cancel":
            return ""
        try:
            return bank_data.valid_date(value)
        except ValueError as error:
            print(error)


# Keep asking until the user gives a clear yes-or-no response.
def yes_no(prompt):
    while True:
        answer = input(prompt + " (y/n): ").strip().lower()
        if answer == "y":
            return True
        if answer == "n":
            return False
        print("Enter y or n.")


# Normalize a new code and ensure that it is not already in use.
def new_code(records):
    value = input("New code (or /cancel): ").strip()
    if value.lower() == "/cancel":
        return ""
    try:
        code = bank_data.clean_code(value)
        if code in records:
            print("Code already exists.")
            return ""
        return code
    except ValueError as error:
        print(error)
        return ""


# Find one dictionary record by its case-insensitive code.
def find_record(records, label):
    value = input(label + " code: ").strip().upper()
    record = records.get(value)
    if record is None:
        print(f"{label} code not found.")
    return record


# Compare lowercase text and add each record only once, even if several fields match.
def search_records(records, query, fields):
    matches = []
    query = query.lower()
    for record in records:
        for field in fields:
            if query in record[field].lower():
                matches.append(record)
                break
    return matches


# Collect all fields needed to create or edit a product record.
# Trello plan: Haris | Product entry and editing.
def ask_product(code, existing=None, unit_locked=False):
    if existing is None:
        name = ask_text("Name")
        category = ask_text("Category")
        unit = ask_text("Unit of measure")
        quantity = ask_quantity("Quantity available")
        minimum = ask_quantity("Minimum stock")
    else:
        name = edit_text("Name", existing["name"])
        category = edit_text("Category", existing["category"])
        unit = existing["unit"]
        if unit_locked:
            print(f"Unit of measure is fixed at {unit} because this product is in the history.")
        else:
            unit = edit_text("Unit of measure", unit)
        old_quantity = bank_data.quantity_text(existing["quantity"])
        old_minimum = bank_data.quantity_text(existing["minimum"])
        quantity = ask_quantity(f"Quantity available [{old_quantity}]", old_quantity)
        minimum = ask_quantity(f"Minimum stock [{old_minimum}]", old_minimum)
    return {"code": code, "name": name, "category": category, "unit": unit,
            "quantity": quantity, "minimum": minimum}


# Ask for and validate either a donor phone number or email address.
# Trello plan: Aurimas | Donor contact and household information.
def ask_donor_contact(default=""):
    while True:
        if default == "":
            contact = ask_text("Phone or email")
        else:
            contact = edit_text("Phone or email", default)
        try:
            return bank_data.donor_contact(contact)
        except ValueError as error:
            print(error)


# Collect all fields needed to create or edit a donor record.
def ask_donor(code, existing=None):
    if existing is None:
        name = ask_text("Name")
        entity_type = ask_text("Entity type")
        municipality = ask_text("Municipality")
        contact = ask_donor_contact()
    else:
        name = edit_text("Name", existing["name"])
        entity_type = edit_text("Entity type", existing["type"])
        municipality = edit_text("Municipality", existing["municipality"])
        contact = ask_donor_contact(existing["contact"])
    return bank_data.make_donor(code, name, entity_type, municipality, contact)


# Collect household sizes and ensure children do not exceed all members.
def ask_household(existing=None):
    if existing is None:
        members = ask_number("Household members", 1)
        children = ask_number("Children", 0)
    else:
        old_members = str(existing["members"])
        old_children = str(existing["children"])
        members = ask_number(f"Household members [{old_members}]", 1, old_members)
        children = ask_number(f"Children [{old_children}]", 0, old_children)
    while children > members:
        print("Children cannot exceed household members.")
        children = ask_number("Children", 0)
    return members, children


# Collect all fields needed to create or edit a beneficiary family.
def ask_family(code, existing=None):
    if existing is None:
        name = ask_text("Responsible person")
        municipality = ask_text("Municipality")
        contact = ask_text("Contact")
        status = "inactive"
        if yes_no("Activate this family"):
            status = "active"
    else:
        name = edit_text("Responsible person", existing["name"])
        municipality = edit_text("Municipality", existing["municipality"])
        contact = edit_text("Contact", existing["contact"])
        status = existing["status"]
    members, children = ask_household(existing)
    return bank_data.make_family(code, name, municipality, str(members),
                                 str(children), contact, status)


# History keeps references by code. Protect those references when deleting products.
def product_has_history(code, history):
    for operation in history:
        for item in operation["items"]:
            if item["code"] == code:
                return True
    return False


# Remove a product only when its stock and history make deletion safe.
def remove_product(data, product):
    code = product["code"]
    if product["quantity"] != 0:
        print("Only products with zero stock can be removed.")
    elif (product_has_history(code, data["donations"])
          or product_has_history(code, data["distributions"])):
        print("This product appears in the history and cannot be removed.")
    elif yes_no(f"Remove {code}"):
        del data["products"][code]
        print("Product removed.")


# Prevent deletion of a donor referenced by recorded donations.
# Trello plan: Aurimas | Donor removal and donation history protection.
def remove_donor(data, donor):
    code = donor["code"]
    for operation in data["donations"]:
        if operation["owner_code"] == code:
            print("This donor has donations on record. Removing the donor would break its history.")
            return
    if yes_no(f"Remove {code}"):
        del data["donors"][code]
        print("Donor removed.")


# Replace a record in memory using its code as the dictionary key.
def save_record(records, record):
    records[record["code"]] = record
    print("Record updated in memory.")


# Run product add, edit, remove, search, and listing actions.
# Trello plan: Haris | Product management and search.
def manage_products(data):
    products = data["products"]
    choices = ["Add", "Edit", "Remove", "Find by code", "Search by name",
               "List all", "List by category", "List low stock"]
    choice = menu("Products", choices)
    while choice != 0:
        if choice == 1:
            code = new_code(products)
            if code != "":
                bank_data.add_unique(products, ask_product(code))
                print("Product added.")
        elif choice in [2, 3, 4]:
            product = find_record(products, "Product")
            if product is not None:
                # Keep the existing unit once operation totals depend on it.
                if choice == 2:
                    code = product["code"]
                    unit_locked = (product_has_history(code, data["donations"])
                                   or product_has_history(code, data["distributions"]))
                    save_record(products, ask_product(code, product, unit_locked))
                elif choice == 3:
                    remove_product(data, product)
                else:
                    bank_reports.show_inventory([product])
        elif choice == 5:
            matches = search_records(products.values(), ask_text("Part of name"), ["name"])
            bank_reports.show_inventory(matches)
        elif choice == 6:
            bank_reports.show_inventory(products.values())
        elif choice == 7:
            bank_reports.show_inventory(filter_category(products, ask_text("Category")))
        elif choice == 8:
            bank_reports.show_inventory(filter_stock(products, True))
        choice = menu("Products", choices)


# Print donor records in a compact table or explain when none match.
# Trello plan: Aurimas | Donor and family listings, searches, and status changes.
def show_donors(donors):
    if len(donors) == 0:
        print("No matching donors.")
    else:
        print("Code | Name | Entity type | Municipality | Contact")
        for donor in donors:
            print(f"{donor['code']} | {donor['name']} | {donor['type']} | "
                  f"{donor['municipality']} | {donor['contact']}")


# Print family records in a compact table or explain when none match.
def show_families(families):
    if len(families) == 0:
        print("No matching families.")
    else:
        print("Code | Responsible person | Municipality | Members | Children | Contact | Status")
        for family in families:
            print(f"{family['code']} | {family['name']} | {family['municipality']} | "
                  f"{family['members']} | {family['children']} | "
                  f"{family['contact']} | {family['status']}")


# Run donor add, edit, remove, search, and listing actions.
def manage_donors(data):
    donors = data["donors"]
    choices = ["Add", "Edit", "Remove", "Find by code", "List all",
               "Search by name or municipality"]
    choice = menu("Donors", choices)
    while choice != 0:
        if choice == 1:
            code = new_code(donors)
            if code != "":
                bank_data.add_unique(donors, ask_donor(code))
                print("Donor added.")
        elif choice in [2, 3, 4]:
            donor = find_record(donors, "Donor")
            if donor is not None:
                if choice == 2:
                    save_record(donors, ask_donor(donor["code"], donor))
                elif choice == 3:
                    remove_donor(data, donor)
                else:
                    show_donors([donor])
        elif choice == 5:
            show_donors(donors.values())
        elif choice == 6:
            query = ask_text("Part of name or municipality")
            show_donors(search_records(donors.values(), query, ["name", "municipality"]))
        choice = menu("Donors", choices)


# Let the user switch a family between active and inactive status.
def change_family_status(family):
    if yes_no(f"Activate family {family['code']}"):
        family["status"] = "active"
    else:
        family["status"] = "inactive"
    print(f"Family status: {family['status']}.")


# Run family add, edit, status, search, and listing actions.
def manage_families(data):
    families = data["families"]
    choices = ["Add", "Edit", "Set active or inactive", "Find by code",
               "List all", "List active", "Search by name or municipality"]
    choice = menu("Families", choices)
    while choice != 0:
        if choice == 1:
            code = new_code(families)
            if code != "":
                bank_data.add_unique(families, ask_family(code))
                print("Family added.")
        elif choice in [2, 3, 4]:
            family = find_record(families, "Family")
            if family is not None:
                if choice == 2:
                    save_record(families, ask_family(family["code"], family))
                elif choice == 3:
                    change_family_status(family)
                else:
                    show_families([family])
        elif choice == 5:
            show_families(families.values())
        elif choice == 6:
            active = []
            for family in families.values():
                if family["status"] == "active":
                    active.append(family)
            show_families(active)
        elif choice == 7:
            query = ask_text("Part of name or municipality")
            show_families(search_records(families.values(), query, ["name", "municipality"]))
        choice = menu("Families", choices)


# Return products whose category exactly matches the requested category.
# Trello plan: Haris | Inventory filtering and views.
def filter_category(products, category):
    matches = []
    for product in products.values():
        if product["category"].lower() == category.lower():
            matches.append(product)
    return matches


# Return either products below minimum stock or products with no stock.
def filter_stock(products, low_stock):
    matches = []
    for product in products.values():
        if low_stock and product["quantity"] < product["minimum"]:
            matches.append(product)
        elif not low_stock and product["quantity"] == 0:
            matches.append(product)
    return matches


# Display the selected inventory view and keep its submenu open.
def view_inventory(products):
    choices = ["Full inventory", "Alphabetical by name", "Grouped by category",
               "Filter by category", "Low stock", "Out of stock"]
    choice = menu("Inventory", choices)
    while choice != 0:
        if choice == 1:
            bank_reports.show_inventory(products.values())
        elif choice == 2:
            bank_reports.show_inventory(bank_reports.products_by_name(products))
        elif choice == 3:
            bank_reports.show_inventory(products.values(), True)
        elif choice == 4:
            bank_reports.show_inventory(filter_category(products, ask_text("Category")))
        elif choice == 5:
            bank_reports.show_inventory(filter_stock(products, True))
        elif choice == 6:
            bank_reports.show_inventory(filter_stock(products, False))
        choice = menu("Inventory", choices)


# For a basket, count what is already in the draft when checking remaining stock.
# Trello plan: Aurimas | Donation and basket entry, stock checks, and confirmation.
def ask_item_quantity(product, selected, distributing):
    available = product["quantity"] - selected
    if distributing and available == 0:
        print("No stock available for another line of this product.")
        return 0
    while True:
        value = input("Quantity (or /back, /cancel): ").strip()
        # Zero skips this line. Negative one tells the caller to discard the whole draft.
        if value.lower() == "/back":
            return 0
        if value.lower() == "/cancel":
            return -1
        try:
            quantity = bank_data.read_quantity(value)
            if quantity == 0:
                print("Enter a quantity greater than zero.")
            elif distributing and quantity > available:
                remaining = bank_data.quantity_text(available)
                print(f"Insufficient stock. Available: {remaining} {product['unit']}.")
            else:
                return quantity
        except ValueError as error:
            print(error)


# Build a draft in a separate list so cancellation leaves inventory untouched.
def collect_items(products, distributing):
    items = []
    print("Use /done to review or /cancel to discard the operation.")
    while True:
        code = input("Product code: ").strip().upper()
        if code == "/CANCEL":
            return []
        if code == "/DONE":
            return items
        if code not in products:
            print("Product code not found.")
            continue
        product = products[code]
        existing = None
        selected = 0
        for item in items:
            if item["code"] == code:
                existing = item
                selected = item["quantity"]
                break
        quantity = ask_item_quantity(product, selected, distributing)
        if quantity == -1:
            return []
        if quantity > 0:
            if existing is None:
                # Take a snapshot before later catalogue edits can change it.
                items.append({"code": code, "name": product["name"],
                              "category": product["category"], "unit": product["unit"],
                              "quantity": quantity})
            else:
                existing["quantity"] += quantity


# Choose the next operation number after the largest number already recorded.
def next_operation_number(history):
    largest = 0
    for operation in history:
        if operation["number"] > largest:
            largest = operation["number"]
    return largest + 1


# Record either a donor contribution or a distribution to an active family.
def record_operation(data, distributing):
    products = data["products"]
    if distributing:
        owner = find_record(data["families"], "Family")
        history = data["distributions"]
        title = "Distribution"
        if owner is not None and owner["status"] != "active":
            print("This family is inactive.")
            return
    else:
        owner = find_record(data["donors"], "Donor")
        history = data["donations"]
        title = "Donation"
    if owner is None:
        return
    if len(products) == 0:
        print("Add products before recording this operation.")
        return

    date = ask_date("Operation date or /cancel", True)
    if date == "":
        print("Operation cancelled.")
        return
    if distributing:
        # Show only products that can actually be added to a distribution basket.
        available = []
        for product in products.values():
            if product["quantity"] > 0:
                available.append(product)
        bank_reports.show_inventory(available)
        if len(available) == 0:
            return
    items = collect_items(products, distributing)
    if len(items) == 0:
        print("No items confirmed. Operation cancelled.")
        return

    # Donations and baskets share one sequence of operation numbers.
    number = next_operation_number(data["donations"] + data["distributions"])
    operation = {"number": number, "date": date, "owner_code": owner["code"],
                 "owner_name": owner["name"], "items": items}
    bank_reports.show_operation(operation)
    if not yes_no(f"Confirm {title.lower()}"):
        print("Operation cancelled.")
        return

    # Apply the confirmed transaction to inventory and then record it in the history.
    for item in items:
        product = products[item["code"]]
        if distributing:
            product["quantity"] -= item["quantity"]
        else:
            product["quantity"] += item["quantity"]
    history.append(operation)
    print(f"{title} {number} recorded.")


# Run the available statistical and history reports.
# Trello plan: Justas | Reports menu and date-range checks.
def reports_menu(data):
    choices = ["Quantity received per product", "Quantity distributed per product",
               "Donations by donor", "Baskets by family", "Families per municipality",
               "Donors per entity type", "Top three distributed products",
               "Received but never distributed", "Categories in both histories",
               "Activity between two dates"]
    choice = menu("Reports", choices)
    while choice != 0:
        if choice == 1:
            bank_reports.show_product_totals(data["donations"], data["products"])
        elif choice == 2:
            bank_reports.show_product_totals(data["distributions"], data["products"])
        elif choice == 3:
            donor = find_record(data["donors"], "Donor")
            if donor is not None:
                bank_reports.show_owner_history(data["donations"], donor["code"])
        elif choice == 4:
            family = find_record(data["families"], "Family")
            if family is not None:
                bank_reports.show_owner_history(data["distributions"], family["code"])
        elif choice == 5:
            bank_reports.show_counts(data["families"], "municipality")
        elif choice == 6:
            bank_reports.show_counts(data["donors"], "type")
        elif choice == 7:
            bank_reports.show_top_products(data["distributions"], data["products"])
        elif choice == 8:
            bank_reports.show_received_only(data)
        elif choice == 9:
            bank_reports.show_common_categories(data)
        elif choice == 10:
            start = ask_date("Start date")
            end = ask_date("End date")
            while end < start:
                print("End date must be on or after start date.")
                end = ask_date("End date")
            bank_reports.show_activity(data, start, end)
        choice = menu("Reports", choices)


# Load the data file and run the application's main menu until exit.
# Trello plan: Haris | Main menu, startup loading, and saving.
def main():
    data, writable = bank_data.load_data(DATA_FILE)
    # A partial load still supports viewing records. Block any writes to the original file.
    if not writable:
        print("Data opened read-only. Correct the file errors before saving or making changes.")
    choices = ["Manage products", "Manage donors", "Manage beneficiary families",
               "Record donation", "Distribute food basket", "View inventory",
               "Reports and statistics", "Save data", "Exit"]
    running = True
    while running:
        try:
            choice = menu("AZORES FOOD BANK", choices, False)
            if choice == 9:
                # Exit normally only after saving, unless the user confirms discarding changes.
                running = writable and not bank_data.save_data(DATA_FILE, data)
                if running and yes_no("Exit without saving this session"):
                    running = False
            elif not writable and choice in [1, 2, 3, 4, 5, 8]:
                print("This option requires a writable data file.")
            elif choice == 1:
                manage_products(data)
            elif choice == 2:
                manage_donors(data)
            elif choice == 3:
                manage_families(data)
            elif choice == 4:
                record_operation(data, False)
            elif choice == 5:
                record_operation(data, True)
            elif choice == 6:
                view_inventory(data["products"])
            elif choice == 7:
                reports_menu(data)
            elif choice == 8:
                bank_data.save_data(DATA_FILE, data)
        except (EOFError, KeyboardInterrupt):
            print("\nInput ended.")
            if writable and not bank_data.save_data(DATA_FILE, data):
                print("Changes from this session could not be saved.")
            running = False


if __name__ == "__main__":
    main()
