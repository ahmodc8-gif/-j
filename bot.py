import discord
from discord.ext import commands
from discord import app_commands
import json
import os

# إعداد ملف حفظ البيانات
DATA_FILE = "data.json"
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump({}, f)

def load_data():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def update_guild_settings(guild_id, key, value):
    data = load_data()
    guild_id_str = str(guild_id)
    if guild_id_str not in data:
        data[guild_id_str] = {"role_id": None, "channel_id": None, "keyword": "سمي"} 
    
    data[guild_id_str][key] = value
    save_data(data)

# إعداد البوت
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ----------------- النوافذ المنبثقة (Modals) -----------------
class KeywordModal(discord.ui.Modal, title='تغيير كلمة الأمر'):
    new_keyword = discord.ui.TextInput(
        label='اكتب الكلمة المفتاحية الجديدة:',
        style=discord.TextStyle.short,
        placeholder="مثال: لقب، غير، اسم ...",
        required=True,
        max_length=15
    )

    async def on_submit(self, interaction: discord.Interaction):
        update_guild_settings(interaction.guild.id, "keyword", self.new_keyword.value.strip())
        await interaction.response.send_message(f"✅ تم تغيير الكلمة المفتاحية بنجاح! الأمر الآن أصبح: `{self.new_keyword.value.strip()}`", ephemeral=True)

class BotNicknameModal(discord.ui.Modal, title='تغيير اسم البوت في السيرفر'):
    new_nick = discord.ui.TextInput(
        label='اكتب الاسم الجديد للبوت:',
        style=discord.TextStyle.short,
        placeholder="اتركه فارغاً لإرجاع الاسم الأصلي...",
        required=False,
        max_length=32
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            # يغير اسم البوت في السيرفر الحالي فقط
            await interaction.guild.me.edit(nick=self.new_nick.value.strip() if self.new_nick.value else None)
            
            if self.new_nick.value:
                await interaction.response.send_message(f"✅ تم تغيير اسم البوت في هذا السيرفر إلى: `{self.new_nick.value}`", ephemeral=True)
            else:
                await interaction.response.send_message("✅ تم إزالة الاسم المستعار وإرجاع اسم البوت الأصلي.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ لا أمتلك صلاحية لتغيير اسمي في هذا السيرفر! تأكد من إعطائي الصلاحيات.", ephemeral=True)

# ----------------- قوائم الاختيار والأزرار -----------------
class RoleSelect(discord.ui.RoleSelect):
    def __init__(self):
        super().__init__(placeholder="👑 اختر الرتبة المسموح لها...", min_values=1, max_values=1, row=0)

    async def callback(self, interaction: discord.Interaction):
        selected_role = self.values[0]
        update_guild_settings(interaction.guild.id, "role_id", selected_role.id)
        await interaction.response.send_message(f"✅ تم الحفظ! الرتبة المسموح لها هي: {selected_role.mention}", ephemeral=True)

class ChannelSelect(discord.ui.ChannelSelect):
    def __init__(self):
        super().__init__(
            placeholder="💬 اختر الروم المخصص للأمر...", 
            min_values=1, 
            max_values=1, 
            channel_types=[discord.ChannelType.text],
            row=1
        )

    async def callback(self, interaction: discord.Interaction):
        selected_channel = self.values[0]
        update_guild_settings(interaction.guild.id, "channel_id", selected_channel.id)
        await interaction.response.send_message(f"✅ تم الحفظ! الروم المخصص هو: {selected_channel.mention}", ephemeral=True)

class KeywordButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="✏️ تغيير كلمة (سمي)", style=discord.ButtonStyle.primary, row=2)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(KeywordModal())

class BotNickButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="🤖 تغيير اسم البوت", style=discord.ButtonStyle.secondary, row=2)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(BotNicknameModal())

class SettingsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(RoleSelect())
        self.add_item(ChannelSelect())
        self.add_item(KeywordButton())
        self.add_item(BotNickButton()) # إضافة الزر الجديد للوحة التحكم

# ----------------- أمر الإعدادات (Slash Command) -----------------
@bot.tree.command(name="settings", description="فتح لوحة إعدادات بوت الأسماء (للإدارة فقط)")
@app_commands.default_permissions(administrator=True)
async def settings(interaction: discord.Interaction):
    data = load_data()
    guild_data = data.get(str(interaction.guild.id), {})
    
    current_role = f"<@&{guild_data.get('role_id')}>" if guild_data.get('role_id') else "الجميع"
    current_channel = f"<#{guild_data.get('channel_id')}>" if guild_data.get('channel_id') else "كل الرومات"
    current_keyword = guild_data.get('keyword', 'سمي') 
    
    embed = discord.Embed(
        title="⚙️ لوحة إعدادات بوت الأسماء",
        description="اختر من القوائم بالأسفل لتخصيص البوت لسيرفرك:\n\n"
                    "🔸 **ملاحظة للأعضاء:** إذا تم كتابة الكلمة فقط بدون اسم بعدها، سيتم **إزالة** الاسم المستعار.",
        color=discord.Color.dark_embed()
    )
    
    embed.add_field(name="الرتبة المسموحة:", value=current_role, inline=True)
    embed.add_field(name="الروم المخصص:", value=current_channel, inline=True)
    embed.add_field(name="الكلمة المفتاحية:", value=f"`{current_keyword}`", inline=True)

    view = SettingsView()
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

# ----------------- نظام تغيير وإزالة الاسم (في الشات) -----------------
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    data = load_data()
    guild_data = data.get(str(message.guild.id), {})
    keyword = guild_data.get("keyword", "سمي") 

    if message.content == keyword or message.content.startswith(keyword + " "):
        
        allowed_channel_id = guild_data.get("channel_id")
        allowed_role_id = guild_data.get("role_id")

        if allowed_channel_id and message.channel.id != allowed_channel_id:
            correct_channel = bot.get_channel(allowed_channel_id)
            if correct_channel:
                await message.delete()
                temp_msg = await message.channel.send(f"❌ عذراً {message.author.mention}، يرجى كتابة الأمر في الروم المخصص: {correct_channel.mention}")
                await temp_msg.delete(delay=5)
            return

        if allowed_role_id:
            user_roles = [role.id for role in message.author.roles]
            if allowed_role_id not in user_roles:
                await message.reply("❌ عذراً، أنت لا تمتلك الرتبة المخصصة لتغيير اسمك.")
                return

        new_name = message.content[len(keyword):].strip()
        
        try:
            if not new_name:
                await message.author.edit(nick=None) 
                await message.add_reaction("🔄")
                await message.reply("✅ تم إزالة اسمك المستعار وإرجاع اسمك الأصلي بنجاح.")
                return

            if len(new_name) > 32:
                await message.channel.send("❌ الاسم طويل جداً! أقصى حد هو 32 حرف.")
                return

            await message.author.edit(nick=new_name)
            await message.add_reaction("✅")
            await message.reply(f"✅ تم تغيير اسمك بنجاح إلى: **{new_name}**")
            
        except discord.Forbidden:
            await message.reply("❌ لا يمكنني تغيير/إزالة اسمك! إما أن رتبتك أعلى من رتبتي، أو أنك صاحب السيرفر الأساسي.")
        except discord.HTTPException:
            await message.reply("❌ حدث خطأ غير معروف أثناء محاولة تغيير الاسم.")

    await bot.process_commands(message)

@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"✅ تم تشغيل البوت بنجاح باسم: {bot.user}")
    except Exception as e:
        print(f"❌ حدث خطأ أثناء تحديث الأوامر: {e}")

# !!!!!!!! ضع توكن البوت الخاص بك بين علامتي التنصيص في السطر الأسفل !!!!!!!!
bot.run("MTUwNTYzNDQ0NjA4NTMyODkzOQ.GGp5Nj.rw3xhPq2JsmK-ifa9obaohAI2arerxl0bvzXxw")