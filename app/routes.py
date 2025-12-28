from fastapi import APIRouter, Body, HTTPException, Header
from passlib.context import CryptContext
from .database import (
    expense_collection,
    budget_collection,
    income_collection,
    user_collection, # NEW
    expense_helper,
    budget_helper,
    user_helper # NEW
)
from bson.objectid import ObjectId
from datetime import datetime

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ============================
# 0. AUTHENTICATION (Login/Signup)
# ============================

@router.post("/register", response_description="Register User")
async def register_user(user: dict = Body(...)):
    # Check if email exists
    existing_user = await user_collection.find_one({"email": user["email"]})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already exists")
    
    # Hash password
    user["password"] = pwd_context.hash(user["password"])
    
    new_user = await user_collection.insert_one(user)
    created_user = await user_collection.find_one({"_id": new_user.inserted_id})
    return user_helper(created_user)

@router.post("/login", response_description="Login User")
async def login_user(data: dict = Body(...)):
    user = await user_collection.find_one({"email": data["email"]})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or password")
    
    if not pwd_context.verify(data["password"], user["password"]):
        raise HTTPException(status_code=400, detail="Invalid email or password")
        
    return {"user_id": str(user["_id"]), "name": user["name"]}

# ============================
# 1. EXPENSE MANAGEMENT
# ============================

@router.post("/", response_description="Add new expense")
async def add_expense_data(expense: dict = Body(...), user_id: str = Header(...)):
    if "date" not in expense:
        expense["date"] = datetime.now()
    else:
        if isinstance(expense["date"], str):
            try:
                expense["date"] = datetime.fromisoformat(expense["date"].replace("Z", ""))
            except:
                expense["date"] = datetime.now()
    
    # Tag expense with User ID
    expense["user_id"] = user_id
    
    new_expense = await expense_collection.insert_one(expense)
    created_expense = await expense_collection.find_one({"_id": new_expense.inserted_id})
    return expense_helper(created_expense)

@router.get("/", response_description="Retrieve expenses")
async def get_expenses(user_id: str = Header(...)):
    expenses = []
    # Sirf us user ka data filtering
    async for expense in expense_collection.find({"user_id": user_id}).sort("date", -1):
        expenses.append(expense_helper(expense))
    return expenses

@router.delete("/{id}", response_description="Delete expense")
async def delete_expense(id: str, user_id: str = Header(...)):
    # Ensure user deletes only their own data
    delete_result = await expense_collection.delete_one({"_id": ObjectId(id), "user_id": user_id})
    if delete_result.deleted_count == 1:
        return {"message": "Expense deleted successfully"}
    raise HTTPException(status_code=404, detail="Expense not found")

# ============================
# 2. BUDGET MANAGEMENT
# ============================

@router.post("/budget", response_description="Set Budget")
async def set_budget(budget: dict = Body(...), user_id: str = Header(...)):
    budget["user_id"] = user_id
    
    existing = await budget_collection.find_one({"category": budget["category"], "user_id": user_id})
    if existing:
        await budget_collection.update_one(
            {"_id": existing["_id"]}, 
            {"$set": {"limit": budget["limit"]}}
        )
        return {"message": "Budget updated"}
    
    await budget_collection.insert_one(budget)
    return {"message": "Budget created"}

@router.get("/analysis/budget-status")
async def get_budget_status(user_id: str = Header(...)):
    budgets = []
    async for b in budget_collection.find({"user_id": user_id}):
        budgets.append(budget_helper(b))
    
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}}
    ]
    spending_data = await expense_collection.aggregate(pipeline).to_list(length=100)
    spending_map = {item["_id"]: item["total"] for item in spending_data}
    
    result = []
    for b in budgets:
        cat = b["category"]
        limit = b["limit"]
        spent = spending_map.get(cat, 0.0)
        result.append({
            "category": cat,
            "limit": limit,
            "spent": spent,
            "percentage": round((spent / limit) * 100, 1) if limit > 0 else 100
        })
    return result

# ============================
# 3. ANALYTICS (Filtered by User)
# ============================

@router.get("/summary")
async def get_summary(user_id: str = Header(...)):
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": "$category", "total_amount": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        {"$sort": {"total_amount": -1}}
    ]
    analytics_data = await expense_collection.aggregate(pipeline).to_list(length=100)
    grand_total = sum(item["total_amount"] for item in analytics_data)
    formatted_data = [{"category": item["_id"], "total": item["total_amount"]} for item in analytics_data]
    return {"grand_total": grand_total, "breakdown": formatted_data}

@router.get("/analysis/food")
async def get_food_analysis(user_id: str = Header(...)):
    pipeline = [
        { "$match": { "category": "Food", "user_id": user_id } },
        { "$group": { "_id": "$sub_category", "total": { "$sum": "$amount" } } }
    ]
    data = await expense_collection.aggregate(pipeline).to_list(length=100)
    total = sum(item['total'] for item in data)
    result = [{"sub_category": i['_id'] or "General", "amount": i['total'], "percentage": round((i['total']/total)*100, 1) if total else 0} for i in data]
    return {"total_food_expense": total, "breakdown": result}

@router.get("/analysis/trend")
async def get_monthly_trend(user_id: str = Header(...)):
    pipeline = [
        {"$match": {"user_id": user_id, "date": {"$type": "date"}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$date"}}, "daily_total": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}}
    ]
    data = await expense_collection.aggregate(pipeline).to_list(length=365)
    return [{"date": item["_id"], "amount": item["daily_total"]} for item in data]

@router.get("/analysis/weekly")
async def get_weekly_analysis(user_id: str = Header(...)):
    pipeline = [
        {"$match": {"user_id": user_id, "date": {"$type": "date"}}},
        {"$group": {"_id": {"$dayOfWeek": "$date"}, "total": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}}
    ]
    data = await expense_collection.aggregate(pipeline).to_list(length=7)
    result = {i: 0 for i in range(1, 8)}
    for item in data:
        result[item["_id"]] = item["total"]
    return [{"day": k, "amount": v} for k, v in result.items()]

@router.get("/analysis/heatmap")
async def get_heatmap_data(user_id: str = Header(...)):
    pipeline = [
        {"$match": {"user_id": user_id, "date": {"$type": "date"}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$date"}}, "total": {"$sum": "$amount"}}}
    ]
    return await expense_collection.aggregate(pipeline).to_list(length=365)