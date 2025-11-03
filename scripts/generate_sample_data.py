from app.database import engine, create_db_and_tables, DATABASE_URL
from sqlmodel import Session
from app.models import Product

print("Using DATABASE_URL =", DATABASE_URL)

# Step 1: Create all database tables
create_db_and_tables()

# Step 2: Insert US-based sample data
with Session(engine) as s:
    products = [
        Product(product_id="USP1001", name="Men’s Premium Cotton T-Shirt", stock=30, unit_price=29.99, tax_percent=8.25),
        Product(product_id="USP1002", name="Women’s Classic Denim Jeans", stock=20, unit_price=59.99, tax_percent=8.25),
        Product(product_id="USP1003", name="Kids Graphic Hoodie", stock=15, unit_price=39.99, tax_percent=8.25),
        Product(product_id="USP1004", name="Leather Travel Wallet", stock=25, unit_price=49.99, tax_percent=8.25),
        Product(product_id="USP1005", name="Running Shoes – Model X", stock=10, unit_price=89.99, tax_percent=8.25),
        Product(product_id="USP1006", name="Casual Baseball Cap", stock=40, unit_price=19.99, tax_percent=8.25),
    ]

    s.add_all(products)
    s.commit()

    print(f"{len(products)} US-based sample products added successfully!")

