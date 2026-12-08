from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.users.commands import RegisterUser
from app.users.dependencies import get_register_user
from app.users.domain.errors import EmailAlreadyTaken, PasswordPolicyViolation
from app.users.schemas import CreateUserRequest, CreateUserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def create_user(
    body: CreateUserRequest,
    use_case: Annotated[RegisterUser, Depends(get_register_user)],
) -> CreateUserResponse:
    try:
        email = await use_case.execute(email=body.email, password=body.password.get_secret_value())
    except PasswordPolicyViolation as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=e.reason,
        ) from None
    except EmailAlreadyTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None
    return CreateUserResponse(email=email)
