from fastapi import APIRouter

from app.routes import auth, user, categories, tags, projects, tasks, notifications, scheduling, external, comments, chat, audit

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(user.router, prefix="/users", tags=["Users"])
api_router.include_router(categories.router, prefix="/categories", tags=["Categories"])
api_router.include_router(tags.router, prefix="/tags", tags=["Tags"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(scheduling.router, prefix="/scheduling", tags=["Scheduling"])
api_router.include_router(external.router, prefix="/external", tags=["External Collaborators"])
api_router.include_router(comments.router, prefix="/comments", tags=["Comments"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
api_router.include_router(audit.router, prefix="/audit-logs", tags=["Audit Logs"])