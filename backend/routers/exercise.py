"""
【手写答题路由】
错题本 CRUD、题目管理
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from database.models import WrongExercise

router = APIRouter(prefix="/exercise", tags=["手写答题"])


@router.get("/list")
async def list_exercises(db: AsyncSession = Depends(get_db)):
    """获取错题列表"""
    result = await db.execute(
        select(WrongExercise).order_by(WrongExercise.created_at.desc())
    )
    exercises = result.scalars().all()
    return [
        {
            "id": e.id,
            "question": e.question,
            "subject": e.subject,
            "tags": e.tags,
            "createdAt": e.created_at.isoformat() if e.created_at else None,
        }
        for e in exercises
    ]


@router.post("/add")
async def add_exercise(
    question: str,
    answer: str = "",
    user_answer: str = "",
    subject: str = "math",
    tags: list[str] = [],
    db: AsyncSession = Depends(get_db),
):
    """添加错题"""
    exercise = WrongExercise(
        question=question,
        answer=answer,
        user_answer=user_answer,
        subject=subject,
        tags=tags,
    )
    db.add(exercise)
    await db.commit()
    await db.refresh(exercise)
    return {"id": exercise.id}
