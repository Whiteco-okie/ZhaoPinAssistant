"""Chat API endpoints — conversation management + AI chat."""

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from app.models.models import ChatMessageIn, ConversationSummary, ChatMessageOut
from app.services import chat_service

router = APIRouter(tags=["chat"])


@router.get("/chat/conversations", response_model=list[ConversationSummary])
async def list_conversations(
    x_username: str = Header(default="", alias="X-Username"),
):
    """获取当前用户的对话列表。"""
    from app.database.connection import get_db
    db = await get_db()
    cur = await db.execute(
        """SELECT c.id, c.title, c.updated_at,
                  (SELECT COUNT(*) FROM chat_messages WHERE conversation_id = c.id) as message_count
           FROM chat_conversations c
           WHERE c.username = ?
           ORDER BY c.updated_at DESC""",
        (x_username,),
    )
    rows = await cur.fetchall()
    return [
        ConversationSummary(
            id=row["id"],
            title=row["title"],
            message_count=row["message_count"],
            updated_at=row["updated_at"],
        )
        for row in rows
    ]


@router.post("/chat/conversations", response_model=ConversationSummary)
async def create_conversation(
    x_username: str = Header(default="", alias="X-Username"),
):
    """创建新的对话（关联当前用户）。"""
    from app.database.connection import get_db
    db = await get_db()
    cur = await db.execute(
        "INSERT INTO chat_conversations (username, title) VALUES (?, '新对话')",
        (x_username,),
    )
    await db.commit()
    return ConversationSummary(id=cur.lastrowid, title="新对话", message_count=0)


@router.get("/chat/conversations/{conv_id}/messages", response_model=list[ChatMessageOut])
async def get_messages(
    conv_id: int,
    x_username: str = Header(default="", alias="X-Username"),
):
    """获取对话中的历史消息（校验所有权）。"""
    from app.database.connection import get_db
    db = await get_db()
    cur = await db.execute(
        "SELECT id FROM chat_conversations WHERE id = ? AND username = ?",
        (conv_id, x_username),
    )
    if not await cur.fetchone():
        raise HTTPException(status_code=404, detail="对话不存在")

    cur = await db.execute(
        "SELECT id, role, content, metadata, created_at FROM chat_messages WHERE conversation_id = ? ORDER BY created_at",
        (conv_id,),
    )
    rows = await cur.fetchall()
    return [
        ChatMessageOut(
            id=row["id"],
            role=row["role"],
            content=row["content"],
            metadata=row["metadata"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


@router.post("/chat/conversations/{conv_id}/messages")
async def send_message(
    conv_id: int,
    body: ChatMessageIn,
    x_api_key: str = Header(default="", alias="X-Api-Key"),
    x_username: str = Header(default="", alias="X-Username"),
):
    """发送消息并获取 AI 流式回复（SSE），校验对话所有权。"""
    from app.database.connection import get_db
    db = await get_db()
    cur = await db.execute(
        "SELECT id FROM chat_conversations WHERE id = ? AND username = ?",
        (conv_id, x_username),
    )
    if not await cur.fetchone():
        raise HTTPException(status_code=404, detail="对话不存在")

    return StreamingResponse(
        chat_service.process_message(conv_id, body.content, api_key=x_api_key),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.delete("/chat/conversations/{conv_id}")
async def delete_conversation(
    conv_id: int,
    x_username: str = Header(default="", alias="X-Username"),
):
    """删除对话（校验所有权）。"""
    from app.database.connection import get_db
    db = await get_db()
    await db.execute(
        "DELETE FROM chat_conversations WHERE id = ? AND username = ?",
        (conv_id, x_username),
    )
    await db.commit()
    return {"success": True}
