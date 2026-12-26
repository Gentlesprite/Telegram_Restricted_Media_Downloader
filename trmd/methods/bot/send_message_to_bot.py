# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:send_message_to_bot.py
class SendMessageToBot:
    async def send_message_to_bot(self, text: str, catch: bool = False):
        try:
            bot_username = getattr(await self.bot.get_me(), 'username', None)
            if bot_username:
                return await self.user.send_message(
                    chat_id=bot_username,
                    text=text,
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
        except Exception as e:
            if catch:
                raise
            else:
                return e
