from fastapi import APIRouter

router = APIRouter()


@router.post("/orders")
def create_order(payload: dict):
    return payload
