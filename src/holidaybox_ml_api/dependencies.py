from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from holidaybox_ml_api.services.auth_service import TokenPayload, auth_service

bearer_scheme = HTTPBearer(auto_error=True)


async def current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> TokenPayload:
    return await auth_service.require_access(credentials.credentials)
