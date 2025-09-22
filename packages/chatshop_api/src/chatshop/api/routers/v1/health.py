from fastapi import APIRouter

router = APIRouter(tags=["health"])

@router.get("/healthz")
def healthz():
    return {"status": "ok"}

@router.get("/livez")
def livez():
    return {"status": "alive"}

@router.get("/readyz")
def readyz():
    return {"status": "ready"}

@router.get("/welcome")
def welcome():
    return {"message": "Welcome to the Demo Marketplace"}
