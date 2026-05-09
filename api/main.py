from fastapi import FastAPI, HTTPException, Header
import httpx
import os

app = FastAPI()

AUTH_URL = os.getenv("AUTH_URL", "http://auth:8001")

async def verify_token(authorization: str):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    token = authorization.split(" ")[1]
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{AUTH_URL}/verify", json={"token": token})
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return response.json()

@app.get("/data")
async def get_data(authorization: str = Header(...)):
    user = await verify_token(authorization)
    return {
        "message": "Secret data",
        "user": user["user"],
        "items": ["item1", "item2", "item3"]
    }

@app.get("/health")
async def health():
    return {"status": "ok"}
