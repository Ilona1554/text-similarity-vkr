"""Общие фикстуры тестов."""
from __future__ import annotations

import pytest

from accounts.models import User


@pytest.fixture
def user(db):
    return User.objects.create_user(username="student", password="strong-password-123")


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username="stranger", password="strong-password-123")


@pytest.fixture
def analyst(db):
    return User.objects.create_user(
        username="analyst", password="strong-password-123", role=User.Role.ANALYST
    )


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        username="boss", password="strong-password-123", role=User.Role.ADMIN
    )


@pytest.fixture
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path
