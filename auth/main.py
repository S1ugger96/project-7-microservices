from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import jwt
import os
import psycopg2
import hashlib

app = FastAPI()

SECRET_KEY = os.getenv("SECRET_KEY", "supersecret")
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

def get_conn():
    return psycopg2.connect(
        host=DB_HOST, user=DB_USER,
        password=DB_PASSWORD, dbname=DB_NAME
    )

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(64) NOT NULL
        )
    """)
    cur.execute("""
        INSERT INTO users (username, password)
        VALUES ('admin', %s)
        ON CONFLICT DO NOTHING
    """, (hashlib.sha256("admin123".encode()).hexdigest(),))
    conn.commit()
    cur.close()
    conn.close()

init_db()

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/login")
def login(data: LoginRequest):
    conn = get_conn()
    cur = conn.cursor()
    hashed = hashlib.sha256(data.password.encode()).hexdigest()
    cur.execute("SELECT id FROM users WHERE username=%s AND password=%s",
                (data.username, hashed))
    user = cur.fetchone()
    cur.close()
    conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = jwt.encode({"user_id": user[0], "username": data.username}, SECRET_KEY, algorithm="HS256")
    return {"token": token}

@app.post("/verify")
def verify(data: dict):
    try:
        payload = jwt.decode(data["token"], SECRET_KEY, algorithms=["HS256"])
        return {"valid": True, "user": payload}
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.get("/health")
def health():
    return {"status": "ok"}
