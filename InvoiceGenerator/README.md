# Invoice Generator (Python)

A desktop invoice generator built for a college mini-project. It provides a
Tkinter GUI, stores data in a local SQLite database, and exports each
invoice as a formatted PDF.

## Features

- Add and store customers
- Build an invoice by adding multiple line items (description, quantity, unit price)
- Apply tax percentage and a flat discount
- Auto-generated invoice numbers (INV-0001, INV-0002, ...)
- Save invoice + line items to a local SQLite database (`invoices.db`)
- Generate a clean PDF invoice (saved in `generated_invoices/`)
- View invoice history, open past PDFs, or delete records

## Tech Stack

- **Python 3** — core language
- **Tkinter** — GUI (built into Python, no extra install)
- **SQLite3** — local database (built into Python)
- **ReportLab** — PDF generation

## Project Structure

```
invoice_generator/
├── main.py            # Tkinter GUI - entry point
├── database.py         # SQLite setup and CRUD functions
├── pdf_generator.py    # Builds the PDF invoice with reportlab
├── requirements.txt    # Python dependencies
└── README.md
```

When you run the app it will automatically create:
- `invoices.db` — the SQLite database file
- `generated_invoices/` — folder holding all generated invoice PDFs

## Setup & Run

1. Make sure you have Python 3.8+ installed.
2. Install the dependency:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the app:
   ```bash
   python main.py
   ```

## How to Use

1. **New Invoice tab**
   - Add a new customer (name is required) and click "Save New Customer",
     or pick an existing one from the dropdown.
   - Enter a line item (description, quantity, unit price) and click "Add Item".
     Repeat for each item.
   - Set tax % and discount if needed — the total updates live.
   - Click "Generate Invoice (PDF)". This saves the invoice to the database
     and creates a PDF in `generated_invoices/`.
2. **Invoice History tab**
   - See all past invoices.
   - Select one and click "Open PDF" to view it, or "Delete Invoice" to
     remove the database record.

## Possible Extensions (for report / viva)

- Add user authentication (login for different staff)
- Email the PDF invoice directly to the customer
- Add company logo / letterhead image to the PDF
- Export invoice history to Excel/CSV
- Add search/filter on the invoice history table
- Switch to a Flask web version for multi-user access

## Notes

- Currency is shown in INR (Rs.) — this can be changed in `pdf_generator.py`.
- Company details at the top of the PDF (name, address, email) are set as
  constants at the top of `pdf_generator.py` — edit them to your own details.
