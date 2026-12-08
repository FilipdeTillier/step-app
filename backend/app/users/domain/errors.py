class EmailAlreadyTaken(Exception):
    def __init__(self, email: str) -> None:
        super().__init__(f"Email {email} is already taken")
        self.email = email


class PasswordPolicyViolation(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason
