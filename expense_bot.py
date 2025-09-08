import sqlite3
import re
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

DB_FILE = "expenses.db"

# --- DB Setup ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            amount REAL,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_expense(category, amount, note=""):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("INSERT INTO expenses (category, amount, note) VALUES (?, ?, ?)",
                (category, amount, note))
    conn.commit()
    conn.close()

def get_summary(period="day"):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    if period == "day":
        query = "SELECT category, SUM(amount) FROM expenses WHERE date(created_at) = date('now') GROUP BY category"
    elif period == "week":
        query = "SELECT category, SUM(amount) FROM expenses WHERE strftime('%W', created_at) = strftime('%W','now') GROUP BY category"
    elif period == "month":
        query = "SELECT category, SUM(amount) FROM expenses WHERE strftime('%m', created_at) = strftime('%m','now') GROUP BY category"

    cur.execute(query)
    results = cur.fetchall()
    conn.close()

    if not results:
        return "No expenses found."

    summary = f"📊 {period.capitalize()} Summary:\n"
    total = 0
    for cat, amt in results:
        summary += f"{cat}: {amt}\n"
        total += amt
    summary += f"Total: {total}"
    return summary

# --- Telegram Bot Handlers ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Hi! Send me your expenses like 'Food 300' or 'Transport 150'.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    match = re.match(r"(\w+)\s+(\d+)", text)
    if match:
        category, amount = match.groups()
        add_expense(category, float(amount))
        await update.message.reply_text(f"✅ Added: {category} {amount}")
    else:
        await update.message.reply_text("⚠️ Please use format: Category Amount (e.g., Food 200)")

async def daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(get_summary("day"))

async def weekly(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(get_summary("week"))

async def monthly(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(get_summary("month"))

# --- Main ---
if __name__ == "__main__":
    init_db()
    TOKEN = "8305953835:AAE52-TwbRAA2Z6RlyKSXnevydfRw4U9ZFM"

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("daily", daily))
    app.add_handler(CommandHandler("weekly", weekly))
    app.add_handler(CommandHandler("monthly", monthly))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.run_polling()
