import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Store data per user
chat_histories = {}
user_tasks = {}

BOT_NAME = "Aria"
BOT_PERSONALITY = """You are Aria, a smart, friendly and witty personal AI assistant. 
You are helpful, concise, and sometimes funny. You use emojis occasionally to be expressive.
You remember the conversation and give personalized responses."""

# ==================== START & HELP ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.effective_user.first_name
    await update.message.reply_text(
        f"👋 Hey {name}! I'm *Aria*, your personal AI assistant!\n\n"
        f"Here's what I can do:\n\n"
        f"💬 *Chat* — just send me any message!\n"
        f"📝 *Tasks* — /addtask, /tasks, /donetask\n"
        f"📚 *Quiz* — /quiz <topic>\n"
        f"🧹 *Clear* — /clear\n\n"
        f"Let's get started! 😊",
        parse_mode="Markdown"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 *Aria's Commands:*\n\n"
        "💬 *Chat*\n"
        "Just type anything!\n\n"
        "📝 *Task Manager*\n"
        "/addtask <task> — Add a task\n"
        "/tasks — Show all tasks\n"
        "/donetask <number> — Complete a task\n"
        "/cleartasks — Clear all tasks\n\n"
        "📚 *Quiz*\n"
        "/quiz <topic> — Get a quiz question\n\n"
        "🧹 /clear — Clear chat history",
        parse_mode="Markdown"
    )

# ==================== CHAT ====================

async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_histories[user_id] = []
    await update.message.reply_text("🧹 Chat history cleared! Fresh start!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_message = update.message.text

    if user_id not in chat_histories:
        chat_histories[user_id] = []

    chat_histories[user_id].append({
        "role": "user",
        "content": user_message
    })

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": BOT_PERSONALITY},
                *chat_histories[user_id]
            ],
            max_tokens=1024
        )

        reply = response.choices[0].message.content

        chat_histories[user_id].append({
            "role": "assistant",
            "content": reply
        })

        await update.message.reply_text(reply)

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

# ==================== TASK MANAGER ====================

async def add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    task = " ".join(context.args)

    if not task:
        await update.message.reply_text("❌ Please provide a task!\nExample: /addtask Buy groceries")
        return

    if user_id not in user_tasks:
        user_tasks[user_id] = []

    user_tasks[user_id].append({"task": task, "done": False})
    task_num = len(user_tasks[user_id])
    await update.message.reply_text(f"✅ Task #{task_num} added:\n📝 {task}")

async def list_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id not in user_tasks or not user_tasks[user_id]:
        await update.message.reply_text("📋 No tasks yet!\nAdd one with /addtask <task>")
        return

    task_list = "📋 *Your Tasks:*\n\n"
    for i, t in enumerate(user_tasks[user_id], 1):
        status = "✅" if t["done"] else "⏳"
        task_list += f"{status} {i}. {t['task']}\n"

    await update.message.reply_text(task_list, parse_mode="Markdown")

async def done_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not context.args:
        await update.message.reply_text("❌ Please provide task number!\nExample: /donetask 1")
        return

    try:
        task_num = int(context.args[0]) - 1
        if user_id not in user_tasks or task_num >= len(user_tasks[user_id]):
            await update.message.reply_text("❌ Task not found!")
            return

        user_tasks[user_id][task_num]["done"] = True
        task_name = user_tasks[user_id][task_num]["task"]
        await update.message.reply_text(f"🎉 Task completed!\n✅ {task_name}")

    except ValueError:
        await update.message.reply_text("❌ Please provide a valid number!")

async def clear_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_tasks[user_id] = []
    await update.message.reply_text("🧹 All tasks cleared!")

# ==================== QUIZ ====================

async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic = " ".join(context.args)

    if not topic:
        await update.message.reply_text("❌ Please provide a topic!\nExample: /quiz Python")
        return

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a quiz master. Generate a single multiple choice question with 4 options (A, B, C, D) and indicate the correct answer at the end. Format it nicely with emojis."
                },
                {
                    "role": "user",
                    "content": f"Give me a quiz question about: {topic}"
                }
            ],
            max_tokens=512
        )

        quiz_question = response.choices[0].message.content
        await update.message.reply_text(f"📚 *Quiz Time!*\n\n{quiz_question}", parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

# ==================== MAIN ====================

app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_command))
app.add_handler(CommandHandler("clear", clear))
app.add_handler(CommandHandler("addtask", add_task))
app.add_handler(CommandHandler("tasks", list_tasks))
app.add_handler(CommandHandler("donetask", done_task))
app.add_handler(CommandHandler("cleartasks", clear_tasks))
app.add_handler(CommandHandler("quiz", quiz))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("🤖 Aria is running...")
app.run_polling()