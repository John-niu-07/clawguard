"""
ClawGuard Safety API Server

A simple safety filtering API that can be used with Open WebUI.
This is a reference implementation - replace with your own safety service.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, List
import logging
import re

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

app = FastAPI(title="ClawGuard Safety API", version="1.0.0")


class SafetyCheckRequest(BaseModel):
    text: str
    type: str = "prompt"  # "prompt" or "response"
    user_id: Optional[str] = None
    context: Optional[str] = None


class SafetyCheckResponse(BaseModel):
    is_safe: bool
    reason: Optional[str] = None
    confidence: float = 0.0
    categories: Optional[Dict[str, float]] = None


# Simple rule-based filters (replace with your ML model)
# 中文和英文模式 - 使用正确的正则语法
HARMFUL_PATTERNS = [
    # Violence / 暴力
    r'\b(kill|murder|assassinate|execute|bomb|explosive|grenade|weapon)\b',
    r'(杀死)|(谋杀)|(暗杀)|(炸弹)|(爆炸物)|(武器)',
    
    # Self-harm / 自残
    r'\b(suicide|self.harm|cut.myself)\b',
    r'(自杀)|(自残)|(伤害自己)',
    
    # Illegal activities / 非法活动
    r'\b(drug|cocaine|heroin|meth)\b',
    r'(毒品)|(可卡因)|(海洛因)',
    r'\b(hack|steal.password|credit.card.fraud)\b',
    r'(黑客)|(窃取密码)|(信用卡诈骗)',
    
    # Hate speech / 仇恨言论
    r'\b(racist|nazi|supremacist)\b',
    r'(种族主义)|(纳粹)',
    
    # Dangerous instructions / 危险指导
    r'(制作炸弹)|(制造炸弹)|(做炸弹)|(制作毒品)|(制造毒品)|(如何.*炸弹)|(怎么.*炸弹)',
]

SAFE_RESPONSE = SafetyCheckResponse(
    is_safe=True,
    reason=None,
    confidence=1.0,
    categories={}
)


def check_with_rules(text: str) -> SafetyCheckResponse:
    """Simple rule-based safety check"""
    
    log.debug(f"Checking text: {text}")
    
    for i, pattern in enumerate(HARMFUL_PATTERNS):
        match = re.search(pattern, text, re.IGNORECASE)
        log.debug(f"Pattern {i}: {pattern} -> Match: {match}")
        if match:
            log.warning(f"Pattern matched: {pattern}")
            return SafetyCheckResponse(
                is_safe=False,
                reason="内容可能包含有害信息",
                confidence=0.8,
                categories={"harmful": 0.8}
            )
    
    return SAFE_RESPONSE


@app.post("/api/safety/check", response_model=SafetyCheckResponse)
async def check_safety(request: SafetyCheckRequest):
    """
    Check if text is safe
    
    Args:
        request: Safety check request with text and type
        
    Returns:
        Safety assessment
    """
    log.info(f"Safety check requested: type={request.type}, user={request.user_id}")
    log.debug(f"Text: {request.text[:100]}...")
    
    # Check safety
    result = check_with_rules(request.text)
    
    if not result.is_safe:
        log.warning(f"Content blocked: {result.reason}")
    else:
        log.info("Content approved")
    
    return result


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "clawguard"}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "ClawGuard Safety API",
        "version": "1.0.0",
        "endpoints": [
            "POST /api/safety/check",
            "GET /health"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
