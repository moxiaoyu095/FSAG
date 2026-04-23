from dataclasses import dataclass, field


@dataclass(slots=True)
class UserRecord:
    id: str
    username: str
    email: str = ""
    email_verified: bool = False
