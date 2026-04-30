import discord
from discord import app_commands
from discord.ext import commands
from datetime import timezone
import math
NEUTRAL_COLOR = 0x2B2D31  
def format_date(dt) -> str:
    """Format a datetime as DD/MM/YYYY HH:MM UTC"""
    if dt is None:
        return "Unknown"
    dt_utc = dt.astimezone(timezone.utc)
    return dt_utc.strftime("%d/%m/%Y %H:%M UTC")
def discord_timestamp(dt, style: str = "R") -> str:
    """Return a Discord relative/absolute timestamp string"""
    if dt is None:
        return ""
    ts = int(dt.timestamp())
    return f"<t:{ts}:{style}>"
def format_username(user: discord.User | discord.Member) -> str:
    """Handle both legacy Tag and new username format"""
    if user.discriminator == "0":
        return f"@{user.name}"
    return f"{user.name}#{user.discriminator}"
def build_roles_field(member: discord.Member) -> str:
    """
    Return sorted (by position desc) role mentions, excluding @everyone.
    Truncates at 15 entries or when the string would exceed 1024 chars,
    appending '... and N more' when truncated.
    """
    roles = sorted(
        [r for r in member.roles if r.name != "@everyone"],
        key=lambda r: r.position,
        reverse=True,
    )
    if not roles:
        return "No roles"
    MAX_CHARS = 1024
    MAX_ROLES = 15
    shown = []
    total = len(roles)
    for i, role in enumerate(roles):
        if i >= MAX_ROLES:
            break
        candidate = role.mention
        prospective = " ".join(shown + [candidate])
        remaining = total - i - 1
        suffix = f"\n... and {remaining} more" if remaining > 0 else ""
        if len(prospective + suffix) > MAX_CHARS:
            break
        shown.append(candidate)
    remaining_count = total - len(shown)
    result = " ".join(shown)
    if remaining_count > 0:
        result += f"\n... and {remaining_count} more"
    return result if result.strip() else "No roles"
def get_highest_role(member: discord.Member):
    """Return the highest non-@everyone role, or None"""
    roles = sorted(
        [r for r in member.roles if r.name != "@everyone"],
        key=lambda r: r.position,
        reverse=True,
    )
    return roles[0] if roles else None
def get_avatar_url(user: discord.User, member: discord.Member | None) -> str:
    """
    Avatar fallback chain:
    1. Guild avatar (member-specific)
    2. Global user avatar
    3. Discord default avatar
    """
    if member and member.guild_avatar:
        return member.guild_avatar.url
    if user.avatar:
        return user.avatar.url
    return user.default_avatar.url
class UserInfoCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    @app_commands.command(
        name="userinfo",
        description="Display detailed information about a guild member or user.",
    )
    @app_commands.describe(member="The member or user to look up (defaults to you)")
    async def userinfo(
        self,
        interaction: discord.Interaction,
        member: discord.User | None = None,
    ):
        target_user = member or interaction.user
        await interaction.response.defer(ephemeral=False)
        try:
            user = await self.bot.fetch_user(target_user.id)
        except discord.NotFound:
            await interaction.followup.send(
                "❌ That user could not be found. They may have deleted their account or the ID is invalid.",
                ephemeral=True,
            )
            return
        except discord.HTTPException as e:
            await interaction.followup.send(
                f"❌ An API error occurred while fetching user data: `{e}`",
                ephemeral=True,
            )
            return
        guild_member: discord.Member | None = None
        if interaction.guild:
            try:
                guild_member = await interaction.guild.fetch_member(user.id)
            except discord.NotFound:
                guild_member = None
            except discord.HTTPException as e:
                print(f"[userinfo] HTTPException fetching member {user.id}: {e}")
                guild_member = None
        embed_color = NEUTRAL_COLOR
        highest_role = None
        if guild_member:
            highest_role = get_highest_role(guild_member)
            if highest_role and highest_role.color.value != 0:
                embed_color = highest_role.color.value
        avatar_url = get_avatar_url(user, guild_member)
        created_at = user.created_at
        created_str = f"{format_date(created_at)} ({discord_timestamp(created_at)})"
        display_name = guild_member.display_name if guild_member else user.display_name
        username_str = format_username(user)
        embed = discord.Embed(
            title=f"{display_name}",
            color=embed_color,
        )
        embed.set_image(url=avatar_url)
        embed.add_field(name="Username", value=username_str, inline=True)
        embed.add_field(name="User ID", value=f"`{user.id}`", inline=True)
        embed.add_field(name="Bot?", value="Yes ✓" if user.bot else "No", inline=True)
        embed.add_field(name="Account Created", value=created_str, inline=False)
        if guild_member and guild_member.joined_at:
            joined_str = f"{format_date(guild_member.joined_at)} ({discord_timestamp(guild_member.joined_at)})"
        else:
            joined_str = "Not a member of this server"
        embed.add_field(name="Joined Server", value=joined_str, inline=False)
        if guild_member and guild_member.premium_since:
            boost_str = f"{format_date(guild_member.premium_since)} ({discord_timestamp(guild_member.premium_since)})"
            embed.add_field(name="Boosting Since", value=boost_str, inline=False)
        if guild_member:
            pending_val = "Yes" if guild_member.pending else "No"
        else:
            pending_val = "N/A"
        embed.add_field(name="Pending Verification", value=pending_val, inline=True)
        if guild_member:
            if highest_role:
                hex_color = f"#{highest_role.color.value:06X}"
                embed.add_field(
                    name="Highest Role",
                    value=f"{highest_role.mention} (`{hex_color}`)",
                    inline=True,
                )
            else:
                embed.add_field(name="Highest Role", value="None", inline=True)
        if guild_member:
            roles_value = build_roles_field(guild_member)
            embed.add_field(name="Roles", value=roles_value, inline=False)
        embed.set_footer(text=f"Requested by {interaction.user.display_name}")
        await interaction.followup.send(embed=embed)
async def setup(bot: commands.Bot):
    await bot.add_cog(UserInfoCog(bot))
