from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()

_HELP_TEXT = (
    "<b>Scientific Advisor Bot</b>\n\n"
    "Search for scientific papers on ArXiv directly from Telegram.\n\n"
    "<b>Commands:</b>\n"
    "/search &lt;query&gt; — search for papers by keywords\n"
    "/help — show this message\n\n"
    "<b>Examples:</b>\n"
    "<code>/search transformer attention mechanism</code>\n"
    "<code>/search quantum error correction</code>"
)


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await message.answer(
        f"Welcome! I'm your Scientific Advisor.\n\n{_HELP_TEXT}",
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(_HELP_TEXT, parse_mode="HTML")
