from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr


class CreateUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: SecretStr


class CreateUserResponse(BaseModel):
    email: EmailStr
