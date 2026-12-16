from flask_login import UserMixin


class User(UserMixin):
    def __init__(
        self,
        user_id: int,
        full_name: str,
        email: str,
        account_status: str = "active",
        password_hash: str | None = None,
        photo_version: str | None = None,
    ):
        self.id = str(user_id)
        self.user_id = int(user_id)
        self.full_name = full_name
        self.email = email
        self.account_status = account_status
        self.password_hash = password_hash
        # Short token from the stored photo's random file name; changes when the photo does.
        self.photo_version = photo_version or None

    @property
    def is_active(self) -> bool:
        return self.account_status == "active"

    @property
    def has_photo(self) -> bool:
        return self.photo_version is not None

    @property
    def display_id(self) -> str:
        """Stable, human-readable account ID shown on the profile (e.g. TC-000042)."""
        return f"TC-{self.user_id:06d}"
