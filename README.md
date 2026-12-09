# Azores Food Bank

## Run

Open a terminal in the cloned repository or the extracted GitHub ZIP folder.

```sh
python3 food_bank.py
```

On Windows, use `py food_bank.py` if your Python installation uses the `py` launcher.

The project includes fictional demonstration records. Keep a clean copy of
`food_bank.txt` if you want to reset the demo. To start empty, move the demo
file to another folder before running the program. The program will create
a new data file.

## Try the demo

1. Choose **6** (Inventory), then **5** for low stock or **6** for out-of-stock products.
2. Choose **4** on the main menu. Enter donor **D01**, a date such as
   **2026-02-11**, product **P01**, and quantity **2.5**. Enter **/done** at
   the product prompt, then **y** to confirm.
3. Choose **5** on the main menu. Enter active family **F01**, a date and the
   items for the basket. If a quantity exceeds the amount available, enter a
   lower quantity. Enter **/done** and confirm.
4. Choose **7**, then **7** for the top-three chart or **10** for a date
   report. Try **2026-02-01** to **2026-02-03**.
5. Choose **8** to save or **9** to save and exit.

In submenus, **0** goes back. During item entry, **/cancel** discards the
operation, **/back** at the quantity prompt skips that item, and **/done**
at the product prompt shows the summary. Enter **n** at confirmation to
discard the operation. In edit forms, press Enter to keep the displayed
value. Use letters and numbers for codes, decimal quantities with up to
three places, and dates in YYYY-MM-DD format.

If the app reports file errors at startup, inventory and reports can
still show valid records that were loaded. Correct the reported lines in
a copy of the text file and restart to resume changes.

## Files

- `food_bank.py` contains the terminal menus and workflows.
- `bank_data.py` contains validation and text-file persistence.
- `bank_reports.py` contains inventory formatting, report calculations and the chart.
- `food_bank.txt` contains the demonstration records.
- [project_report.docx](project_report.docx) is the editable report with the design, pseudocode, file format, test table and authorship declaration.
- [test_cases.csv](test_cases.csv) contains the same 19 test cases as a standalone table.
