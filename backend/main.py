from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from backend.api.routes import router

# .envファイルから環境変数を読み込む
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

app = FastAPI(
    title="AI Video Clipper",
    description="YouTube動画から面白い切り抜きを自動生成するAPI",
    version="0.1.0",
)

app.include_router(router, prefix="/api")


@app.get("/")
async def root() -> dict:
    return {"message": "AI Video Clipper API", "version": "0.1.0"}


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
