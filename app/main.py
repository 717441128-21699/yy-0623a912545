from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import orders, organize, stockout, delivery, base_data

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="牙科供应商订单协同服务",
    description="面向牙科供应商客服团队的订单整理、缺货回复、配送交接协同后端",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(base_data.router)
app.include_router(orders.router)
app.include_router(organize.router)
app.include_router(stockout.router)
app.include_router(delivery.router)


@app.get("/", tags=["健康检查"])
def health_check():
    return {
        "service": "牙科供应商订单协同服务",
        "version": "1.0.0",
        "status": "running",
        "workspaces": ["订单整理", "缺货回复", "配送交接"],
    }
