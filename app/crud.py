from sqlmodel import Session, select
from .models import Product, Sale, SaleItem
from .database import engine
from typing import List, Dict, Tuple

def get_product_by_product_id(session: Session, pid: str) -> Product:
    return session.exec(select(Product).where(Product.product_id == pid)).first()

def update_stock(session: Session, product: Product, qty: int):
    product.stock = max(0, product.stock - qty)
    session.add(product)

def save_sale(session: Session, customer_email: str, items: List[dict], totals: dict, cash_paid: float, balance: float) -> Sale:
    sale = Sale(customer_email=customer_email,
                total_without_tax=totals['total_without_tax'],
                total_tax=totals['total_tax'],
                total=totals['net_total'],
                cash_paid=cash_paid,
                balance=balance)
    session.add(sale)
    session.commit()
    session.refresh(sale)
    for it in items:
        si = SaleItem(
            sale_id=sale.id,
            product_id=it['product_id'],
            product_name=it['product_name'],
            unit_price=it['unit_price'],
            quantity=it['quantity'],
            tax_percent=it['tax_percent'],
            total_price=it['line_total']
        )
        session.add(si)
    session.commit()
    return sale

def compute_totals(session: Session, items: List[dict]) -> dict:
    total_without_tax = 0.0
    total_tax = 0.0
    net_total = 0.0
    enriched = []
    for line in items:
        prod = get_product_by_product_id(session, line['product_id'])
        if not prod:
            raise ValueError(f"Product {line['product_id']} not found")
        qty = line['quantity']
        line_without_tax = prod.unit_price * qty
        tax_amt = line_without_tax * (prod.tax_percent / 100.0)
        line_total = line_without_tax + tax_amt
        total_without_tax += line_without_tax
        total_tax += tax_amt
        net_total += line_total
        enriched.append({
            'product_id': prod.product_id,
            'product_name': prod.name,
            'unit_price': prod.unit_price,
            'quantity': qty,
            'tax_percent': prod.tax_percent,
            'line_total': round(line_total, 2)
        })
    return {
        'items': enriched,
        'total_without_tax': round(total_without_tax, 2),
        'total_tax': round(total_tax, 2),
        'net_total': round(net_total, 2)
    }

