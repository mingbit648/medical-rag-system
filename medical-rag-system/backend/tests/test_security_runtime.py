import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.core.runtime_profile import describe_runtime_profile
from app.core.security import auth_cookie_secure
from app.services.auth_service import AuthService


class FakeAuthRepo:
    def __init__(self):
        self.users = []

    def list_users(self):
        return list(self.users)

    def get_user_by_email(self, email):
        return next((item for item in self.users if item.get("email") == email), None)

    def create_user(self, **payload):
        self.users.append(dict(payload))
        return dict(payload)

    def get_default_accessible_knowledge_base(self, user_id):
        return None


class SecurityRuntimeTests(unittest.TestCase):
    def test_auth_cookie_secure_auto_is_disabled_in_development(self):
        with patch.object(settings, "AUTH_COOKIE_SECURE", "auto"):
            with patch.object(settings, "ENVIRONMENT", "development"):
                self.assertFalse(auth_cookie_secure())

    def test_auth_cookie_secure_auto_is_enabled_in_production(self):
        with patch.object(settings, "AUTH_COOKIE_SECURE", "auto"):
            with patch.object(settings, "ENVIRONMENT", "production"):
                self.assertTrue(auth_cookie_secure())

    def test_runtime_profile_describes_demo_mode(self):
        with patch.object(settings, "EMBEDDING_PROVIDER", "hash"):
            with patch.object(settings, "RERANK_PROVIDER", "heuristic"):
                profile = describe_runtime_profile()

        self.assertEqual(profile["name"], "demo")
        self.assertEqual(profile["label"], "演示优先")
        self.assertEqual(profile["configured_embedding_model"], "hash-256")
        self.assertEqual(profile["configured_rerank_model"], "heuristic")

    def test_runtime_profile_describes_ml_mode(self):
        with patch.object(settings, "EMBEDDING_PROVIDER", "siliconflow"):
            with patch.object(settings, "RERANK_PROVIDER", "cross-encoder"):
                with patch.object(settings, "SILICONFLOW_EMBED_MODEL", "bge-large-zh"):
                    with patch.object(settings, "RERANK_MODEL_NAME", "bge-reranker-base"):
                        profile = describe_runtime_profile()

        self.assertEqual(profile["name"], "ml")
        self.assertEqual(profile["label"], "ML 增强")
        self.assertEqual(profile["configured_embedding_model"], "bge-large-zh")
        self.assertEqual(profile["configured_rerank_model"], "bge-reranker-base")

    def test_bootstrap_admin_rejects_demo_password(self):
        repo = FakeAuthRepo()
        service = AuthService(repo)

        with patch.object(settings, "BOOTSTRAP_ADMIN_EMAIL", "admin@example.com"):
            with patch.object(settings, "BOOTSTRAP_ADMIN_PASSWORD", "Admin123456!"):
                with self.assertRaisesRegex(RuntimeError, "演示默认口令"):
                    service.ensure_bootstrap_admin()

    def test_existing_admin_skips_bootstrap_password_validation(self):
        repo = FakeAuthRepo()
        repo.users.append(
            {
                "user_id": "user_admin",
                "email": "admin@example.com",
                "display_name": "系统管理员",
                "role": "admin",
                "status": "active",
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
            }
        )
        service = AuthService(repo)

        with patch.object(settings, "BOOTSTRAP_ADMIN_EMAIL", ""):
            with patch.object(settings, "BOOTSTRAP_ADMIN_PASSWORD", ""):
                user = service.ensure_bootstrap_admin()

        self.assertEqual(user["user_id"], "user_admin")


if __name__ == "__main__":
    unittest.main()
