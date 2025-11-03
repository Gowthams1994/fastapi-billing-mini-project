from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional

class BillLine(BaseModel):
    product_id: str
    quantity: int

class DenominationsInput(BaseModel):
    n500: int = Field(0, alias="500")
    n50: int = Field(0, alias="50")
    n20: int = Field(0, alias="20")
    n10: int = Field(0, alias="10")
    n5: int = Field(0, alias="5")
    n2: int = Field(0, alias="2")
    n1: int = Field(0, alias="1")

    model_config = {
        "populate_by_name": True
    }

class CreateBillRequest(BaseModel):
    customer_email: Optional[EmailStr]
    items: List[BillLine]
    denominations: DenominationsInput
    cash_paid: float

