import asyncio
import logging

from aiogram import Bot, Dispatcher

from src.bot.config import load_config
from src.bot.handlers import common, search


async def _main() -> None:
    config = load_config()
    bot = Bot(token=config.bot_token)
    dp = Dispatcher()

    dp.include_router(common.router)
    dp.include_router(search.router)

    await dp.start_polling(bot)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(_main())


if __name__ == "__main__":
    main()
