from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from tools import analyze
from data import get_financials
from agent import run_agent
from pydantic import BaseModel


class ChatRequest(BaseModel):
    messages: list

load_dotenv()

app = FastAPI(title="FinSight API", version="0.1.0")

# 开发期放开跨域；上线时把 allow_origins 收紧为前端域名
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"service": "FinSight API", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(req: ChatRequest):
    return run_agent(req.messages)


@app.get("/analyze/{ticker}")
def analyze_ticker(ticker: str):
    fin = get_financials(ticker)
    return {
        "ticker": fin["ticker"],
        "name":   fin["name"],
        **analyze(fin["income"], fin["balance"], fin["cashflow"]),
    }
