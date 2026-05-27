from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials

from holidaybox_ml_api.dependencies import bearer_scheme, current_user
from holidaybox_ml_api.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenPair,
    UserResponse,
)
from holidaybox_ml_api.services.auth_service import TokenPayload, auth_service

router = APIRouter()


@router.post("/login", response_model=TokenPair)
async def login(request: LoginRequest) -> TokenPair:
    return await auth_service.login(request.username, request.password)


@router.post("/refresh", response_model=TokenPair)
async def refresh(request: RefreshRequest) -> TokenPair:
    return await auth_service.refresh(request.refresh_token)


@router.post("/logout", status_code=204)
async def logout(
    request: LogoutRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> None:
    await auth_service.logout(credentials.credentials, request.refresh_token)


@router.get("/me", response_model=UserResponse)
async def me(user: TokenPayload = Depends(current_user)) -> UserResponse:
    return UserResponse(username=user.sub)
