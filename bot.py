from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from calculations import velocity, reynolds, flow_regime, darcy_weisbach, plot_pressure_loss

TOKEN = "8649872310:AAFqBflHRqmZhEVOe8BfhVM2zjrUeKamq40"  # <-- вставьте сюда токен вашего бота

chat_data = {}  # словарь для хранения состояния чата

# Стартовая команда
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    chat_data[chat_id] = {}
    keyboard = [[InlineKeyboardButton("Новый расчет", callback_data="new_calc")]]
    await update.message.reply_text(
        "Привет! Я Pipeline Hydraulic Bot.\nВыберите действие:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# Обработка кнопок меню
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id

    if query.data == "new_calc":
        chat_data[chat_id] = {}
        await query.message.reply_text("Введите диаметр трубы (мм):")

# Основной обработчик сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    chat_id = update.message.chat_id
    user_state = chat_data.setdefault(chat_id, {})

    try:
        if "diameter" not in user_state:
            user_state["diameter"] = float(text)
            await update.message.reply_text("Введите расход трубы (м³/ч):")
            return

        if "flow" not in user_state:
            user_state["flow"] = float(text)
            await update.message.reply_text("Введите длину трубы (м):")
            return

        if "length" not in user_state:
            user_state["length"] = float(text)
            D = user_state["diameter"]
            Q = user_state["flow"]
            L = user_state["length"]

            v = velocity(Q, D)
            Re = reynolds(v, D)
            regime = flow_regime(Re)
            hf = darcy_weisbach(v, D, L)

            # График потерь давления
            lengths = [L*0.25, L*0.5, L*0.75, L]
            plot_file = plot_pressure_loss(v, D, lengths)

            result = (
                f"📊 Результаты расчета трубопровода:\n\n"
                f"Диаметр: {D} мм\n"
                f"Длина: {L} м\n"
                f"Расход: {Q} м³/ч\n\n"
                f"Скорость потока: {v:.2f} м/с\n"
                f"Число Reynolds: {Re:.0f}\n"
                f"Режим потока: {regime}\n"
                f"Потери давления: {hf:.2f} Па"
            )

            await update.message.reply_text(result)
            await update.message.reply_photo(open(plot_file, "rb"))

            # Сброс состояния для нового расчета
            chat_data[chat_id] = {}
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите корректное число.")
    except Exception as e:
        print(f"[ERROR] {e}")
        await update.message.reply_text("Произошла ошибка. Попробуйте ещё раз.")

# Обработчик ошибок
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    print(f"[ERROR] Произошла ошибка: {context.error}")
    if update and hasattr(update, "message") and update.message:
        try:
            await update.message.reply_text("Произошла ошибка. Пожалуйста, попробуйте ещё раз.")
        except Exception as e:
            print(f"[ERROR] Не удалось отправить сообщение пользователю: {e}")

# Создаем приложение
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
app.add_error_handler(error_handler)

print("Бот запущен...")
app.run_polling()