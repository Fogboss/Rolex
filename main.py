import os
import discord
from discord.ext import commands
from discord import app_commands
from flask import Flask
from threading import Thread

# ==============================
# Keep-alive для хостинга 24/7
# ==============================
app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=8000)

def keep_alive():
    t = Thread(target=run)
    t.start()

keep_alive()

# ==============================
# Токен бота
# ==============================
TOKEN = os.environ.get("DISCORD_TOKEN")  # безопаснее, чем хранить прямо в коде

# ==============================
# Настройки сервера и ID
# ==============================
GUILD_ID = 1424402043132580065
guild = discord.Object(id=GUILD_ID)

APPLICATION_CHANNEL_ID = 1429872140634689618
RESULT_CHANNEL_ID = 1429891706622578728
ROLE_ID = 1429881729816199379
MOD_ROLE_ID = 1429881769909555251

# ==============================
# Интенты и бот
# ==============================
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# ==============================
# Событие запуска бота
# ==============================
@bot.event
async def on_ready():
    print(f"✅ Бот {bot.user} успешно запущен!")
    try:
        synced = await bot.tree.sync(guild=guild)
        print(f"🔁 Синхронизировано {len(synced)} команд для сервера {GUILD_ID}")
    except Exception as e:
        print(f"❌ Ошибка синхронизации: {e}")

# ==============================
# Команда /принят
# ==============================
@bot.tree.command(
    name="принят",
    description="Отметить игрока как принятого на сервере",
    guild=guild
)
@app_commands.describe(
    игрок="Игрок, которого приняли",
    реальное_имя="Настоящее имя игрока",
    откуда="Откуда он узнал о Семье ?"
)
async def принят(interaction: discord.Interaction, игрок: discord.Member, реальное_имя: str, откуда: str):
    embed = discord.Embed(
        title="✅ Новый участник принят!",
        description=f"{игрок.mention} успешно принят на сервер!",
        color=discord.Color.green()
    )
    embed.add_field(name="👤 Настоящее имя", value=реальное_имя, inline=False)
    embed.add_field(name="🧩 Участник Discord", value=игрок.mention, inline=False)
    embed.add_field(name="🌍 Откуда узнал о семье?", value=откуда, inline=False)
    embed.set_thumbnail(url=игрок.display_avatar.url)
    embed.set_footer(text=f"Принято модератором: {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed)

# ==============================
# Форма подачи заявки
# ==============================
class CustomApplicationForm(discord.ui.Modal, title="📋 Форма на вступление"):
    вопрос_1 = discord.ui.TextInput(label="Ваш Ник-Нейм и StaticID", placeholder="Fogboss Esprezov #14659", required=True)
    вопрос_2 = discord.ui.TextInput(label="Почему хочешь вступить?", style=discord.TextStyle.paragraph, placeholder="Найти друзей и новое общение", required=True)
    вопрос_3 = discord.ui.TextInput(label="Ваше Имя и Возраст", placeholder="Ваше реальное имя, Ваш возраст", required=True)
    вопрос_4 = discord.ui.TextInput(label="В каких семьях состояли ранее?", placeholder="Aeson, Imperial, Esprezov", required=True)
    вопрос_5 = discord.ui.TextInput(label="Ваш среднесуточный онлайн и прайм-тайм?", placeholder="5 часов, в основном", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        embed = discord.Embed(title="📝 Новая заявка", color=discord.Color.blue())
        embed.add_field(name="👤 Игрок", value=interaction.user.mention, inline=False)
        embed.add_field(name=self.вопрос_1.label, value=self.вопрос_1.value, inline=False)
        embed.add_field(name=self.вопрос_2.label, value=self.вопрос_2.value, inline=False)
        embed.add_field(name=self.вопрос_3.label, value=self.вопрос_3.value, inline=False)
        embed.add_field(name=self.вопрос_4.label, value=self.вопрос_4.value, inline=False)
        embed.add_field(name=self.вопрос_5.label, value=self.вопрос_5.value, inline=False)
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        embed.set_footer(text=f"ID: {interaction.user.id}")

        view = ModerationView(interaction.user)
        channel = bot.get_channel(APPLICATION_CHANNEL_ID)
        if channel:
            mod_role = interaction.guild.get_role(MOD_ROLE_ID)
            mention_role = mod_role.mention if mod_role else ""
            await channel.send(content=mention_role, embed=embed, view=view)

        await interaction.response.send_message("✅ Ваша заявка отправлена!", ephemeral=True)

# ==============================
# Кнопка подачи заявки
# ==============================
class ApplicationButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="📨 Подать заявку", style=discord.ButtonStyle.green)
    async def apply(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CustomApplicationForm())

# ==============================
# Кнопки модераторов
# ==============================
class ModerationView(discord.ui.View):
    def __init__(self, applicant: discord.Member):
        super().__init__(timeout=None)
        self.applicant = applicant

    async def send_result(self, interaction: discord.Interaction, status: str, reason: str = None):
        await interaction.response.defer(ephemeral=True)
        for child in self.children:
            child.disabled = True
        await interaction.message.edit(view=self)

        embed = discord.Embed(
            title=f"📢 Результат заявки: {status}",
            color=discord.Color.green() if status=="Принято" else discord.Color.red()
        )
        embed.add_field(name="👤 Игрок", value=self.applicant.mention, inline=False)
        embed.add_field(name="Статус", value=status, inline=False)
        if reason:
            embed.add_field(name="Причина", value=reason, inline=False)

        result_channel = bot.get_channel(RESULT_CHANNEL_ID)
        if result_channel:
            await result_channel.send(embed=embed)

        try:
            if reason:
                await self.applicant.send(f"Ваша заявка отклонена. Причина: {reason}")
            else:
                await self.applicant.send(f"Ваша заявка на вступление: {status}")
        except:
            pass

        if status == "Принято":
            guild_obj = interaction.guild
            role = guild_obj.get_role(ROLE_ID)
            if role:
                try:
                    await self.applicant.add_roles(role, reason="Автоматическая выдача роли при принятии заявки")
                except:
                    pass

        await interaction.followup.send(f"✅ Результат отправлен: {status}", ephemeral=True)

    @discord.ui.button(label="✅ Принято", style=discord.ButtonStyle.green)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.send_result(interaction, "Принято")

    @discord.ui.button(label="❌ Отказано", style=discord.ButtonStyle.red)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(DeclineReasonModal(self.applicant, self))

# ==============================
# Модальное окно для отказа
# ==============================
class DeclineReasonModal(discord.ui.Modal, title="Причина отказа"):
    причина = discord.ui.TextInput(label="Укажи причину отказа", style=discord.TextStyle.paragraph, required=True)

    def __init__(self, applicant: discord.Member, view: ModerationView):
        super().__init__()
        self.applicant = applicant
        self.view = view

    async def on_submit(self, interaction: discord.Interaction):
        await self.view.send_result(interaction, "Отказано", self.причина.value)

# ==============================
# Команда для создания кнопки подачи заявки
# ==============================
@bot.tree.command(name="создать_форму", description="Создать кнопку для подачи заявки", guild=guild)
async def создать_форму(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("🚫 У тебя нет прав.", ephemeral=True)
        return
    view = ApplicationButton()
    embed = discord.Embed(
        title="💎 Добро пожаловать на сервер!",
        description="Нажмите кнопку ниже, чтобы подать заявку 💬",
        color=discord.Color.green()
    )
    await interaction.channel.send(embed=embed, view=view)
    await interaction.response.send_message("✅ Кнопка создана!", ephemeral=True)

# ==============================
# Запуск бота
# ==============================
bot.run(TOKEN)
