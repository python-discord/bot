import discord
from discord.ext.commands import Cog
from pydis_core.utils.channel import get_or_fetch_channel

from bot import constants
from bot.bot import Bot
from bot.log import get_logger

log = get_logger(__name__)


class ConfigVerifier(Cog):
    """Verify config on startup."""

    def __init__(self, bot: Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        """
        Verify channels.

        If any channels in config aren't present in server, log them in a warning.
        """
        await self.bot.wait_until_guild_available()
        server = self.bot.get_guild(constants.Guild.id)

        server_channel_ids = {channel.id for channel in server.channels}
        invalid_channels = []
        for channel_name, channel_id in constants.Channels:
            if channel_id in server_channel_ids:
                continue
            # Threads and channels in other guilds (e.g. the ban appeal server) aren't in server.channels.
            try:
                await get_or_fetch_channel(self.bot, channel_id)
            except (discord.NotFound, discord.Forbidden):
                invalid_channels.append((channel_name, channel_id))

        if invalid_channels:
            log.warning("Configured channels do not exist in server: %s.", invalid_channels)


async def setup(bot: Bot) -> None:
    """Load the ConfigVerifier cog."""
    await bot.add_cog(ConfigVerifier(bot))
