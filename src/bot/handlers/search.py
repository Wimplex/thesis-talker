import asyncio
import html

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.bot.services.arxiv import search_arxiv

router = Router()

_MAX_RESULTS = 5
_SUMMARY_MAX_LEN = 400


def _format_paper(paper: dict) -> str:
    title = html.escape(paper.get("title", "No title"))
    published = paper.get("published", "")[:10]
    url = paper.get("url", "")
    summary = html.escape(paper.get("summary", ""))
    if len(summary) > _SUMMARY_MAX_LEN:
        summary = summary[:_SUMMARY_MAX_LEN] + "..."
    return (
        f"<b>{title}</b>\n"
        f"Published: {published}\n"
        f"{url}\n\n"
        f"{summary}"
    )


@router.message(Command("search"))
async def cmd_search(message: Message) -> None:
    query = (message.text or "").removeprefix("/search").strip()
    if not query:
        await message.answer(
            "Please provide a search query.\n"
            "Example: <code>/search quantum computing</code>",
            parse_mode="HTML",
        )
        return

    status_msg = await message.answer(
        f"Searching ArXiv for: <i>{html.escape(query)}</i>...",
        parse_mode="HTML",
    )

    try:
        results = await asyncio.to_thread(search_arxiv, query, _MAX_RESULTS)
    except Exception as e:
        await status_msg.edit_text(f"Error querying ArXiv: {html.escape(str(e))}", parse_mode="HTML")
        return

    await status_msg.delete()

    if not results:
        await message.answer("No results found for your query.")
        return

    await message.answer(
        f"Found {len(results)} result(s) for <i>{html.escape(query)}</i>:",
        parse_mode="HTML",
    )
    for paper in results:
        await message.answer(_format_paper(paper), parse_mode="HTML")
