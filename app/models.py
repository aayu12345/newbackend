from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

# 1. User jab data bhejega (Input Model)
class ExpenseSchema(BaseModel):
    amount: float = Field(..., gt=0, description="Expense amount must be positive")
    category: str = Field(..., min_length=1)
    sub_category: Optional[str] = "General" # Agar user ne select nahi kiya to 'General'
    date: datetime = Field(default_factory=datetime.now)
    note: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "amount": 250.0,
                "category": "Food",
                "sub_category": "Gym Diet",
                "date": "2025-10-25T14:30:00",
                "note": "Protein Shake"
            }
        }

# 2. Update Model (Agar user ko edit karna ho)
class UpdateExpenseModel(BaseModel):
    amount: Optional[float]
    category: Optional[str]
    sub_category: Optional[str]
    note: Optional[str]
    date: Optional[datetime]