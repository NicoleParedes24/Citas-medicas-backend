from fastapi import APIRouter

router = APIRouter(prefix="/citas", tags=["Citas"])
public_router = APIRouter(prefix="/public", tags=["Público"])
