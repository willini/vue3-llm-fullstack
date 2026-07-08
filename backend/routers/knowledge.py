"""
【知识库路由】
文档上传、切片索引、检索
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from database.models import KnowledgeDoc
from services.rag_service import RAGService
from utils.logger import logger

router = APIRouter(prefix="/knowledge", tags=["知识库"])

rag = RAGService()

# 临时上传目录
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md"}


def extract_text(file_path: Path, file_type: str) -> str:
    """根据文件类型提取文本内容"""
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(str(file_path))
            return "\n".join(page.get_text() for page in doc)
        except Exception as e:
            logger.error("PDF 解析失败: {}", e)
            return ""

    elif ext == ".docx":
        try:
            from markitdown import MarkItDown
            md = MarkItDown()
            result = md.convert(str(file_path))
            return result.text_content or ""
        except Exception as e:
            logger.error("DOCX 解析失败: {}", e)
            return ""

    else:  # .txt / .md
        return file_path.read_text(encoding="utf-8", errors="ignore")


@router.get("/docs")
async def list_docs(db: AsyncSession = Depends(get_db)):
    """获取文档列表"""
    result = await db.execute(
        select(KnowledgeDoc).order_by(KnowledgeDoc.created_at.desc())
    )
    docs = result.scalars().all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "fileType": d.file_type,
            "fileSize": d.file_size,
            "chunkCount": d.chunk_count,
            "status": d.status,
            "createdAt": d.created_at.isoformat() if d.created_at else None,
        }
        for d in docs
    ]


@router.post("/upload")
async def upload_doc(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """上传文档并索引到向量库"""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in SUPPORTED_EXTS:
        raise HTTPException(400, f"不支持的文件类型: {ext}，支持: {', '.join(SUPPORTED_EXTS)}")

    # 保存文件到本地
    file_path = UPLOAD_DIR / file.filename
    content = await file.read()
    file_path.write_bytes(content)

    # 提取文本
    text = extract_text(file_path, ext)
    if not text.strip():
        raise HTTPException(400, "文件内容为空或无法解析")

    # 写入数据库记录
    doc = KnowledgeDoc(
        filename=file.filename,
        file_type=ext.lstrip("."),
        file_size=len(content),
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # 索引到 Chroma 向量库
    try:
        doc_id = str(doc.id)
        chunk_count = rag.add_document(doc_id, text, {"filename": file.filename})
        doc.status = "indexed"
        doc.chunk_count = chunk_count
    except Exception as e:
        logger.error("向量索引失败: {}", e)
        doc.status = "failed"
    await db.commit()

    return {"id": doc.id, "filename": doc.filename, "chunkCount": doc.chunk_count, "status": doc.status}


@router.delete("/docs/{doc_id}")
async def delete_doc(doc_id: int, db: AsyncSession = Depends(get_db)):
    """删除文档及向量索引"""
    rag.delete_document(str(doc_id))
    await db.execute(delete(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    await db.commit()
    return {"ok": True}


@router.post("/search")
async def search_docs(query: str, top_k: Optional[int] = 3):
    """检索知识库"""
    results = rag.search(query, top_k)
    return {"results": results}
