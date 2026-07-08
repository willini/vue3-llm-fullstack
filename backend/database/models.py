"""
【数据模型】
对话记录、知识库文档、错题本
"""
from __future__ import annotations

import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, JSON
from database import Base


class Conversation(Base):
    """对话记录"""
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), nullable=True, index=True, comment="会话 ID")
    title = Column(String(200), default="新对话", comment="会话标题")
    messages = Column(JSON, default=list, comment="消息列表 [{'role','content','createdAt'}]")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class KnowledgeDoc(Base):
    """知识库文档"""
    __tablename__ = "knowledge_docs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False, comment="文件名")
    file_type = Column(String(20), comment="文件类型: pdf/docx/txt/md")
    file_size = Column(Integer, default=0, comment="文件大小(bytes)")
    chunk_count = Column(Integer, default=0, comment="分片数量")
    status = Column(String(20), default="pending", comment="状态: pending/processing/indexed/failed")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class WrongExercise(Base):
    """错题本"""
    __tablename__ = "wrong_exercises"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(Text, nullable=False, comment="题目内容（含LaTeX）")
    answer = Column(Text, default="", comment="正确答案")
    user_answer = Column(Text, default="", comment="用户作答")
    subject = Column(String(50), default="math", comment="学科: math/physics/chemistry")
    tags = Column(JSON, default=list, comment="知识点标签")
    wrong_reason = Column(Text, default="", comment="错因分析")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
