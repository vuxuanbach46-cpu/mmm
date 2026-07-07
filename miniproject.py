from fastapi import FastAPI, HTTPException, status, Request
from pydantic import BaseModel, Field
from datetime import datetime
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from typing import Optional, Literal

app = FastAPI(
    swagger_ui_parameters={"tryItOutEnabled": True, "validateResponses": False}
)

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z",
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z",
    },
]


class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    description: str
    assignee: str = Field(..., min_length=2)
    priority: int = Field(..., ge=1, le=5)
    status: Literal["done", "todo"]
    created_at: str


class TaskStatusUpdateSchema(BaseModel):
    status: Literal["todo", "in_progress", "done"]


# repoint chung
def api_repoint(statusCode: int, mes: str, data=None, error=None, path: str = ""):
    return JSONResponse(
        status_code=statusCode,
        content={
            "statusCode": statusCode,
            "message": mes,
            "data": data,
            "error": error,
            "path": path,
            "timestamp": datetime.now().isoformat(),
        },
    )


# Bắt lỗi truyền sai kiểu dữ liệu
@app.exception_handler(RequestValidationError)
def validate_exc_handler(request: Request, exc: RequestValidationError):
    return api_repoint(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "Sai kiểu dữ liệu",
        error=exc.errors(),
        path=request.url.path,
    )


# Bắt lỗi HTTPexception
@app.exception_handler(HTTPException)
def validate_exc_handler_exc(request: Request, exc: HTTPException):
    return api_repoint(
        exc.status_code,
        "Failed",
        error=exc.detail,
        path=request.url.path,
    )


# Bắt tât cả các lỗi còn lại
@app.exception_handler(Exception)
def golbal_exc(req: Request, exc: Exception):
    return api_repoint(
        exc.status_code,
        "Failed",
        error=exc.detail,
        path=req.url.path,
    )


# Hiển thị danh sách công việc hiện có
@app.get("/tasks")
def get_all_tasks(req: Request, statuss: Optional[str] = None):

    if not tasks_db:
        return api_repoint(status.HTTP_200_OK, "Danh sách rỗng", path=req.url.path)

    result = tasks_db

    if statuss is not None:
        result = [v for v in tasks_db if v["status"].lower() == statuss.lower()]

    return api_repoint(
        status.HTTP_200_OK,
        "Lấy danh sách công việc thành công!",
        result,
        path=req.url.path,
    )


# Tạo mới công việc nhóm
@app.post("/tasks")
def create_task(task_in: TaskCreateSchema, req: Request):
    duplicate = next(
        (v for v in tasks_db if v["title"].lower() == task_in.title.lower()), None
    )

    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Tiêu đề đã tồn tại"
        )

    new_task = {
        "id": max(v["id"] for v in tasks_db) + 1 if tasks_db else 1,
        **task_in.model_dump(),
    }

    tasks_db.append(new_task)

    return api_repoint(
        status.HTTP_201_CREATED,
        "Khởi tạo công việc mới thành công",
        new_task,
        path=req.url.path,
    )


#  Cập nhật trạng thái tiến độ công việc
@app.put("/tasks/{task_id}")
def update_task_status(task_id: int, status_in: TaskStatusUpdateSchema, req: Request):
    task = next((v for v in tasks_db if v["id"] == task_id), None)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc",
        )

    if task["status"] == "done":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Công việc đã hoàn thành, không thể cập nhật",
        )

    task["status"] = status_in.status

    return api_repoint(
        status.HTTP_200_OK,
        "Cập nhật tiến độ công việc thành công!",
        task,
        path=req.url.path,
    )


# xóa task công việc
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, req: Request):
    task = next((v for v in tasks_db if v["id"] == task_id), None)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc",
        )

    tasks_db.remove(task)

    return api_repoint(status.HTTP_200_OK, "Xóa thành công", path=req.url.path)
