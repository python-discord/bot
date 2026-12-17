import unittest
from unittest.mock import MagicMock, patch

import discord

from bot.exts.moderation.modlog import ModLog
from bot.utils.modlog import send_log_message
from tests.helpers import MockBot, MockTextChannel


class ModLogTests(unittest.IsolatedAsyncioTestCase):
    """Tests for moderation logs."""

    def setUp(self):
        self.bot = MockBot()
        self.cog = ModLog(self.bot)
        self.channel = MockTextChannel()

    async def test_log_entry_description_truncation(self):
        """Test that embed description for ModLog entry is truncated."""
        self.bot.get_channel.return_value = self.channel
        await send_log_message(
            self.bot,
            icon_url="foo",
            colour=discord.Colour.blue(),
            title="bar",
            text="foo bar" * 3000
        )
        embed = self.channel.send.call_args[1]["embed"]
        self.assertEqual(
            embed.description, ("foo bar" * 3000)[:4093] + "..."
        )

    @patch("bot.exts.moderation.modlog.get_or_fetch_channel")
    async def test_raw_edit_in_ignored_channel_skips_fetch(self, get_or_fetch_channel):
        """Edits in ignored channels should return before making any API calls."""
        event = MagicMock(guild_id=1, channel_id=2)
        with patch.object(self.cog, "is_channel_ignored", return_value=True):
            await self.cog.on_raw_message_edit(event)
        get_or_fetch_channel.assert_not_called()

    @patch("bot.exts.moderation.modlog.send_log_message")
    async def test_uncached_deletes_are_batched_per_channel(self, send_log_message):
        """Uncached deletions in the same channel should be logged as one entry."""
        self.bot.get_channel.return_value = self.channel
        scheduler = self.cog._uncached_delete_scheduler = MagicMock()
        with patch.object(self.cog, "is_channel_ignored", return_value=False):
            for message_id in (1001, 1002, 1003):
                event = MagicMock(channel_id=self.channel.id, message_id=message_id)
                await self.cog.log_uncached_deleted_message(event)

        scheduler.schedule_later.assert_called_once()
        scheduler.schedule_later.call_args.args[2].close()
        await self.cog._send_uncached_deletes(self.channel.id)

        send_log_message.assert_awaited_once()
        title, text = send_log_message.call_args.args[3:5]
        self.assertEqual(title, "3 messages deleted")
        for message_id in (1001, 1002, 1003):
            self.assertIn(f"`{message_id}`", text)
        self.assertNotIn(self.channel.id, self.cog._uncached_deletes)
