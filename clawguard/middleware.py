"""
ClawGuard middleware for Open WebUI

Intercepts chat completion requests and applies safety checks
"""

import logging
import time
import json
from typing import Optional
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, StreamingResponse

from open_webui.clawguard import get_clawguard, check_prompt_safety

log = logging.getLogger(__name__)


class ClawGuardMiddleware(BaseHTTPMiddleware):
    """
    Middleware that intercepts chat completion requests
    and applies ClawGuard safety checks
    """
    
    async def dispatch(self, request: Request, call_next):
        # Only intercept chat completion requests
        path = request.url.path
        
        print(f"🛡️ [ClawGuard Middleware] Path: {path}")
        
        # Check if this is a chat completion endpoint
        is_chat_completion = (
            "/chat/completions" in path or
            "/api/chat" in path or
            "/generate" in path
        )
        
        print(f"🛡️ [ClawGuard Middleware] is_chat_completion: {is_chat_completion}")
        
        if not is_chat_completion:
            return await call_next(request)
        
        # Get user info from request state if available
        user_id = getattr(request.state, "user_id", None)
        user_email = getattr(request.state, "user_email", None)
        
        try:
            # Read request body
            body = await request.body()
            body_str = body.decode('utf-8')
            
            # Parse JSON body
            try:
                payload = json.loads(body_str)
            except json.JSONDecodeError:
                # Not JSON, pass through
                return await call_next(request)
            
            # Extract prompt/messages from payload
            prompt_text = self._extract_prompt(payload)
            
            print(f"🛡️ [ClawGuard Middleware] Extracted prompt: {prompt_text[:100] if prompt_text else 'None'}...")
            
            if prompt_text:
                # Check safety
                is_safe, rejection_message = await check_prompt_safety(prompt_text, user_id)
                
                print(f"🛡️ [ClawGuard Middleware] Safety check result: is_safe={is_safe}, rejection_message={rejection_message}")
                
                if not is_safe:
                    log.warning(
                        f"ClawGuard blocked request from user={user_email}: {rejection_message}"
                    )
                    print(f"🛡️ [ClawGuard Middleware] BLOCKED - {rejection_message}")
                    
                    # Return rejection response
                    return self._create_rejection_response(rejection_message, payload)
                else:
                    print(f"🛡️ [ClawGuard Middleware] ALLOWED")
            
            # Safe to proceed - recreate request with body
            async def receive_body():
                return {"type": "http.request", "body": body}
            
            request._receive = receive_body
            
        except Exception as e:
            log.error(f"ClawGuard middleware error: {e}")
            # On error, let request proceed (fail open)
            pass
        
        return await call_next(request)
    
    def _extract_prompt(self, payload: dict) -> Optional[str]:
        """Extract text prompt from various payload formats"""
        
        # OpenAI format: messages array
        if "messages" in payload:
            messages = payload["messages"]
            if isinstance(messages, list) and messages:
                # Get last user message
                for msg in reversed(messages):
                    if isinstance(msg, dict) and msg.get("role") == "user":
                        content = msg.get("content", "")
                        if isinstance(content, str):
                            return content
                        elif isinstance(content, list):
                            # Handle multimodal content
                            for item in content:
                                if isinstance(item, dict) and item.get("type") == "text":
                                    return item.get("text", "")
        
        # Ollama format: prompt field
        if "prompt" in payload:
            return payload["prompt"]
        
        # Direct text field
        if "text" in payload:
            return payload["text"]
        
        return None
    
    def _create_rejection_response(self, message: str, original_payload: dict):
        """Create a rejection response - use error format that Open WebUI understands"""
        
        # Return an error response that Open WebUI frontend can display
        # This avoids the SSE parsing issue
        return JSONResponse(
            status_code=400,  # Bad Request - signals an error to frontend
            content={
                "error": {
                    "message": message,
                    "type": "content_filter",
                    "code": "safety_violation"
                }
            }
        )


def setup_clawguard_middleware(app):
    """Add ClawGuard middleware to FastAPI app"""
    from open_webui.env import ENABLE_CLAWGUARD
    
    if ENABLE_CLAWGUARD:
        log.info("ClawGuard safety shield enabled")
        app.add_middleware(ClawGuardMiddleware)
    else:
        log.info("ClawGuard safety shield disabled")
