# FastAPI Backend Patterns

Production-grade FastAPI patterns including authentication, CORS, error handling, and API design.

## Quick Start

```bash
uv add fastapi uvicorn
uv run uvicorn main:app --reload --port 8000
```

Access docs: `http://localhost:8000/docs`

---

## Application Setup

### Basic FastAPI App

```python
# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings

app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="My API documentation",
    debug=settings.debug,
    docs_url="/docs",           # Swagger UI
    redoc_url="/redoc",         # ReDoc
    openapi_url="/openapi.json",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "name": settings.api_title,
        "version": settings.api_version,
    }
```

### Lifespan Events

```python
from contextlib import asynccontextmanager
from app.database import create_db_and_tables

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await create_db_and_tables()
    print("Application started")
    yield
    # Shutdown
    print("Application shutting down")

app = FastAPI(lifespan=lifespan)
```

---

## CRUD Patterns

### Complete CRUD Endpoints

```python
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import select, AsyncSession
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import Optional
from app.models import Task, TaskCreate, TaskUpdate, TaskRead
from app.database import get_session

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.post("/", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    task: TaskCreate,
    session: AsyncSession = Depends(get_session),
):
    """Create a new task."""
    db_task = Task.model_validate(task)
    session.add(db_task)
    await session.commit()
    await session.refresh(db_task)
    return db_task

@router.get("/", response_model=list[TaskRead])
async def list_tasks(
    session: AsyncSession = Depends(get_session),
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    search: Optional[str] = Query(None, description="Search in title"),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Items to skip"),
):
    """List tasks with filtering and pagination."""
    query = select(Task)

    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    if search:
        query = query.where(Task.title.ilike(f"%{search}%"))

    query = query.order_by(Task.created_at.desc())
    query = query.offset(offset).limit(limit)

    result = await session.exec(query)
    return result.all()

@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific task by ID."""
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task

@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    update: TaskUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update a task (partial update)."""
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Only update provided fields
    update_data = update.model_dump(exclude_unset=True)
    task.sqlmodel_update(update_data)

    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Delete a task."""
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    await session.delete(task)
    await session.commit()
    return None
```

### Bulk Operations

```python
@router.post("/bulk", response_model=list[TaskRead])
async def create_tasks_bulk(
    tasks: list[TaskCreate],
    session: AsyncSession = Depends(get_session),
):
    """Create multiple tasks at once."""
    db_tasks = [Task.model_validate(task) for task in tasks]
    session.add_all(db_tasks)
    await session.commit()
    for task in db_tasks:
        await session.refresh(task)
    return db_tasks

@router.delete("/bulk", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tasks_bulk(
    task_ids: list[int],
    session: AsyncSession = Depends(get_session),
):
    """Delete multiple tasks at once."""
    for task_id in task_ids:
        task = await session.get(Task, task_id)
        if task:
            await session.delete(task)
    await session.commit()
    return None
```

---

## Authentication Patterns

### JWT with HTTPBearer

```python
# app/auth.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt
import httpx
from app.config import settings

security = HTTPBearer()

async def verify_token(token: str) -> dict:
    """Verify JWT token."""
    try:
        # For HS256
        if settings.jwt_algorithm == "HS256" and settings.jwt_secret:
            payload = jwt.decode(
                token,
                settings.jwt_secret,
                algorithms=[settings.jwt_algorithm],
            )
            return payload

        # For RS256 with JWKS
        jwks_url = f"{settings.auth_server_url}/.well-known/jwks.json"
        async with httpx.AsyncClient() as client:
            jwks = (await client.get(jwks_url)).json()

        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        rsa_key = None
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                rsa_key = key
                break

        if not rsa_key:
            raise HTTPException(status_code=401, detail="Key not found")

        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_aud": False},
        )
        return payload

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Extract current user from JWT."""
    token = credentials.credentials
    payload = await verify_token(token)

    return {
        "id": payload.get("sub"),
        "email": payload.get("email"),
        "name": payload.get("name"),
        "role": payload.get("role", "user"),
    }

# Usage in routes
@router.get("/protected")
async def protected_route(user: dict = Depends(get_current_user)):
    return {"user": user}
```

### Optional Authentication

```python
from fastapi import Depends, HTTPException

async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),
) -> dict | None:
    """Optional authentication - returns None if no token provided."""
    if credentials is None:
        return None

    try:
        token = credentials.credentials
        payload = await verify_token(token)
        return {
            "id": payload.get("sub"),
            "email": payload.get("email"),
        }
    except HTTPException:
        return None

# Usage
@router.get("/public-or-private")
async def mixed_route(user: dict | None = Depends(get_optional_user)):
    if user:
        return {"message": f"Hello, {user['email']}!"}
    return {"message": "Hello, anonymous user!"}
```

### Role-Based Access Control

```python
from enum import Enum
from fastapi import Depends

class Role(str, Enum):
    USER = "user"
    ADMIN = "admin"
    MODERATOR = "moderator"

async def require_role(required_role: Role):
    """Dependency that requires a specific role."""
    async def check_role(user: dict = Depends(get_current_user)):
        user_role = user.get("role", "user")
        if user_role != required_role.value and user_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {required_role.value} role"
            )
        return user
    return check_role

# Usage
@router.get("/admin")
async def admin_only(user: dict = Depends(require_role(Role.ADMIN))):
    return {"message": "Admin area", "user": user}
```

---

## Error Handling

### Custom Exception Classes

```python
# app/exceptions.py
from fastapi import HTTPException, status

class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "APP_ERROR",
    ):
        self.detail = detail
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(detail)

class NotFoundException(AppException):
    """Resource not found."""

    def __init__(self, resource: str, identifier: str | int):
        super().__init__(
            detail=f"{resource} with identifier '{identifier}' not found",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
        )

class ValidationException(AppException):
    """Validation error."""

    def __init__(self, detail: str):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
        )

class ConflictException(AppException):
    """Resource conflict (e.g., duplicate)."""

    def __init__(self, detail: str):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_409_CONFLICT,
            error_code="CONFLICT",
        )
```

### Global Exception Handlers

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from app.exceptions import AppException

async def app_exception_handler(request: Request, exc: AppException):
    """Handle custom application exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "detail": exc.detail,
            "path": request.url.path,
        },
    )

# In main.py
app.add_exception_handler(AppException, app_exception_handler)

# Usage
@router.get("/tasks/{task_id}")
async def get_task(task_id: int, session: AsyncSession = Depends(get_session)):
    task = await session.get(Task, task_id)
    if not task:
        raise NotFoundException("Task", task_id)
    return task
```

### HTTP Exception Handler

```python
from fastapi import HTTPException
from fastapi.responses import JSONResponse

async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle all HTTP exceptions with consistent format."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "HTTP_ERROR",
            "detail": exc.detail,
            "status_code": exc.status_code,
            "path": request.url.path,
        },
    )

app.add_exception_handler(HTTPException, http_exception_handler)
```

---

## Response Models

### Multiple Response Models

```python
from fastapi import Response
from typing import Union

class SuccessResponse(TaskRead):
    pass

class ErrorResponse:
    error: str
    detail: str

@router.get(
    "/{task_id}",
    responses={
        200: {"model": TaskRead, "description": "Task found"},
        404: {"model": ErrorResponse, "description": "Task not found"},
    },
)
async def get_task_with_responses(
    task_id: int,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
```

### Custom Response Headers

```python
from fastapi import Response

@router.post("/tasks", response_model=TaskRead, status_code=201)
async def create_task_with_headers(
    task: TaskCreate,
    session: AsyncSession = Depends(get_session),
    response: Response,
):
    db_task = Task.model_validate(task)
    session.add(db_task)
    await session.commit()
    await session.refresh(db_task)

    # Add custom headers
    response.headers["X-Resource-ID"] = str(db_task.id)
    response.headers["X-Created-At"] = db_task.created_at.isoformat()

    return db_task
```

---

## File Upload

### Single File Upload

```python
from fastapi import UploadFile, File

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a single file."""
    contents = await file.read()

    # Save file
    filename = f"uploads/{file.filename}"
    with open(filename, "wb") as f:
        f.write(contents)

    return {"filename": file.filename, "size": len(contents)}
```

### Multiple File Upload

```python
@router.post("/upload/multiple")
async def upload_multiple_files(files: list[UploadFile] = File(...)):
    """Upload multiple files."""
    results = []
    for file in files:
        contents = await file.read()
        filename = f"uploads/{file.filename}"
        with open(filename, "wb") as f:
            f.write(contents)
        results.append({"filename": file.filename, "size": len(contents)})
    return results
```

### File Download

```python
from fastapi.responses import FileResponse

@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download a file."""
    file_path = f"uploads/{filename}"
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream",
    )
```

---

## Background Tasks

### Simple Background Task

```python
from fastapi import BackgroundTasks

@router.post("/tasks/{task_id}/notify")
async def notify_task_completion(
    task_id: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Send notification in background."""
    task = await session.get(Task, task_id)
    if not task:
        raise NotFoundException("Task", task_id)

    # Add background task
    background_tasks.add_task(send_notification, task.id, task.title)

    return {"message": "Notification queued"}

async def send_notification(task_id: int, task_title: str):
    """Background task to send notification."""
    # Simulate sending notification
    await asyncio.sleep(2)
    print(f"Notification sent for task {task_id}: {task_title}")
```

---

## Health Checks

### Basic Health Check

```python
@router.get("/health")
async def health_check():
    """Basic health check."""
    return {
        "status": "healthy",
        "version": settings.api_version,
    }
```

### Detailed Health Check

```python
from app.database import async_engine
from app.config import settings

@router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with dependencies."""
    health_status = {
        "status": "healthy",
        "version": settings.api_version,
        "environment": settings.environment,
        "components": {},
    }

    # Check database
    try:
        async with AsyncSession(async_engine) as session:
            await session.execute(select(1))
        health_status["components"]["database"] = {
            "status": "healthy",
            "message": "Database connection successful",
        }
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["components"]["database"] = {
            "status": "unhealthy",
            "message": str(e),
        }

    # If any component is unhealthy, return 503
    if health_status["status"] == "unhealthy":
        raise HTTPException(status_code=503, detail=health_status)

    return health_status
```

---

## OpenAPI Documentation

### Custom Tags

```python
from fastapi import FastAPI
from enum import Enum

class Tags(str, Enum):
    TASKS = "tasks"
    USERS = "users"
    HEALTH = "health"

@router.get("/health", tags=[Tags.HEALTH])
async def health_check():
    return {"status": "healthy"}
```

### Custom Description and Summary

```python
@router.post(
    "/tasks",
    response_model=TaskRead,
    status_code=201,
    summary="Create a new task",
    description="Create a new task with the provided data. "
                "The task will be created with 'pending' status by default.",
    responses={
        201: {"description": "Task created successfully"},
        400: {"description": "Invalid input data"},
    },
)
async def create_task(task: TaskCreate, session: AsyncSession = Depends(get_session)):
    # ... implementation
    pass
```

### Deprecate Endpoints

```python
@router.get("/old-endpoint", deprecated=True)
async def old_endpoint():
    """Deprecated endpoint - use /new-endpoint instead."""
    return {"message": "Use /new-endpoint instead"}
```

---

## API Versioning

### URL Prefix Versioning

```python
from fastapi import FastAPI
from app.routers import v1, v2

app = FastAPI()
app.include_router(v1.router, prefix="/v1")
app.include_router(v2.router, prefix="/v2")

# Access:
# /v1/tasks
# /v2/tasks
```

### Header-Based Versioning

```python
from fastapi import Header

async def get_api_version(x_api_version: str = Header(default="1")):
    """Get API version from header."""
    if x_api_version not in ["1", "2"]:
        raise HTTPException(status_code=400, detail="Invalid API version")
    return x_api_version

@router.get("/tasks")
async def list_tasks(version: str = Depends(get_api_version)):
    if version == "2":
        return {"items": tasks, "total": len(tasks), "version": 2}
    return tasks  # v1 format
```

---

## Dependencies

### Common Dependencies

```python
# app/dependencies.py
from fastapi import Depends, Header, HTTPException
from sqlmodel import select
from app.database import AsyncSession, get_session
from app.auth import get_current_user

async def require_admin(user: dict = Depends(get_current_user)):
    """Require admin role."""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin required")
    return user

async def verify_task_exists(
    task_id: int,
    session: AsyncSession = Depends(get_session),
) -> Task:
    """Verify task exists and return it."""
    task = await session.get(Task, task_id)
    if not task:
        raise NotFoundException("Task", task_id)
    return task

# Usage in routes
@router.put("/tasks/{task_id}", response_model=TaskRead)
async def update_task(
    task: Task = Depends(verify_task_exists),  # Pre-verified task
    update: TaskUpdate = ...,
):
    task.sqlmodel_update(update.model_dump(exclude_unset=True))
    return task

@router.delete("/admin/tasks/{task_id}")
async def admin_delete_task(
    task: Task = Depends(verify_task_exists),
    _: None = Depends(require_admin),  # Require admin, ignore return
):
    await session.delete(task)
    await session.commit()
    return {"deleted": task.id}
```

---

## Middleware

### Request ID Middleware

```python
import uuid
from starlette.middleware.base import BaseHTTPMiddleware

class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Generate or use existing request ID
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

app.add_middleware(RequestIDMiddleware)
```

### Logging Middleware

```python
import time
from app.logging import get_logger

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        log = get_logger()
        start_time = time.time()

        log.info("request_started", path=request.url.path, method=request.method)

        response = await call_next(request)

        process_time = time.time() - start_time
        log.info(
            "request_completed",
            path=request.url.path,
            method=request.method,
            status_code=response.status_code,
            process_time=round(process_time, 3),
        )

        return response

app.add_middleware(LoggingMiddleware)
```

---

## Best Practices

### 1. Use Dependencies for Reusable Logic

```python
# Good
@router.get("/tasks")
async def list_tasks(service: TaskService = Depends(get_task_service)):
    return await service.list_tasks()

# Bad
@router.get("/tasks")
async def list_tasks(session: AsyncSession = Depends(get_session)):
    repo = TaskRepository(session)
    service = TaskService(repo)
    return await service.list_tasks()
```

### 2. Use HTTP Status Codes Correctly

```python
# 201 - Created
@router.post("/tasks", status_code=201)

# 204 - No Content (for DELETE)
@router.delete("/tasks/{task_id}", status_code=204)

# 200 - OK (for GET, PUT, PATCH)
@router.get("/tasks/{task_id}", response_model=TaskRead)
```

### 3. Return Appropriate HTTPException Details

```python
# Good
raise HTTPException(
    status_code=404,
    detail="Task with ID 123 not found",
    headers={"X-Error": "TaskNotFound"},
)

# Bad
raise HTTPException(status_code=404)
```

### 4. Use Response Models for Documentation

```python
# Good - documents the response
@router.get("/tasks", response_model=list[TaskRead])
async def list_tasks():
    return tasks

# Bad - no documentation
@router.get("/tasks")
async def list_tasks():
    return tasks
```

### 5. Group Related Routes with APIRouter

```python
# tasks.py
router = APIRouter(prefix="/tasks", tags=["tasks"])

# users.py
router = APIRouter(prefix="/users", tags=["users"])

# main.py
app.include_router(tasks.router)
app.include_router(users.router)
```

## References

- [FastAPI Official Documentation](https://fastapi.tiangolo.com/)
- [FastAPI Tutorial](https://fastapi.tiangolo.com/tutorial/)
