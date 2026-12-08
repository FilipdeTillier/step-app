from typing import Annotated

from fastapi import Depends, HTTPException, status

STUB_USER_ID = 1


def is_authenticated() -> bool:
    return True

# Mock temporary auth 
async def get_current_user_id() -> int:
    if not is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return STUB_USER_ID


CurrentUserId = Annotated[int, Depends(get_current_user_id)]
