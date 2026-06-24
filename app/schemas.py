from pydantic import BaseModel, EmailStr, Field
from typing import List
from decimal import Decimal

class OrderItemInput(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0, description="A mennyiségnek nagyobbnak kell lennie mint 0")

class OrderCreateInput(BaseModel):
    user_id: int
    payment_method: str = Field(..., example="credit_card")
    items: List[OrderItemInput]

class OrderResponse(BaseModel):
    order_id: int
    status: str
    total_amount: Decimal
    message: str