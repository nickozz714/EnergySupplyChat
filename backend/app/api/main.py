from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import gezondheid, klanten

app = FastAPI(title="EnergySupplyChat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(gezondheid.router)
app.include_router(klanten.router)
