from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.db import get_db
from app.services.auth_service import AuthService

# here we all the services with their dependencies, so we can import them from a single place
def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(db)