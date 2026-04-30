import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "DISCORD_TOKEN is not set. Copy .env.example to .env and fill it in."
    )
intents = discord.Intents.default()
intents.members = True  
class UserInfoBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
    async def setup_hook(self):
        """
        Called automatically by discord.py before login.
        Safe place to load cogs and sync slash commands.
        """
        await self.load_extension("cogs.userinfo")
        print("Loaded cogs.userinfo")
        synced = await self.tree.sync()
        print(f"Synced {len(synced)} slash command(s) globally")
    async def on_ready(self):
        print("──────────────────────────────────────")
        print(f"  Bot ready: {self.user} (ID: {self.user.id})")
        print(f"  Guilds   : {len(self.guilds)}")
        print("──────────────────────────────────────")
def main():
    bot = UserInfoBot()
    bot.run(TOKEN, log_handler=None)
if __name__ == "__main__":
    main()
