"""
【RAG 检索服务模块】
基于 Chroma 向量库实现文档分片、Embedding、相似度检索
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from loguru import logger

from config import settings


class RAGService:
    """RAG 检索封装"""

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection_name = "knowledge_docs"
        self._ensure_collection()

    def _ensure_collection(self):
        """获取或创建集合（使用默认的 SentenceTransformer Embedding 函数）"""
        from chromadb.errors import InvalidCollectionException
        try:
            self.collection = self.client.get_collection(self.collection_name)
        except (ValueError, InvalidCollectionException):
            self.collection = self.client.create_collection(self.collection_name)
            logger.info("创建 Chroma 集合: {}", self.collection_name)

    def _chunk_text(self, text: str, chunk_size: Optional[int] = None, overlap: Optional[int] = None) -> list[str]:
        """文本分片"""
        chunk_size = chunk_size or settings.CHUNK_SIZE
        overlap = overlap or settings.CHUNK_OVERLAP
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start += chunk_size - overlap
        logger.debug("文本分片: {} chars → {} chunks", len(text), len(chunks))
        return chunks

    def add_document(self, doc_id: str, text: str, metadata: Optional[dict] = None) -> int:
        """添加文档到向量库"""
        chunks = self._chunk_text(text)
        chunk_ids = [f"{doc_id}_{hashlib.md5(chunk.encode()).hexdigest()[:8]}" for chunk in chunks]
        metadatas = [{"doc_id": doc_id, "chunk_index": i, **(metadata or {})} for i in range(len(chunks))]

        self.collection.add(
            documents=chunks,
            ids=chunk_ids,
            metadatas=metadatas,
        )
        logger.info("文档已索引: doc_id={}, chunks={}", doc_id, len(chunks))
        return len(chunks)

    def search(self, query: str, top_k: Optional[int] = None) -> list[dict]:
        """检索最相关文档片段"""
        top_k = top_k or settings.TOP_K
        results = self.collection.query(query_texts=[query], n_results=top_k)

        documents = []
        if results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                documents.append({
                    "text": doc,
                    "score": results["distances"][0][i] if results.get("distances") else 0.0,
                    "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                })
        return documents

    def delete_document(self, doc_id: str):
        """删除文档及其所有分片"""
        self.collection.delete(where={"doc_id": doc_id})
        logger.info("文档已删除: doc_id={}", doc_id)

    def get_document_count(self) -> int:
        """获取文档总数"""
        return self.collection.count()
