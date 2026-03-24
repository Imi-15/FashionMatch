"""
agent/api.py — StyleMatch AI v2
Existing: /recommend /feedback /health
New: /signup /login /profile /save-outfit /outfits
"""
import time, os, json, sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

# Add parent dir so we can import database and auth
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.planner  import Planner
from agent.executor import Executor
from database import init_db, get_connection
from auth     import hash_password, verify_password, create_token, decode_token


class RecommendRequest(BaseModel):
    session_id:        str
    shoe_image_base64: str
    occasion:          str
    season:            str = "all"
    stature:           str = "all"

class FeedbackRequest(BaseModel):
    session_id: str
    outfit_id:  str
    accepted:   bool
    notes:      Optional[str] = None

class RecommendResponse(BaseModel):
    session_id:   str
    outfits:      list
    products:     dict
    ledger_tx_id: Optional[str] = None
    explorer_url: Optional[str] = None
    latency_ms:   float

class SignupRequest(BaseModel):
    username:         str
    email:            str
    password:         str
    style_preference: str = ""
    favorite_colors:  str = ""
    stature:          str = "all"

class LoginRequest(BaseModel):
    username: str
    password: str

class UpdateProfileRequest(BaseModel):
    style_preference: Optional[str] = None
    favorite_colors:  Optional[str] = None
    stature:          Optional[str] = None

class SaveOutfitRequest(BaseModel):
    outfit_id: str
    category:  str
    items:     list
    occasion:  str = ""
    season:    str = "all"
    image_url: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print("StyleMatch AI v2 ready")
    yield

app = FastAPI(title="StyleMatch AI", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

planner  = Planner()
executor = Executor(planner=planner)


def get_optional_user(x_token: str = Header(default="")) -> int:
    if not x_token: return 0
    try: return int(decode_token(x_token)["sub"])
    except: return 0

def require_auth(x_token: str = Header(default="")) -> int:
    if not x_token:
        raise HTTPException(status_code=401, detail="Login required")
    try: return int(decode_token(x_token)["sub"])
    except: raise HTTPException(status_code=401, detail="Invalid or expired token")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.0"}


@app.post("/recommend", response_model=RecommendResponse)
async def recommend(body: RecommendRequest, user_id: int = Depends(get_optional_user), x_user_id: str = Header(default="demo_user")):
    uid = str(user_id) if user_id else x_user_id
    t0  = time.monotonic()
    plan   = await planner.plan(body, uid)
    result = await executor.execute(plan, body, uid)
    return RecommendResponse(
        session_id=body.session_id, outfits=result.get("outfits", []),
        products=result.get("products_by_item", {}), ledger_tx_id=result.get("tx_id"),
        explorer_url=result.get("explorer_url"), latency_ms=round((time.monotonic()-t0)*1000,1)
    )


@app.post("/feedback")
async def feedback(body: FeedbackRequest, x_user_id: str = Header(default="demo_user")):
    return {"status": "ok", "outfit_id": body.outfit_id, "accepted": body.accepted}


@app.post("/signup")
async def signup(body: SignupRequest):
    if len(body.password) < 6: raise HTTPException(400, "Password must be at least 6 characters")
    if len(body.username) < 3: raise HTTPException(400, "Username must be at least 3 characters")
    conn = get_connection(); cursor = conn.cursor()
    if cursor.execute("SELECT id FROM users WHERE username=? OR email=?", (body.username, body.email)).fetchone():
        conn.close(); raise HTTPException(400, "Username or email already taken")
    cursor.execute("INSERT INTO users (username,email,password_hash,style_preference,favorite_colors,stature) VALUES (?,?,?,?,?,?)",
        (body.username,body.email,hash_password(body.password),body.style_preference,body.favorite_colors,body.stature))
    conn.commit(); uid = cursor.lastrowid; conn.close()
    return {"message": "Account created", "token": create_token(uid, body.username), "user_id": uid, "username": body.username}


@app.post("/login")
async def login(body: LoginRequest):
    conn = get_connection()
    user = conn.cursor().execute("SELECT id,username,password_hash FROM users WHERE username=?", (body.username,)).fetchone()
    conn.close()
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(401, "Incorrect username or password")
    return {"message": "Login successful", "token": create_token(user["id"], user["username"]), "user_id": user["id"], "username": user["username"]}


@app.get("/profile")
async def get_profile(user_id: int = Depends(require_auth)):
    conn = get_connection(); cursor = conn.cursor()
    user = cursor.execute("SELECT id,username,email,style_preference,favorite_colors,stature,created_at FROM users WHERE id=?", (user_id,)).fetchone()
    if not user: conn.close(); raise HTTPException(404, "User not found")
    outfits = cursor.execute("SELECT * FROM outfits WHERE user_id=? ORDER BY saved_at DESC", (user_id,)).fetchall()
    conn.close()
    return {
        "user": dict(user),
        "saved_outfits": [{"id":o["id"],"outfit_id":o["outfit_id"],"category":o["category"],"items":json.loads(o["items"]),"occasion":o["occasion"],"season":o["season"],"image_url":o["image_url"],"saved_at":o["saved_at"]} for o in outfits],
        "outfit_count": len(outfits)
    }


@app.put("/profile")
async def update_profile(body: UpdateProfileRequest, user_id: int = Depends(require_auth)):
    updates, values = [], []
    if body.style_preference is not None: updates.append("style_preference=?"); values.append(body.style_preference)
    if body.favorite_colors  is not None: updates.append("favorite_colors=?");  values.append(body.favorite_colors)
    if body.stature          is not None: updates.append("stature=?");           values.append(body.stature)
    if not updates: return {"message": "Nothing to update"}
    values.append(user_id)
    conn = get_connection(); conn.cursor().execute(f"UPDATE users SET {', '.join(updates)} WHERE id=?", values); conn.commit(); conn.close()
    return {"message": "Profile updated"}


@app.post("/save-outfit")
async def save_outfit(body: SaveOutfitRequest, user_id: int = Depends(require_auth)):
    conn = get_connection(); cursor = conn.cursor()
    if cursor.execute("SELECT id FROM outfits WHERE user_id=? AND outfit_id=?", (user_id, body.outfit_id)).fetchone():
        conn.close(); return {"message": "Already saved", "already_saved": True}
    cursor.execute("INSERT INTO outfits (user_id,outfit_id,category,items,occasion,season,image_url) VALUES (?,?,?,?,?,?,?)",
        (user_id,body.outfit_id,body.category,json.dumps(body.items),body.occasion,body.season,body.image_url))
    conn.commit(); new_id = cursor.lastrowid; conn.close()
    return {"message": "Outfit saved", "id": new_id}


@app.get("/outfits")
async def get_outfits(user_id: int = Depends(require_auth)):
    conn = get_connection()
    rows = conn.cursor().execute("SELECT * FROM outfits WHERE user_id=? ORDER BY saved_at DESC", (user_id,)).fetchall()
    conn.close()
    return {"outfits": [{"id":o["id"],"outfit_id":o["outfit_id"],"category":o["category"],"items":json.loads(o["items"]),"occasion":o["occasion"],"season":o["season"],"image_url":o["image_url"],"saved_at":o["saved_at"]} for o in rows]}


@app.delete("/outfits/{outfit_db_id}")
async def delete_outfit(outfit_db_id: int, user_id: int = Depends(require_auth)):
    conn = get_connection(); conn.cursor().execute("DELETE FROM outfits WHERE id=? AND user_id=?", (outfit_db_id, user_id)); conn.commit(); conn.close()
    return {"message": "Outfit removed"}
