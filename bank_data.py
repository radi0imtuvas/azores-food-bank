"""Validation and text-file storage for the Azores Food Bank."""

# Ownership comments describe responsibilities from the Trello project plan.

from os import replace


# Semicolons separate fields in the data file, so keep them out of text values.
# Trello plan: Haris | Shared text, code, and quantity validation.
def clean_text(value):
    value = value.strip()
    if value == "" or ";" in value or "\n" in value or "\r" in value:
        raise ValueError("Enter nonempty text without semicolons.")
    return value


# Normalize codes before dictionary lookup and duplicate checks.
def clean_code(value):
    value = value.strip().upper()
    if not value.isalnum():
        raise ValueError("Use letters and numbers only for the code.")
    return value


# Convert text to a whole number and enforce its minimum allowed value.
def whole_number(value, minimum):
    try:
        number = int(value)
    except ValueError:
        raise ValueError("Enter a whole number.")
    if number < minimum:
        raise ValueError(f"Enter a whole number of at least {minimum}.")
    return number


# Convert a quantity into whole thousandths for exact stock arithmetic.
def read_quantity(value):
    """Store quantities as whole thousandths for exact stock arithmetic."""
    value = value.strip()
    if value.startswith("-"):
        raise ValueError("Quantity cannot be negative.")
    parts = value.replace(",", ".").split(".")
    whole = parts[0]
    fraction = ""
    if len(parts) == 2:
        fraction = parts[1]
        if whole == "":
            whole = "0"
    if (len(parts) > 2 or not whole.isdigit()
            or (len(parts) == 2 and not fraction.isdigit())
            or len(fraction) > 3):
        raise ValueError("Enter a number like 12 or 12.375 (up to 3 decimals).")
    # Pad the decimal part to three places. For example, 2.5 becomes 2500.
    try:
        return int(whole) * 1000 + int((fraction + "000")[:3])
    except ValueError:
        raise ValueError("Enter a valid quantity.")


# Convert the stored thousandths back to readable quantities for display and saving.
def quantity_text(quantity):
    whole = quantity // 1000
    fraction = quantity % 1000
    if fraction == 0:
        return str(whole)
    return f"{whole}.{fraction:03d}".rstrip("0")


# Check that every character in a date component is an ASCII digit.
def all_date_digits(value):
    for character in value:
        if character not in "0123456789":
            return False
    return True


# Validate a date and return it unchanged in YYYY-MM-DD format.
def valid_date(value):
    value = value.strip()
    parts = value.split("-")
    if len(parts) == 3:
        year, month, day = parts
        if (len(year) == 4 and len(month) == 2 and len(day) == 2
                and all_date_digits(year + month + day)):
            year, month, day = int(year), int(month), int(day)
            days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            # A century year is a leap year only if it is divisible by 400.
            if year % 400 == 0 or (year % 4 == 0 and year % 100 != 0):
                days[1] = 29
            if year > 0 and 1 <= month <= 12 and 1 <= day <= days[month - 1]:
                return value
    raise ValueError("Enter a valid date in YYYY-MM-DD format.")


# Validate product fields and build a consistent product dictionary.
# Trello plan: Haris | Product validation and records.
def make_product(code, name, category, unit, quantity, minimum):
    return {"code": clean_code(code), "name": clean_text(name),
            "category": clean_text(category), "unit": clean_text(unit),
            "quantity": read_quantity(quantity), "minimum": read_quantity(minimum)}


# Validate a donor contact as either a basic email address or phone number.
# Trello plan: Aurimas | Donor contact and family field validation.
def donor_contact(value):
    value = clean_text(value)
    if "@" in value:
        parts = value.split("@")
        if len(parts) == 2 and parts[0] != "" and parts[1] != "":
            domain = parts[1]
            if "." in domain and not domain.startswith(".") and not domain.endswith("."):
                for character in value:
                    if character.isspace():
                        raise ValueError("An email address cannot contain spaces.")
                return value
    else:
        digits = 0
        for character in value:
            if character in "0123456789":
                digits += 1
            elif character not in "+()- ":
                raise ValueError("Enter a phone number or email address.")
        if digits >= 3:
            return value
    raise ValueError("Enter a phone number or email address.")


# Validate donor fields and build a consistent donor dictionary.
def make_donor(code, name, entity_type, municipality, contact):
    return {"code": clean_code(code), "name": clean_text(name),
            "type": clean_text(entity_type), "municipality": clean_text(municipality),
            "contact": donor_contact(contact)}


# Validate family fields and build a consistent beneficiary dictionary.
def make_family(code, name, municipality, members, children, contact, status):
    members = whole_number(members, 1)
    children = whole_number(children, 0)
    status = status.strip().lower()
    if children > members:
        raise ValueError("Children cannot exceed household members.")
    if status != "active" and status != "inactive":
        raise ValueError("Status must be active or inactive.")
    return {"code": clean_code(code), "name": clean_text(name),
            "municipality": clean_text(municipality), "members": members,
            "children": children, "contact": clean_text(contact), "status": status}


# Add a code-keyed record only when that code is not already present.
def add_unique(records, record):
    code = record["code"]
    if code in records:
        raise ValueError("Code already exists.")
    records[code] = record


# Dictionaries let us look up records by code. Lists keep operations in recording order.
# Trello plan: Justas | Project data model and record structure.
def empty_data():
    return {"products": {}, "donors": {}, "families": {},
            "donations": [], "distributions": []}


# Parse and add one product, donor, or family line from the data file.
# Trello plan: Haris | Loading and saving text records.
def load_master(fields, data):
    kind = fields[0]
    if kind == "PRODUCT" and len(fields) == 7:
        record = make_product(fields[1], fields[2], fields[3], fields[4],
                              fields[5], fields[6])
        add_unique(data["products"], record)
    elif kind == "DONOR" and len(fields) == 6:
        record = make_donor(fields[1], fields[2], fields[3], fields[4], fields[5])
        add_unique(data["donors"], record)
    elif kind == "FAMILY" and len(fields) == 8:
        record = make_family(fields[1], fields[2], fields[3], fields[4],
                             fields[5], fields[6], fields[7])
        add_unique(data["families"], record)
    else:
        raise ValueError("Unknown record type or incorrect number of fields.")


# Parse and validate one donation or distribution with all of its product lines.
def load_operation(fields, data, history, owners, numbers):
    # The first five fields describe the operation. Each item has five fields.
    if len(fields) < 10 or (len(fields) - 5) % 5 != 0:
        raise ValueError("Incomplete operation or product details.")
    number = whole_number(fields[1], 1)
    if number in numbers:
        raise ValueError("Duplicate operation number.")
    date = valid_date(fields[2])
    owner_code = clean_code(fields[3])
    owner_name = clean_text(fields[4])
    if owner_code not in owners:
        raise ValueError("Operation refers to an unknown donor or family.")

    items = []
    item_codes = set()
    # Product details are snapshots, preserving what was recorded at operation time.
    for index in range(5, len(fields), 5):
        code = clean_code(fields[index])
        quantity = read_quantity(fields[index + 4])
        if code not in data["products"] or code in item_codes or quantity == 0:
            raise ValueError("Operation contains an unknown or duplicate product or zero quantity.")
        items.append({"code": code, "name": clean_text(fields[index + 1]),
                      "category": clean_text(fields[index + 2]),
                      "unit": clean_text(fields[index + 3]), "quantity": quantity})
        item_codes.add(code)
    # Only add the operation to the history after every product line passes validation.
    history.append({"number": number, "date": date, "owner_code": owner_code,
                    "owner_name": owner_name, "items": items})
    numbers.add(number)


# Load valid records and report whether the complete file is safe to modify.
def load_data(filename):
    data = empty_data()
    readable = True
    operation_numbers = set()
    try:
        # Append mode creates a missing file without truncating an existing one.
        try:
            source = open(filename, "r", encoding="utf-8")
        except FileNotFoundError:
            with open(filename, "a", encoding="utf-8"):
                pass
            source = open(filename, "r", encoding="utf-8")
            print(f"Created {filename}.")
        with source:
            line_number = 0
            for line in source:
                line_number += 1
                line = line.strip()
                if line == "" or line.startswith("#"):
                    continue
                fields = line.split(";")
                try:
                    if fields[0] == "DONATION":
                        load_operation(fields, data, data["donations"],
                                       data["donors"], operation_numbers)
                    elif fields[0] == "DISTRIBUTION":
                        load_operation(fields, data, data["distributions"],
                                       data["families"], operation_numbers)
                    else:
                        load_master(fields, data)
                # Keep reading valid rows and flag the file so the menu can disable saving.
                except ValueError as error:
                    print(f"{filename}, line {line_number}: {error}")
                    readable = False
    except (OSError, UnicodeError) as error:
        print(f"Could not read {filename}: {error}")
        readable = False
    return data, readable


# Write one record as a semicolon-delimited line.
def write_record(file, fields):
    values = []
    for value in fields:
        values.append(str(value))
    file.write(";".join(values) + "\n")


# Save every product in the master-record file format.
def save_products(file, products):
    for product in products.values():
        write_record(file, ["PRODUCT", product["code"], product["name"],
                            product["category"], product["unit"],
                            quantity_text(product["quantity"]),
                            quantity_text(product["minimum"])])


# Save every donor in the master-record file format.
def save_donors(file, donors):
    for donor in donors.values():
        write_record(file, ["DONOR", donor["code"], donor["name"], donor["type"],
                            donor["municipality"], donor["contact"]])


# Save every family in the master-record file format.
def save_families(file, families):
    for family in families.values():
        write_record(file, ["FAMILY", family["code"], family["name"],
                            family["municipality"], family["members"], family["children"],
                            family["contact"], family["status"]])


# Save a complete donation or distribution history.
def save_operations(file, label, history):
    for operation in history:
        # Operation header fields come first, followed by repeating five-field item groups.
        fields = [label, operation["number"], operation["date"],
                  operation["owner_code"], operation["owner_name"]]
        for item in operation["items"]:
            fields.extend([item["code"], item["name"], item["category"],
                           item["unit"], quantity_text(item["quantity"])])
        write_record(file, fields)

# Save a complete snapshot safely by replacing the original only after writing succeeds.
def save_data(filename, data):
    temporary = filename + ".tmp"
    try:
        with open(temporary, "w", encoding="utf-8") as file:
            file.write("# Azores Food Bank data\n")
            # Write reference records first so loading can validate every operation code.
            save_products(file, data["products"])
            save_donors(file, data["donors"])
            save_families(file, data["families"])
            save_operations(file, "DONATION", data["donations"])
            save_operations(file, "DISTRIBUTION", data["distributions"])
        replace(temporary, filename)
    except OSError as error:
        print(f"Could not save {filename}: {error}")
        return False
    print("Data saved.")
    return True
