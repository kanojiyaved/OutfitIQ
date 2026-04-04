from fastapi import APIRouter

router = APIRouter(prefix="/api/users", tags=["users"])

@router.get("/me")
async def get_me():
    # Placeholder — wire up with JWT auth
    return {"message": "Auth not implemented yet"}
