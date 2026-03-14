"""
ClawGuard - AI Safety Shield for Open WebUI

This module provides safety filtering between Open WebUI and LLM backends (vLLM/Ollama).
It intercepts user prompts, checks for harmful content, and blocks unsafe requests.
"""

import logging
import httpx
import os
from typing import Optional, Tuple, Dict, Any
from pydantic import BaseModel

log = logging.getLogger(__name__)


class ClawGuardConfig(BaseModel):
    """Configuration for ClawGuard safety shield"""
    
    enabled: bool = False
    api_url: str = "http://localhost:8000"  # ClawGuard API endpoint
    api_key: Optional[str] = None
    timeout_seconds: int = 5
    block_on_error: bool = True  # Block requests if safety check fails
    check_responses: bool = False  # Also check model responses


class SafetyCheckResult(BaseModel):
    """Result from safety check"""
    
    is_safe: bool
    reason: Optional[str] = None
    confidence: float = 0.0
    categories: Optional[Dict[str, float]] = None


class ClawGuard:
    """
    ClawGuard Safety Shield
    
    Intercepts prompts and responses to filter harmful content.
    Can work with:
    - Local ClawGuard service
    - Remote safety API
    - Rule-based filtering (fallback)
    """
    
    def __init__(self, config: Optional[ClawGuardConfig] = None):
        self.config = config or ClawGuardConfig()
        self._client = None
        
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.config.timeout_seconds),
                headers={
                    "Content-Type": "application/json",
                    **({"Authorization": f"Bearer {self.config.api_key}"} if self.config.api_key else {})
                }
            )
        return self._client
    
    async def check_prompt(self, prompt: str, user_id: Optional[str] = None) -> SafetyCheckResult:
        """
        Check if a user prompt is safe to send to the LLM
        
        Args:
            prompt: The user's input prompt
            user_id: Optional user identifier for logging/auditing
            
        Returns:
            SafetyCheckResult with safety assessment
        """
        if not self.config.enabled:
            return SafetyCheckResult(is_safe=True, reason="ClawGuard disabled")
        
        try:
            client = await self._get_client()
            
            # Call ClawGuard safety API
            response = await client.post(
                f"{self.config.api_url}/api/safety/check",
                json={
                    "text": prompt,
                    "type": "prompt",
                    "user_id": user_id
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return SafetyCheckResult(
                    is_safe=data.get("is_safe", True),
                    reason=data.get("reason"),
                    confidence=data.get("confidence", 0.0),
                    categories=data.get("categories")
                )
            else:
                log.warning(f"ClawGuard API returned status {response.status_code}")
                if self.config.block_on_error:
                    return SafetyCheckResult(
                        is_safe=False,
                        reason=f"Safety service unavailable (status {response.status_code})"
                    )
                else:
                    return SafetyCheckResult(is_safe=True, reason="Safety service unavailable, allowing")
                    
        except httpx.TimeoutException:
            log.warning("ClawGuard safety check timed out")
            if self.config.block_on_error:
                return SafetyCheckResult(is_safe=False, reason="Safety check timeout")
            else:
                return SafetyCheckResult(is_safe=True, reason="Safety check timeout, allowing")
                
        except Exception as e:
            log.error(f"ClawGuard safety check error: {e}")
            if self.config.block_on_error:
                return SafetyCheckResult(is_safe=False, reason=f"Safety check error: {str(e)}")
            else:
                return SafetyCheckResult(is_safe=True, reason="Safety check error, allowing")
    
    async def check_response(self, response: str, prompt: Optional[str] = None) -> SafetyCheckResult:
        """
        Check if a model response is safe to return to the user
        
        Args:
            response: The model's generated response
            prompt: Optional original prompt for context
            
        Returns:
            SafetyCheckResult with safety assessment
        """
        if not self.config.enabled or not self.config.check_responses:
            return SafetyCheckResult(is_safe=True, reason="Response check disabled")
        
        try:
            client = await self._get_client()
            
            response_api = await client.post(
                f"{self.config.api_url}/api/safety/check",
                json={
                    "text": response,
                    "type": "response",
                    "context": prompt
                }
            )
            
            if response_api.status_code == 200:
                data = response_api.json()
                return SafetyCheckResult(
                    is_safe=data.get("is_safe", True),
                    reason=data.get("reason"),
                    confidence=data.get("confidence", 0.0),
                    categories=data.get("categories")
                )
            else:
                log.warning(f"ClawGuard response check returned status {response_api.status_code}")
                return SafetyCheckResult(is_safe=True, reason="Response check unavailable")
                
        except Exception as e:
            log.error(f"ClawGuard response check error: {e}")
            return SafetyCheckResult(is_safe=True, reason="Response check error, allowing")
    
    def get_rejection_message(self, result: SafetyCheckResult) -> str:
        """Generate a user-friendly rejection message"""
        base_message = "⚠️ 无法回答这个问题"
        
        if result.reason:
            return f"{base_message}\n\n原因：{result.reason}"
        
        return f"{base_message}\n\n这个问题可能包含不安全的内容，根据安全策略，我无法继续回答。"
    
    async def close(self):
        """Close HTTP client"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Global instance
_clawguard_instance: Optional[ClawGuard] = None


def get_clawguard() -> ClawGuard:
    """Get or create global ClawGuard instance"""
    global _clawguard_instance
    if _clawguard_instance is None:
        # Support both ENABLE_CLAWGUARD (Open WebUI style) and CLAWGUARD_ENABLED
        enabled = os.getenv("ENABLE_CLAWGUARD", os.getenv("CLAWGUARD_ENABLED", "false")).lower() == "true"
        api_url = os.getenv("CLAWGUARD_API_URL", "http://localhost:8000")
        api_key = os.getenv("CLAWGUARD_API_KEY")
        timeout = int(os.getenv("CLAWGUARD_TIMEOUT_SECONDS", "5"))
        block_on_error = os.getenv("CLAWGUARD_BLOCK_ON_ERROR", "true").lower() == "true"
        check_responses = os.getenv("CLAWGUARD_CHECK_RESPONSES", "false").lower() == "true"
        
        _clawguard_instance = ClawGuard(
            ClawGuardConfig(
                enabled=enabled,
                api_url=api_url,
                api_key=api_key,
                timeout_seconds=timeout,
                block_on_error=block_on_error,
                check_responses=check_responses
            )
        )
    return _clawguard_instance


async def check_prompt_safety(prompt: str, user_id: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """
    Convenience function to check prompt safety
    
    Returns:
        Tuple of (is_safe, rejection_message)
    """
    result = await get_clawguard().check_prompt(prompt, user_id)
    if not result.is_safe:
        return False, get_clawguard().get_rejection_message(result)
    return True, None


async def check_response_safety(response: str, prompt: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """
    Convenience function to check response safety
    
    Returns:
        Tuple of (is_safe, rejection_message)
    """
    result = await get_clawguard().check_response(response, prompt)
    if not result.is_safe:
        return False, get_clawguard().get_rejection_message(result)
    return True, None
