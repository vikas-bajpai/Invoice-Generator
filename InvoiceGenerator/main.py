"""
main.py
--------
Invoice Generator - College Project
GUI built with Tkinter. Data stored in SQLite. Invoices exported as PDF.

Run with:  python main.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import os
import subprocess
import sys

import database
import pdf_generator


class LoginWindow(tk.Tk):
    """Simple login screen shown before the main app opens."""

    def __init__(self):
        super().__init__()
        self.title("Invoice Generator - Login")
        self.geometry("360x260")
        self.resizable(False, False)

        database.init_db()
        self.logged_in_user = None

        container = ttk.Frame(self, padding=25)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Invoice Generator", font=("Segoe UI", 15, "bold")).pack(pady=(0, 5))
        ttk.Label(container, text="Please log in to continue", foreground="#6B7280").pack(pady=(0, 15))

        ttk.Label(container, text="Username").pack(anchor="w")
        self.username_entry = ttk.Entry(container)
        self.username_entry.pack(fill="x", pady=(0, 10))
        self.username_entry.focus()

        ttk.Label(container, text="Password").pack(anchor="w")
        self.password_entry = ttk.Entry(container, show="*")
        self.password_entry.pack(fill="x", pady=(0, 5))
        self.password_entry.bind("<Return>", lambda e: self._attempt_login())

        self.error_label = ttk.Label(container, text="", foreground="#DC2626")
        self.error_label.pack(anchor="w", pady=(0, 5))

        ttk.Button(container, text="Log In", command=self._attempt_login).pack(fill="x", pady=(10, 5))

        ttk.Label(
            container, text="Default login: admin / admin123",
            foreground="#9CA3AF", font=("Segoe UI", 8)
        ).pack(pady=(10, 0))

    def _attempt_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self.error_label.config(text="Please enter username and password.")
            return

        if database.verify_login(username, password):
            self.logged_in_user = username
            self.destroy()
        else:
            self.error_label.config(text="Invalid username or password.")
            self.password_entry.delete(0, tk.END)


class InvoiceApp(tk.Tk):
    def __init__(self, username="admin"):
        super().__init__()
        self.username = username
        self.title(f"Invoice Generator - Logged in as {username}")
        self.geometry("950x600")
        self.minsize(850, 550)

        database.init_db()

        # Holds the line items currently added to the invoice being built
        self.current_items = []
        self.customer_map = {}  # display string -> customer id

        self._build_ui()
        self._refresh_customer_dropdown()
        self._refresh_invoice_list()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.new_invoice_tab = ttk.Frame(notebook)
        self.history_tab = ttk.Frame(notebook)

        notebook.add(self.new_invoice_tab, text="New Invoice")
        notebook.add(self.history_tab, text="Invoice History")

        self._build_new_invoice_tab()
        self._build_history_tab()

    # ---------------- New Invoice Tab ----------------
    def _build_new_invoice_tab(self):
        frame = self.new_invoice_tab

        # ----- Customer section -----
        cust_frame = ttk.LabelFrame(frame, text="Customer")
        cust_frame.pack(fill="x", padx=10, pady=8)

        ttk.Label(cust_frame, text="Select existing customer:").grid(
            row=0, column=0, sticky="w", padx=5, pady=5)
        self.customer_combo = ttk.Combobox(cust_frame, state="readonly", width=40)
        self.customer_combo.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(cust_frame, text="or add new:").grid(row=0, column=2, padx=(20, 5))

        ttk.Label(cust_frame, text="Name").grid(row=1, column=0, sticky="w", padx=5)
        self.new_name = ttk.Entry(cust_frame, width=25)
        self.new_name.grid(row=1, column=1, padx=5, sticky="w")

        ttk.Label(cust_frame, text="Email").grid(row=1, column=2, sticky="w", padx=5)
        self.new_email = ttk.Entry(cust_frame, width=25)
        self.new_email.grid(row=1, column=3, padx=5, sticky="w")

        ttk.Label(cust_frame, text="Phone").grid(row=2, column=0, sticky="w", padx=5)
        self.new_phone = ttk.Entry(cust_frame, width=25)
        self.new_phone.grid(row=2, column=1, padx=5, sticky="w")

        ttk.Label(cust_frame, text="Address").grid(row=2, column=2, sticky="w", padx=5)
        self.new_address = ttk.Entry(cust_frame, width=25)
        self.new_address.grid(row=2, column=3, padx=5, sticky="w")

        ttk.Button(cust_frame, text="Save New Customer", command=self._save_new_customer).grid(
            row=3, column=1, pady=6, sticky="w")

        # ----- Line item entry -----
        item_frame = ttk.LabelFrame(frame, text="Add Line Item")
        item_frame.pack(fill="x", padx=10, pady=8)

        ttk.Label(item_frame, text="Description").grid(row=0, column=0, padx=5, pady=5)
        self.item_desc = ttk.Entry(item_frame, width=35)
        self.item_desc.grid(row=0, column=1, padx=5)

        ttk.Label(item_frame, text="Qty").grid(row=0, column=2, padx=5)
        self.item_qty = ttk.Entry(item_frame, width=8)
        self.item_qty.grid(row=0, column=3, padx=5)

        ttk.Label(item_frame, text="Unit Price").grid(row=0, column=4, padx=5)
        self.item_price = ttk.Entry(item_frame, width=10)
        self.item_price.grid(row=0, column=5, padx=5)

        ttk.Button(item_frame, text="Add Item", command=self._add_item).grid(
            row=0, column=6, padx=10)

        # ----- Items table -----
        columns = ("description", "qty", "price", "amount")
        self.items_tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for col, label, width in [
            ("description", "Description", 350),
            ("qty", "Qty", 80),
            ("price", "Unit Price", 120),
            ("amount", "Amount", 120),
        ]:
            self.items_tree.heading(col, text=label)
            self.items_tree.column(col, width=width, anchor="center" if col != "description" else "w")
        self.items_tree.pack(fill="both", expand=True, padx=10, pady=8)

        ttk.Button(frame, text="Remove Selected Item", command=self._remove_selected_item).pack(
            padx=10, anchor="w")

        # ----- Tax / discount / total -----
        totals_frame = ttk.Frame(frame)
        totals_frame.pack(fill="x", padx=10, pady=8)

        ttk.Label(totals_frame, text="Tax %").grid(row=0, column=0, padx=5)
        self.tax_entry = ttk.Entry(totals_frame, width=8)
        self.tax_entry.insert(0, "0")
        self.tax_entry.grid(row=0, column=1, padx=5)
        self.tax_entry.bind("<KeyRelease>", lambda e: self._update_total_preview())

        ttk.Label(totals_frame, text="Discount (Rs.)").grid(row=0, column=2, padx=5)
        self.discount_entry = ttk.Entry(totals_frame, width=10)
        self.discount_entry.insert(0, "0")
        self.discount_entry.grid(row=0, column=3, padx=5)
        self.discount_entry.bind("<KeyRelease>", lambda e: self._update_total_preview())

        ttk.Button(totals_frame, text="Generate Invoice (PDF)",
                   command=self._generate_invoice).grid(row=0, column=4, padx=20)

        self.total_label = ttk.Label(totals_frame, text="Total: Rs. 0.00",
                                      font=("Segoe UI", 11, "bold"))
        self.total_label.grid(row=0, column=5, padx=20)

    # ---------------- History Tab ----------------
    def _build_history_tab(self):
        frame = self.history_tab

        columns = ("invoice_no", "customer", "date", "total")
        self.history_tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        for col, label, width in [
            ("invoice_no", "Invoice No", 120),
            ("customer", "Customer", 250),
            ("date", "Date", 120),
            ("total", "Total (Rs.)", 120),
        ]:
            self.history_tree.heading(col, text=label)
            self.history_tree.column(col, width=width, anchor="center" if col != "customer" else "w")
        self.history_tree.pack(fill="both", expand=True, padx=10, pady=10)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", padx=10, pady=5)

        ttk.Button(btn_frame, text="Refresh", command=self._refresh_invoice_list).pack(
            side="left", padx=5)
        ttk.Button(btn_frame, text="Open PDF", command=self._open_selected_pdf).pack(
            side="left", padx=5)
        ttk.Button(btn_frame, text="Delete Invoice", command=self._delete_selected_invoice).pack(
            side="left", padx=5)

    # ------------------------------------------------------------------
    # Data helpers
    # ------------------------------------------------------------------
    def _refresh_customer_dropdown(self):
        customers = database.get_all_customers()
        self.customer_map = {f"{c['name']} ({c['id']})": c["id"] for c in customers}
        self.customer_combo["values"] = list(self.customer_map.keys())

    def _refresh_invoice_list(self):
        for row in self.history_tree.get_children():
            self.history_tree.delete(row)
        for inv in database.get_all_invoices():
            self.history_tree.insert(
                "", "end", iid=inv["id"],
                values=(inv["invoice_no"], inv["customer_name"], inv["date"],
                        f"{inv['total']:.2f}")
            )

    def _save_new_customer(self):
        name = self.new_name.get().strip()
        if not name:
            messagebox.showwarning("Missing info", "Customer name is required.")
            return
        database.add_customer(
            name, self.new_email.get().strip(),
            self.new_phone.get().strip(), self.new_address.get().strip()
        )
        for e in (self.new_name, self.new_email, self.new_phone, self.new_address):
            e.delete(0, tk.END)
        self._refresh_customer_dropdown()
        messagebox.showinfo("Saved", f"Customer '{name}' added.")

    def _add_item(self):
        desc = self.item_desc.get().strip()
        qty_raw = self.item_qty.get().strip()
        price_raw = self.item_price.get().strip()

        if not desc or not qty_raw or not price_raw:
            messagebox.showwarning("Missing info", "Please fill description, quantity and price.")
            return
        try:
            qty = float(qty_raw)
            price = float(price_raw)
        except ValueError:
            messagebox.showerror("Invalid input", "Quantity and price must be numbers.")
            return

        amount = qty * price
        self.current_items.append((desc, qty, price))
        self.items_tree.insert("", "end", values=(desc, f"{qty:g}", f"{price:.2f}", f"{amount:.2f}"))

        self.item_desc.delete(0, tk.END)
        self.item_qty.delete(0, tk.END)
        self.item_price.delete(0, tk.END)
        self._update_total_preview()

    def _remove_selected_item(self):
        selected = self.items_tree.selection()
        if not selected:
            return
        index = self.items_tree.index(selected[0])
        self.items_tree.delete(selected[0])
        del self.current_items[index]
        self._update_total_preview()

    def _update_total_preview(self):
        subtotal = sum(qty * price for _, qty, price in self.current_items)
        try:
            tax_percent = float(self.tax_entry.get() or 0)
        except ValueError:
            tax_percent = 0
        try:
            discount = float(self.discount_entry.get() or 0)
        except ValueError:
            discount = 0
        total = subtotal + subtotal * (tax_percent / 100) - discount
        self.total_label.config(text=f"Total: Rs. {total:.2f}")

    def _generate_invoice(self):
        self._update_total_preview()

        selection = self.customer_combo.get()
        if not selection or selection not in self.customer_map:
            messagebox.showwarning("Missing customer", "Please select a customer.")
            return
        if not self.current_items:
            messagebox.showwarning("No items", "Please add at least one line item.")
            return

        try:
            tax_percent = float(self.tax_entry.get() or 0)
            discount = float(self.discount_entry.get() or 0)
        except ValueError:
            messagebox.showerror("Invalid input", "Tax and discount must be numbers.")
            return

        customer_id = self.customer_map[selection]
        subtotal = sum(qty * price for _, qty, price in self.current_items)
        total = subtotal + subtotal * (tax_percent / 100) - discount
        invoice_no = database.generate_invoice_number()
        today = date.today().isoformat()

        invoice_id = database.save_invoice(
            invoice_no, customer_id, today, tax_percent, discount, total,
            self.current_items
        )

        invoice_row = database.get_invoice_by_id(invoice_id)
        items_rows = database.get_invoice_items(invoice_id)
        pdf_path = pdf_generator.generate_invoice_pdf(invoice_row, items_rows)

        messagebox.showinfo("Invoice Created", f"Invoice {invoice_no} saved.\nPDF: {pdf_path}")

        # Reset the form for the next invoice
        self.current_items = []
        for row in self.items_tree.get_children():
            self.items_tree.delete(row)
        self.tax_entry.delete(0, tk.END)
        self.tax_entry.insert(0, "0")
        self.discount_entry.delete(0, tk.END)
        self.discount_entry.insert(0, "0")
        self._update_total_preview()
        self._refresh_invoice_list()

    # ---------------- History actions ----------------
    def _get_selected_invoice_id(self):
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showinfo("Select invoice", "Please select an invoice from the list.")
            return None
        return int(selected[0])

    def _open_selected_pdf(self):
        invoice_id = self._get_selected_invoice_id()
        if invoice_id is None:
            return
        invoice_row = database.get_invoice_by_id(invoice_id)
        pdf_path = os.path.join(pdf_generator.OUTPUT_DIR, f"{invoice_row['invoice_no']}.pdf")
        if not os.path.exists(pdf_path):
            messagebox.showerror("Not found", "PDF file not found. Try regenerating the invoice.")
            return
        try:
            if sys.platform == "win32":
                os.startfile(pdf_path)
            elif sys.platform == "darwin":
                subprocess.run(["open", pdf_path])
            else:
                subprocess.run(["xdg-open", pdf_path])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open PDF automatically.\nFile is at:\n{pdf_path}")

    def _delete_selected_invoice(self):
        invoice_id = self._get_selected_invoice_id()
        if invoice_id is None:
            return
        if messagebox.askyesno("Confirm delete", "Delete this invoice record? (PDF file will remain on disk)"):
            database.delete_invoice(invoice_id)
            self._refresh_invoice_list()


if __name__ == "__main__":
    login = LoginWindow()
    login.mainloop()

    if login.logged_in_user:
        app = InvoiceApp(username=login.logged_in_user)
        app.mainloop()
