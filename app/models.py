from flask_login import UserMixin


class User(UserMixin):
    def __init__(
        self,
        user_id: int,
        full_name: str,
        email: str,
        account_status: str = "active",
        password_hash: str | None = None,
    ):
        self.id = str(user_id)
        self.user_id = int(user_id)
        self.full_name = full_name
        self.email = email
        self.account_status = account_status
        self.password_hash = password_hash

    @property
    def is_active(self) -> bool:
        return self.account_status == "active"
