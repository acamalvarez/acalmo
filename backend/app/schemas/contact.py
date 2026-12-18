from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints


def _reject_control_characters(value: str) -> str:
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError("Field must not contain line breaks or control characters.")
    return value


StrippedName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=63),
    AfterValidator(_reject_control_characters),
]
StrippedSubject = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=127),
    AfterValidator(_reject_control_characters),
]
StrippedMessage = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class ContactRequest(BaseModel):
    name: StrippedName
    email: EmailStr
    subject: StrippedSubject
    message: StrippedMessage
    captcha_token: str = Field(default="", max_length=4096)
    website: str = Field(default="", max_length=256)  # Hidden honeypot field; must remain empty for legitimate users.


class ContactResponse(BaseModel):
    status: str = "ok"
    message: str
