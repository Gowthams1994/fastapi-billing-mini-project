from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime

class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: str = Field(index=True, unique=True)
    name: str
    stock: int = 0
    unit_price: float
    tax_percent: float = 0.0

class SaleItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    sale_id: Optional[int] = Field(default=None, foreign_key="sale.id")
    product_id: str
    product_name: str
    unit_price: float
    quantity: int
    tax_percent: float
    total_price: float   # price * qty including tax

class Sale(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_email: Optional[str]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    total_without_tax: float = 0.0
    total_tax: float = 0.0
    total: float = 0.0
    cash_paid: float = 0.0
    balance: float = 0.0

