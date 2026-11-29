"""Imports every model so Alembic sees them all when autogenerating migrations."""

from app.modules.auth.models import RefreshToken  # noqa: F401
from app.modules.password_reset.models import PasswordResetToken  # noqa: F401
from app.modules.users.models import User  # noqa: F401
