import motor.motor_asyncio
import os
from dotenv import load_dotenv


# .env file load karo
load_dotenv()

# URL wahan se nikalo
MONGO_DETAILS = os.getenv("MONGO_URL")

# Agar URL nahi mila to error do (Safety Check)
if not MONGO_DETAILS:
    print("Error: MONGO_URL not found in .env file")

client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_DETAILS)

database = client.expense_tracker

# ============================
# COLLECTIONS
# ============================
expense_collection = database.get_collection("expenses_collection")
budget_collection = database.get_collection("budgets_collection")   # <--- NEW (Feature 7 & 8)
income_collection = database.get_collection("incomes_collection")   # <--- NEW (Feature 10)
user_collection = database.get_collection("users_collection")  # <--- NEW

# ============================
# HELPERS
# ============================
def expense_helper(expense) -> dict:
    return {
        "id": str(expense["_id"]),
        "amount": expense["amount"],
        "category": expense["category"],
        "sub_category": expense.get("sub_category", "General"),
        # Date ko String mein convert kar rahe hain taaki Frontend par error na aaye
        "date": str(expense["date"]), 
        "note": expense.get("note", ""),
    }

# NEW: Budget Helper
def budget_helper(budget) -> dict:
    return {
        "id": str(budget["_id"]),
        "category": budget["category"],
        "limit": budget["limit"],
    }

def user_helper(user) -> dict:
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "name": user["name"],
    }