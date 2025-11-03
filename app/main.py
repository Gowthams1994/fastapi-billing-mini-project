from fastapi import FastAPI, Request, Depends, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session
from .database import create_db_and_tables, get_session
from . import crud, models, utils
from .schemas import CreateBillRequest
import os
from dotenv import load_dotenv
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from io import BytesIO
import smtplib
from email.message import EmailMessage
from fastapi import HTTPException
from . import models
from sqlmodel import select
from fastapi.responses import RedirectResponse


load_dotenv()

app = FastAPI()
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

@app.get("/", response_class=HTMLResponse)
def billing_page(request: Request):
    # Page 1 template: create bill
    return templates.TemplateResponse("page1.html", {"request": request})

@app.post("/api/generate-bill")
async def generate_bill(payload: CreateBillRequest, background_tasks: BackgroundTasks):
    # server-side calculate totals
    from .database import engine
    with Session(engine) as session:
        try:
            items = [it.dict() for it in payload.items]
            totals = crud.compute_totals(session, items)
        except Exception as e:
            return {"error": str(e)}
        # calculate rounded/rounded-down etc: we'll round to nearest rupee
        net_total = totals['net_total']
        rounded = round(net_total)  # simplest
        # decide rounding difference if you want 'rounded down value of purchased items net price' per screenshot:
        rounding_diff = rounded - net_total

        cash_paid = payload.cash_paid
        balance_to_return = round(cash_paid - net_total, 2)
        # compute denominations using integer rupees (drop paise)
        change_amount = int(balance_to_return) if balance_to_return > 0 else 0
        avail = {
            500: payload.denominations.n500,
            50: payload.denominations.n50,
            20: payload.denominations.n20,
            10: payload.denominations.n10,
            5: payload.denominations.n5,
            2: payload.denominations.n2,
            1: payload.denominations.n1
        }
        change_breakdown, leftover = utils.make_change(change_amount, avail)

                # Save sale to DB
        sale = crud.save_sale(session, payload.customer_email, totals['items'], totals, cash_paid, balance_to_return)
        session.add(sale)
        session.flush()   # ensures ID is created before commit
        sale_id = sale.id  # store the ID before session is detached
        print(f"✅ Sale created with ID: {sale_id}")

        # update stocks
        for it in totals['items']:
            prod = session.exec(select(models.Product).where(models.Product.product_id == it['product_id'])).first()
            if prod:
                prod.stock = max(0, prod.stock - it['quantity'])
                session.add(prod)

        session.commit()


    # generate PDF invoice bytes
    pdf_bytes = generate_invoice_pdf(sale_id, totals, change_breakdown, balance_to_return, payload.customer_email)
    # persist pdf to file
    pdf_path = f"app/static/invoices/invoice_{sale_id}.pdf"
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes.getvalue())

    # send email asynchronously
    if payload.customer_email:
        background_tasks.add_task(send_email_with_attachment, payload.customer_email, pdf_bytes.getvalue(), f"invoice_{sale_id}.pdf")

    return {
        "sale_id": sale_id,
        "totals": totals,
        "rounded_total": rounded,
        "balance_to_return": balance_to_return,
        "change_breakdown": change_breakdown,
        "leftover_unable_to_provide": leftover,
        "invoice_path": pdf_path
    }
def generate_invoice_pdf(sale_id, totals, change_breakdown, balance, customer_email):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from io import BytesIO

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30, bottomMargin=30, leftMargin=30, rightMargin=30)
    styles = getSampleStyleSheet()
    elements = []

    # --- Title ---
    title = Paragraph(f"<b>Billing Page - Invoice #{sale_id}</b>", styles["Title"])
    elements.append(title)
    elements.append(Spacer(1, 10))

    # --- Customer Info ---
    elements.append(Paragraph(f"<b>Customer Email:</b> {customer_email or 'N/A'}", styles["Normal"]))
    elements.append(Spacer(1, 10))

    # --- Table Header ---
    data = [["Product ID", "Product Name", "Unit Price", "Quantity", "Purchase Price", "Tax %", "Tax Amount", "Total Price"]]

    # --- Add items ---
    for it in totals["items"]:
        row = [
            it.get("product_id", ""),
            it.get("product_name", ""),
            f"{it['unit_price']:.2f}",
            str(it["quantity"]),
            f"{it['purchase_price']:.2f}" if "purchase_price" in it else f"{it['unit_price']:.2f}",
            f"{it['tax_percent']:.2f}",
            f"{it['tax_amount']:.2f}" if "tax_amount" in it else f"{(it['unit_price'] * it['quantity'] * it['tax_percent'] / 100):.2f}",
            f"{it['line_total']:.2f}"
        ]
        data.append(row)

    # --- Table Styling ---
    table = Table(data, colWidths=[50, 100, 60, 50, 70, 40, 60, 70])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))

    # --- Totals ---
    summary = [
        f"Total price without tax: {totals['total_without_tax']:.2f}",
        f"Total tax payable: {totals['total_tax']:.2f}",
        f"Net price of purchased items: {totals['net_total']:.2f}",
        f"Cash paid: {balance + totals['net_total']:.2f}",
        f"Balance payable to customer: {balance:.2f}",
    ]
    for line in summary:
        elements.append(Paragraph(line, styles["Normal"]))
    elements.append(Spacer(1, 20))

    # --- Denominations ---
    elements.append(Paragraph("<b>Balance Denomination:</b>", styles["Normal"]))
    for d in [500, 100, 50, 20, 10, 5, 2, 1]:
        elements.append(Paragraph(f"{d}: {change_breakdown.get(d, 0)}", styles["Normal"]))

    doc.build(elements)
    buffer.seek(0)
    return buffer

def send_email_with_attachment(to_email: str, pdf_bytes: bytes, filename: str):
    # simple SMTP using environment config
    SMTP_HOST = os.getenv("SMTP_HOST")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASS = os.getenv("SMTP_PASS")
    if not SMTP_HOST or not SMTP_USER:
        # SMTP not configured: skip sending
        print("SMTP not configured. Skipping email.")
        return
    msg = EmailMessage()
    msg["Subject"] = "Your Invoice"
    msg["From"] = SMTP_USER
    msg["To"] = to_email
    msg.set_content("Please find your invoice attached.")
    msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=filename)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.starttls()
        s.login(SMTP_USER, SMTP_PASS)
        s.send_message(msg)
# --- New endpoints to view purchases / invoices ---

@app.get("/purchases", response_class=HTMLResponse)
def list_purchases(request: Request, email: str = None):
    """List purchases. If email provided, filter by customer_email."""
    from .database import engine
    with Session(engine) as session:
        if email:
            stmt = select(models.Sale).where(models.Sale.customer_email == email).order_by(models.Sale.created_at.desc())
        else:
            stmt = select(models.Sale).order_by(models.Sale.created_at.desc())
        sales = session.exec(stmt).all()
    # Render a simple HTML list
    html = "<h2>Purchases</h2>"
    html += "<p><a href='/'>Back to Billing</a></p>"
    if email:
        html += f"<p>Filtering for: <strong>{email}</strong></p>"
    html += "<ul>"
    for s in sales:
        html += f"<li>Sale #{s.id} - {s.customer_email or 'N/A'} - {s.created_at} - <a href='/purchases/{s.id}'>View</a></li>"
    html += "</ul>"
    return HTMLResponse(content=html)


@app.get("/purchases/{sale_id}", response_class=HTMLResponse)
def view_purchase(request: Request, sale_id: int):
    from .database import engine
    with Session(engine) as session:
        sale = session.get(models.Sale, sale_id)
        if not sale:
            raise HTTPException(status_code=404, detail="Sale not found")
        items = session.exec(select(models.SaleItem).where(models.SaleItem.sale_id == sale_id)).all()
    # compute change breakdown from stored data if you stored it; otherwise compute empty dict
    change = {}
    # We will attempt to read existing PDF if exists: invoice path is app/static/invoices/invoice_{sale.id}.pdf
    return templates.TemplateResponse("page2.html", {"request": request, "sale": sale, "items": items, "change": change})


@app.get("/invoices/{sale_id}/pdf")
def invoice_pdf(sale_id: int):
    # Serve the generated PDF file saved by generate_bill
    pdf_path = f"app/static/invoices/invoice_{sale_id}.pdf"
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="Invoice not found")
    return FileResponse(pdf_path, media_type="application/pdf", filename=f"invoice_{sale_id}.pdf")


@app.get("/invoices/{sale_id}")
def invoice_view(sale_id: int):
    # Redirect to purchases page / show the page2 for convenience
    return RedirectResponse(url=f"/purchases/{sale_id}")

