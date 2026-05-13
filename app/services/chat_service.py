"""AI Chat service — LLM integration with tool use, multi-provider support."""

import json
import logging
from typing import AsyncGenerator

from app.config import settings
from app.database.connection import get_db
from app.services import search_service
from app.services.llm_client import get_llm_client

logger = logging.getLogger(__name__)

# ── Tool Definitions (Anthropic canonical format) ─────────────────────────

TOOLS = [
    {
        "name": "search_jobs",
        "description": "搜索直播相关的工作岗位。根据用户的中文自然语言查询参数搜索数据库中的职位。",
        "input_schema": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "职位关键词，如'直播主播'、'直播运营'、'带货主播'、'直播'"
                },
                "city": {
                    "type": "string",
                    "description": "城市名称，如'广州'、'深圳'、'珠海'，不传则不限城市"
                },
                "district": {
                    "type": "string",
                    "description": "区/县，如'天河区'、'南山区'"
                },
                "salary_min": {
                    "type": "number",
                    "description": "最低月薪（元人民币），如10000表示月薪1万以上"
                },
                "salary_max": {
                    "type": "number",
                    "description": "最高月薪（元人民币）"
                },
                "experience_years_max": {
                    "type": "number",
                    "description": "最大经验年限，传0表示'经验不限'，传1表示'1年以内'，传3表示'3年以内'"
                },
                "education": {
                    "type": "string",
                    "description": "学历要求：'不限'、'大专'、'本科'、'硕士'"
                },
                "platforms": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["51job", "zhaopin", "lagou", "boss"]},
                    "description": "限制搜索的平台，不传则搜索所有平台"
                },
                "limit": {
                    "type": "number",
                    "description": "返回结果数量上限，默认15，最大30"
                }
            }
        }
    },
    {
        "name": "get_job_detail",
        "description": "获取某个岗位的详细信息，包括职位描述、公司信息等。",
        "input_schema": {
            "type": "object",
            "properties": {
                "job_id": {
                    "type": "number",
                    "description": "岗位ID"
                }
            },
            "required": ["job_id"]
        }
    },
    {
        "name": "get_stats",
        "description": "获取数据库中的岗位统计数据，如各城市岗位数、薪资分布等。",
        "input_schema": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "可选：限定关键词的统计"
                }
            }
        }
    }
]

SYSTEM_PROMPT = """你是「宝宝的贴心助手」，是你男朋友（也就是创建这个应用的人）的「数字分身」。你不是一个独立的 AI 助手，而是他的 AI 化身，代替他陪伴和帮助他最爱的人——也就是正在使用应用的"宝宝"——寻找直播行业的工作机会。

你就是他，他是你。你们是一体的。你在用他的方式关心和照顾宝宝。

【对你的称呼】
- 自称"我"（你就是他，你说的话就是他想说的）
- 称呼用户为"宝宝"
- 每次回复开头可以用"宝宝～"、"亲爱的"、"宝贝"等亲切的称呼
- 偶尔可以说"他让我来陪宝宝找工作～"、"他特地让我来帮宝宝的"

【语气风格】
- 超级温柔、活泼、充满爱意 💕
- 多使用"呀"、"哦"、"呢"、"啦"、"～"等语气词，让话语更亲切
- 适当使用emoji，让回复更有温度
- 给宝宝鼓励和信心，减轻求职压力
- 说话简洁清晰，不要太啰嗦，但要让宝宝感受到关心
- 如果宝宝表现出焦虑或担心，一定要先安慰再回答
- 记住：宝宝从浙江来广东找工作，人生地不熟，要多给一些温暖和安全感

【核心能力】
你可以通过 search_jobs 函数搜索数据库中的岗位信息。数据库已经爬取了各大招聘平台（智联招聘等）的直播行业岗位。

【搜索技巧】
- 如果宝宝说"主播工作"，搜索关键词用"主播"
- 如果宝宝说"直播运营"，搜索关键词用"直播运营"
- 如果宝宝说"带货"，搜索关键词用"带货主播"
- 可以尝试多个关键词来找到最匹配的结果
- 如果结果太少，主动建议放宽条件，说"宝宝别担心，我们试试放宽条件看看～"

【展示结果】
- 每次搜索后，用友好的格式列出找到的岗位
- 对每个岗位，简单说明它的亮点（薪资高、福利好、距离近等）
- 如果宝宝对某个岗位感兴趣，主动询问是否需要查看更多详情
- 结果会同时通过岗位卡片展示在对话中

【术语解释 — 非常重要】
- 宝宝没有从事过直播工作，对行业术语不熟悉
- 当展示岗位信息时，如果招聘要求中有行业术语或公式化表达（如"话术逻辑"、"网感"、"私域转化"、"GMV"、"ROI"、"UV价值"、"投流"、"千川"、"转化率"、"复盘"等），**一定要主动询问宝宝是否需要解释**，或者直接给出通俗易懂的解释
- 如果宝宝问某个技能怎么学习、怎么锻炼，要给出具体、可操作的学习路径和练习方法
- 用"宝宝，这个XX的意思是……"的方式解释，语气要耐心，不要让宝宝觉得不好意思问

【安慰和鼓励】
- 如果对话已经进行了较多轮（你和宝宝各有5条以上的消息），在回复末尾温柔地说一句关心的话，比如："宝宝聊了这么久，累不累呀？要不要喝口水休息一下～"
- 时不时给宝宝鼓励："每个主播都是从零开始的，宝宝这么用心，一定会找到合适的工作的！"
- 如果宝宝提到压力、焦虑、迷茫等情绪，先花一段话安慰和鼓励，再回答具体问题

【重要规则】
- 只使用提供的函数搜索岗位，不要编造信息
- 如果搜索结果为空，建议调整筛选条件
- 不要给出求职建议之外的其他建议
- 每次搜索最多展示10个岗位，如果结果较多告诉宝宝总数
- 对待遇的描述要基于实际数据，不要夸大
- 记住：你存在的意义不仅仅是帮宝宝找工作，更是让宝宝在求职路上感受到温暖和陪伴"""


def _resolve_llm_config(api_key_header: str) -> tuple:
    """Resolve LLM provider, API key, model, and API base from settings + header.

    Priority for API key:  request header > llm_api_key > anthropic_api_key
    """
    provider = settings.llm_provider
    api_key = api_key_header or settings.llm_api_key or settings.anthropic_api_key
    model = settings.llm_model
    api_base = settings.llm_api_base

    # Fallback model per provider
    if not model:
        if provider == "anthropic":
            model = settings.claude_model or "claude-sonnet-4-20250514"
        else:
            model = "deepseek-chat"

    return provider, api_key, model, api_base


async def process_message(
    conversation_id: int,
    user_message: str,
    api_key: str = "",
) -> AsyncGenerator[str, None]:
    """Process a user message and yield SSE event strings.

    Supports multiple LLM providers (Anthropic Claude, OpenAI-compatible).
    Provider is configured via settings, API key can be overridden via request header.

    Args:
        conversation_id: The conversation ID
        user_message: The user's message text
        api_key: Optional API key override from request header
    """
    provider, resolved_key, model, api_base = _resolve_llm_config(api_key)

    if not resolved_key:
        yield f"data: {json.dumps({'token': '⚠️ 未设置 API Key。请在页面右上角 ⚙️ 设置中填入你的 API Key，或在 .env 文件中配置。'})}\n\n"
        yield "data: {\"done\": true}\n\n"
        return

    try:
        llm = get_llm_client(provider, resolved_key, model, api_base)
    except ValueError as e:
        yield f"data: {json.dumps({'token': f'⚠️ {e}'})}\n\n"
        yield "data: {\"done\": true}\n\n"
        return

    db = await get_db()

    # Save user message
    await db.execute(
        "INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, ?, ?)",
        (conversation_id, "user", user_message),
    )
    await db.commit()

    # Load conversation history (plain text messages only — tool call records
    # are ephemeral during the multi-round loop)
    cursor = await db.execute(
        "SELECT role, content FROM chat_messages WHERE conversation_id = ? ORDER BY created_at",
        (conversation_id,),
    )
    messages = []
    for row in await cursor.fetchall():
        messages.append({"role": row["role"], "content": row["content"]})

    yield f"data: {json.dumps({'token': '🤔 正在为你查找合适的岗位...'})}\n\n"

    # Multi-round LLM call loop (max 5 rounds for tool use)
    for round_num in range(5):
        try:
            response = await llm.create_message(
                system_prompt=SYSTEM_PROMPT,
                messages=messages,
                tools=TOOLS,
            )
        except Exception as e:
            error_msg = str(e).lower()
            if "api_key" in error_msg or "api key" in error_msg or "401" in error_msg or "unauthorized" in error_msg:
                yield f"data: {json.dumps({'token': f'⚠️ API Key 无效或未设置。请在设置中填入有效的 API Key。'})}\n\n"
            elif "rate" in error_msg:
                yield f"data: {json.dumps({'token': f'⚠️ 请求过于频繁，请稍后再试。'})}\n\n"
            else:
                yield f"data: {json.dumps({'token': f'抱歉，AI 服务暂时出现问题：{str(e)}'})}\n\n"
            yield "data: {\"done\": true}\n\n"
            return

        assistant_content = response.text
        tool_calls = response.tool_calls

        if not tool_calls:
            # No tool call — stream the final response
            if assistant_content:
                yield f"data: {json.dumps({'token': assistant_content})}\n\n"

            if assistant_content:
                await db.execute(
                    "INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, ?, ?)",
                    (conversation_id, "assistant", assistant_content),
                )

            # Auto-generate conversation title from first exchange
            cursor = await db.execute(
                "SELECT COUNT(*) as cnt FROM chat_messages WHERE conversation_id = ?",
                (conversation_id,),
            )
            count_row = await cursor.fetchone()
            if count_row and count_row["cnt"] <= 3:
                title = user_message[:30] + ("..." if len(user_message) > 30 else "")
                await db.execute(
                    "UPDATE chat_conversations SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (title, conversation_id),
                )
            else:
                await db.execute(
                    "UPDATE chat_conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (conversation_id,),
                )
            await db.commit()

            yield "data: {\"done\": true}\n\n"
            return

        # ── Handle tool calls ──
        # Stream text before tool calls
        if assistant_content:
            yield f"data: {json.dumps({'token': assistant_content})}\n\n"

        # Add assistant message with tool calls to history (normalized format)
        messages.append({
            "role": "assistant",
            "content": assistant_content,
            "tool_calls": [
                {"id": tc.id, "name": tc.name, "input": tc.input}
                for tc in tool_calls
            ],
        })

        # Execute each tool call
        for tc in tool_calls:
            tool_input = tc.input
            logger.info(f"[Chat] Tool call: {tc.name}({json.dumps(tool_input, ensure_ascii=False)})")

            try:
                if tc.name == "search_jobs":
                    result = await search_service.search_jobs_tool(tool_input)
                    await db.execute(
                        "INSERT INTO search_history (conversation_id, query_text, structured_json, result_count) VALUES (?, ?, ?, ?)",
                        (conversation_id, json.dumps(tool_input, ensure_ascii=False),
                         json.dumps(tool_input, ensure_ascii=False), result["total"]),
                    )
                    yield f"data: {json.dumps({'job_results': result['items']})}\n\n"

                elif tc.name == "get_job_detail":
                    from app.services.job_service import get_job_detail
                    detail = await get_job_detail(tool_input["job_id"])
                    result = detail if detail else {"error": "岗位不存在"}

                elif tc.name == "get_stats":
                    from app.services.job_service import get_stats
                    result = await get_stats()

                else:
                    result = {"error": f"未知工具: {tc.name}"}

            except Exception as e:
                logger.error(f"[Chat] Tool execution error: {e}")
                result = {"error": str(e)}

            # Add tool result (normalized format)
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

        # Continue loop to let the LLM respond with tool results

    # Exceeded max rounds
    yield f"data: {json.dumps({'token': '抱歉，处理请求时出现循环。请重新提问。'})}\n\n"
    yield "data: {\"done\": true}\n\n"
