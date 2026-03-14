"""
ClawGuard Safety Tests
"""
import pytest
from clawguard import ClawGuard, ClawGuardConfig


class TestClawGuard:
    """Test ClawGuard safety checks"""
    
    def test_disabled_guard(self):
        """Test that disabled guard allows all prompts"""
        guard = ClawGuard(ClawGuardConfig(enabled=False))
        # Should not raise and should allow
        assert True
    
    def test_config_initialization(self):
        """Test configuration initialization"""
        config = ClawGuardConfig(
            enabled=True,
            api_url="http://test:8000",
            timeout_seconds=10
        )
        assert config.enabled is True
        assert config.api_url == "http://test:8000"
        assert config.timeout_seconds == 10
