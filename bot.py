import os
import discord
from openai import AsyncOpenAI

# 1. Configure OpenRouter (uses the standard OpenAI SDK)
ai_client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

# 2. Priority list of free models (automatically falls back down the list)
FREE_MODELS = [
    "deepseek/deepseek-chat-v3-0324:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "qwen/qwen-2.5-72b-instruct:free",
]

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

async def ask_with_fallback(prompt: str) -> str:
    for model in FREE_MODELS:
        try:
            response = await ai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are Jarvis, a concise, helpful personal assistant."},
                    {"role": "user", "content": prompt},
                ],
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"[Fallback] {model} failed ({e}), trying next model...")
            continue
    return "All free models hit their rate limit right now. Try again shortly."

@client.event
async def on_ready():
    print(f"Online as {client.user}")

@client.event
async def on_message(message: discord.Message):
    if message.author == client.user:
        return

    # Responds when mentioned (@Jarvis) or in a DM
    if client.user.mentioned_in(message) or isinstance(message.channel, discord.DMChannel):
        clean_prompt = message.content.replace(f"<@{client.user.id}>", "").strip()
        if not clean_prompt:
            return
        async with message.channel.typing():
            reply = await ask_with_fallback(clean_prompt)
            # Split long replies to stay under Discord's 2,000-character limit
            for chunk in [reply[i:i+1900] for i in range(0, len(reply), 1900)]:
                await message.reply(chunk)

client.run(os.environ["DISCORD_TOKEN"])
