
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import Base, engine, migrate_order_columns, migrate_product_columns
from .demo_data import seed_demo_data
from .routers import auth, products, orders, payments


# Create database tables
Base.metadata.create_all(bind=engine)
migrate_product_columns()
migrate_order_columns()
seed_demo_data()


# Initialize FastAPI
app = FastAPI(
    title="KhetSe - Farmer to Consumer Marketplace",
    description="A marketplace connecting farmers directly with customers",
    version="1.0.0"
)


# CORS settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Register routers
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(payments.router)


# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOADS_DIR = os.path.abspath(
    os.path.join(BASE_DIR, "..", "uploads")
)

FRONTEND_DIR = os.path.abspath(
    os.path.join(BASE_DIR, "..", "..", "frontend")
)


# Create uploads directory
os.makedirs(UPLOADS_DIR, exist_ok=True)


# API health check
@app.get("/api/health")
def health_check():
    return {
        "success": True,
        "message": "KhetSe backend is running!"
    }


# Welcome route
@app.get("/api")
def welcome():
    return {
        "application": "KhetSe",
        "message": "Welcome to KhetSe Farmer Marketplace"
    }


# Serve uploaded images
app.mount(
    "/uploads",
    StaticFiles(directory=UPLOADS_DIR),
    name="uploads"
)


# Serve frontend
if os.path.isdir(FRONTEND_DIR):
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIR, html=True),
        name="frontend"
    )
