from fastapi import FastAPI
from .routes import router as ExpenseRouter

app = FastAPI()

# Routes register karna
app.include_router(ExpenseRouter, tags=["Expenses"], prefix="/expense")

@app.get("/", tags=["Root"])
async def read_root():
    return {"message": "Fintech Backend Running with MongoDB 🚀"}