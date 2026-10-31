"""
pdf_generator.py
------------------
Builds a professional-looking PDF invoice using reportlab.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
)
from reportlab.lib.enums import TA_RIGHT, TA_LEFT

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_invoices")
os.makedirs(OUTPUT_DIR, exist_ok=True)

COMPANY_NAME = "Bright Tech Solutions"
COMPANY_ADDRESS = "123 MG Road, Lucknow, Uttar Pradesh, India"
COMPANY_EMAIL = "billing@brighttech.example.com"
COMPANY_PHONE = "+91 98765 43210"


def generate_invoice_pdf(invoice, items):
    """
    invoice: sqlite3.Row with fields invoice_no, date, customer_name, email,
             phone, address, tax_percent, discount, total
    items:   list of sqlite3.Row with description, quantity, unit_price
    Returns the path to the generated PDF file.
    """
    filename = f"{invoice['invoice_no']}.pdf"
    filepath = os.path.join(OUTPUT_DIR, filename)

    doc = SimpleDocTemplate(
        filepath, pagesize=A4,
        topMargin=20 * mm, bottomMargin=20 * mm,
        leftMargin=20 * mm, rightMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle", parent=styles["Title"], alignment=TA_LEFT,
        fontSize=22, textColor=colors.HexColor("#1F2937"),
    )
    normal = styles["Normal"]
    right_align = ParagraphStyle("Right", parent=normal, alignment=TA_RIGHT)
    heading = ParagraphStyle(
        "SectionHeading", parent=normal, fontSize=11,
        textColor=colors.HexColor("#374151"), spaceAfter=4, fontName="Helvetica-Bold",
    )

    story = []

    # ---- Header: company name + invoice title ----
    header_table = Table(
        [[
            Paragraph(f"<b>{COMPANY_NAME}</b><br/>{COMPANY_ADDRESS}<br/>"
                      f"{COMPANY_EMAIL} | {COMPANY_PHONE}", normal),
            Paragraph(f"<b>INVOICE</b><br/># {invoice['invoice_no']}<br/>"
                      f"Date: {invoice['date']}", right_align),
        ]],
        colWidths=[100 * mm, 70 * mm],
    )
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 10 * mm))

    # ---- Bill To section ----
    story.append(Paragraph("BILL TO", heading))
    bill_to_text = f"<b>{invoice['customer_name']}</b><br/>"
    if invoice["address"]:
        bill_to_text += f"{invoice['address']}<br/>"
    if invoice["email"]:
        bill_to_text += f"{invoice['email']}<br/>"
    if invoice["phone"]:
        bill_to_text += f"{invoice['phone']}"
    story.append(Paragraph(bill_to_text, normal))
    story.append(Spacer(1, 8 * mm))

    # ---- Line items table ----
    table_data = [["#", "Description", "Qty", "Unit Price (Rs.)", "Amount (Rs.)"]]
    subtotal = 0.0
    for idx, item in enumerate(items, start=1):
        amount = item["quantity"] * item["unit_price"]
        subtotal += amount
        table_data.append([
            str(idx),
            item["description"],
            f"{item['quantity']:g}",
            f"{item['unit_price']:.2f}",
            f"{amount:.2f}",
        ])

    items_table = Table(
        table_data,
        colWidths=[10 * mm, 78 * mm, 18 * mm, 32 * mm, 32 * mm],
        repeatRows=1,
    )
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 6 * mm))

    # ---- Totals section ----
    tax_percent = invoice["tax_percent"] or 0
    discount = invoice["discount"] or 0
    tax_amount = subtotal * (tax_percent / 100)
    grand_total = subtotal + tax_amount - discount

    totals_data = [
        ["Subtotal", f"Rs. {subtotal:.2f}"],
        [f"Tax ({tax_percent:g}%)", f"Rs. {tax_amount:.2f}"],
        ["Discount", f"- Rs. {discount:.2f}"],
        ["Total", f"Rs. {grand_total:.2f}"],
    ]
    totals_table = Table(totals_data, colWidths=[140 * mm, 30 * mm])
    totals_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("LINEABOVE", (0, -1), (-1, -1), 0.75, colors.HexColor("#1F2937")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(totals_table)
    story.append(Spacer(1, 14 * mm))

    story.append(Paragraph(
        "Thank you for your business!", ParagraphStyle(
            "Footer", parent=normal, textColor=colors.HexColor("#6B7280"), fontSize=9
        )
    ))

    doc.build(story)
    return filepath
