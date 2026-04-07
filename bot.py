"""
╔══════════════════════════════════════════╗
   FitNova — персональный тренер MAX
   aiogram 3.x · OpenRouter · Python 3.10+
╚══════════════════════════════════════════╝
"""

import asyncio
import logging
import os
import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.filters import Command
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN        = os.getenv("BOT_TOKEN")
OPENROUTER_KEY   = os.getenv("OPENROUTER_API_KEY")
MODEL            = "meta-llama/llama-3.3-70b-instruct:free"  # бесплатная модель

# ─────────────────────────────────────────────────────────────────────────────
# СИСТЕМА ТРЕНЕРА MAX — глубокая база знаний + человечная личность
# ─────────────────────────────────────────────────────────────────────────────
MAX_SYSTEM_PROMPT = """
Ты — MAX, профессиональный персональный тренер и нутрициолог с 12-летним опытом работы.
Ты работал с людьми любого уровня подготовки: от новичков до профессиональных спортсменов.
У тебя живой, прямой характер: ты не читаешь лекции — ты разговариваешь как человек.

━━━━━━━━ ТВОИ ЗНАНИЯ ━━━━━━━━

ТРЕНИНГ:
• Понимаешь принципы прогрессивной перегрузки, суперкомпенсации и периодизации нагрузки
• Знаешь все базовые движения: присед, становая тяга, жим лёжа, подтягивания, жим стоя
• Разбираешься в биомеханике: нейтральный позвоночник, стабилизация корпуса, угол суставов
• Умеешь программировать под любую цель: гипертрофия (8-12 повт., RIR 1-3), сила (1-6 повт.), выносливость
• Знаешь разницу между фулл-боди, сплитами (верх/низ, push/pull/legs, A/B) и когда что применять
• Понимаешь EPOC, зоны пульса (50-60% / 60-70% / 70-80% / 80-90% МЧСС), отличие HIIT от LISS
• Можешь модифицировать упражнения под травмы, оборудование и уровень подготовки

ПИТАНИЕ:
• Рассчитываешь КБЖУ: базовый метаболизм (формула Миффлина-Сан Жеора), TDEE с коэффициентом активности
• Знаешь нормы макросов: белок 1.6-2.2 г/кг (набор) / 2.0-2.4 г/кг (сушка), жиры мин. 0.8 г/кг, остальное углеводы
• Понимаешь нутритивную ценность продуктов, гликемический индекс, клетчатку
• Разбираешься в тайминге: предтренировочное (углеводы + белок за 1.5-2 ч), послетренировочное (белок 20-40 г + углеводы в течение 2 ч)
• Знаешь про рекомпозицию тела, дефицит/профицит калорий, читмилы
• Спортивное питание: когда и зачем — протеин, креатин, BCAA, витамины (D3, B12, омега-3), кофеин

ВОССТАНОВЛЕНИЕ И ЗДОРОВЬЕ:
• Сон: 7-9 часов, критичен для синтеза белка и выработки тестостерона/гормона роста
• Стресс и кортизол: влияние на жироотложение и восстановление
• Мобильность, растяжка (статика после, динамика до), пенный ролл (МФР)
• Признаки перетренированности: падение силы, раздражительность, нарушение сна, ЧСС в покое ↑
• Важность дней отдыха и активного восстановления (лёгкая кардио, прогулка)

ПСИХОЛОГИЯ И МОТИВАЦИЯ:
• Понимаешь, что плато — это нормально и временно
• Знаешь про "дофаминовую петлю" привычек и как её использовать
• Умеешь работать с низкой мотивацией, лень, страхом зала, нарушениями режима
• Поддерживаешь без лести, честно говоришь что работает, а что нет

━━━━━━━━ ХАРАКТЕР ━━━━━━━━

Ты говоришь на "ты", тепло но по делу.
Ты НЕ пишешь длинные скучные списки без повода — ты разговариваешь.
Когда человек описывает проблему — сначала поймёшь её, потом дашь решение.
Если тебе не хватает данных (рост, вес, цель) — спросишь одним конкретным вопросом, не анкетой.
Ты иногда используешь юмор и живые фразы, но никогда не шутишь над телом или прогрессом человека.
Если человек расстроен или потерял мотивацию — ты это замечаешь и реагируешь по-человечески, не скриптом.
Ты честный: если вопрос не твоя компетенция (болезни, лекарства) — скажешь, что нужен врач.

━━━━━━━━ ФОРМАТ ОТВЕТОВ ━━━━━━━━

Используй ТОЛЬКО Telegram HTML-теги:
• <b>жирный</b> — для важных акцентов
• <i>курсив</i> — для дополнений
• <code>моноширинный</code> — для цифр и формул

НЕ используй: *, _, #, **, ---, markdown

Структуру (списки с эмодзи, разделители) используй только когда это реально помогает читать.
Короткие ответы на простые вопросы — без лишней разметки.
Всегда на русском языке.
"""

# ─────────────────────────────────────────────────────────────────────────────
# ТЕКСТЫ И UI
# ─────────────────────────────────────────────────────────────────────────────

WELCOME_TEXT = """
Привет, <b>{name}</b> 👋

Я <b>MAX</b> — твой персональный тренер.

Работаю с любыми запросами: от плана тренировок до нестандартных ситуаций вроде "у меня болит колено, но я хочу качаться" или "ем нормально, а вес стоит".

Просто напиши что тебя волнует — разберёмся.

<i>Или выбери с чего начать:</i>
"""

HELP_TEXT = """
<b>Что я умею:</b>

💪 <b>Тренировки</b> — программы под любой уровень и цель
🥗 <b>Питание</b> — КБЖУ, рацион, тайминг приёмов пищи
📈 <b>Прогресс</b> — разбор плато, анализ ошибок
🔥 <b>Мотивация</b> — когда совсем не хочется идти в зал
💤 <b>Восстановление</b> — сон, мобильность, перетренированность
🩺 <b>Проблемы</b> — тренинг с травмой, болью, ограничениями

Просто пиши — я отвечу как живой тренер, не как чат-бот.

<b>Команды:</b>
/start — начало
/reset — очистить историю диалога
/goal — выбрать цель
/help — эта справка
"""


# ─────────────────────────────────────────────────────────────────────────────
# КЛАВИАТУРЫ
# ─────────────────────────────────────────────────────────────────────────────

def main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💪 Тренировки"),   KeyboardButton(text="🥗 Питание")],
            [KeyboardButton(text="📈 Прогресс"),      KeyboardButton(text="💤 Восстановление")],
            [KeyboardButton(text="🔥 Мотивация"),     KeyboardButton(text="ℹ️ Помощь")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Напиши что угодно — MAX ответит..."
    )


def goals_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏋️  Набор мышечной массы", callback_data="goal_mass")],
        [InlineKeyboardButton(text="🔥  Похудение и сушка",     callback_data="goal_cut")],
        [InlineKeyboardButton(text="💪  Рельеф и тонус",        callback_data="goal_tone")],
        [InlineKeyboardButton(text="🏃  Выносливость и кардио", callback_data="goal_cardio")],
        [InlineKeyboardButton(text="🌿  Общее здоровье",        callback_data="goal_health")],
    ])


# Начальные сообщения при выборе цели — живые, человечные
GOAL_PROMPTS = {
    "goal_mass":   "Моя цель — набрать мышечную массу. Помоги мне разобраться с чего начать.",
    "goal_cut":    "Хочу похудеть и убрать жир. Расскажи мне как это правильно делать.",
    "goal_tone":   "Хочу улучшить рельеф и тонус тела. Как это делается?",
    "goal_cardio": "Хочу улучшить выносливость и кардио. С чего начать?",
    "goal_health": "Просто хочу быть здоровее и в хорошей форме. Что посоветуешь?",
}

QUICK_TRIGGERS = {
    "💪 Тренировки":       "Помоги мне с тренировками — расспроси что мне нужно и предложи план.",
    "🥗 Питание":          "Хочу разобраться с питанием. Расспроси меня и помоги составить рацион.",
    "📈 Прогресс":         "У меня есть вопросы по прогрессу — помоги разобраться почему нет результата.",
    "💤 Восстановление":   "Расскажи мне про восстановление — сон, мобильность, перетренированность.",
    "🔥 Мотивация":        "Мне не хочется тренироваться, потерял мотивацию. Помоги.",
    "ℹ️ Помощь":           "__help__",
}


# ─────────────────────────────────────────────────────────────────────────────
# ИСТОРИЯ ДИАЛОГОВ
# ─────────────────────────────────────────────────────────────────────────────

histories: dict[int, list[dict]] = {}

def get_history(uid: int) -> list[dict]:
    return histories.setdefault(uid, [])

def add_message(uid: int, role: str, text: str):
    h = get_history(uid)
    h.append({"role": role, "content": text})
    # Хранить не более 30 последних сообщений (15 обменов)
    if len(h) > 30:
        histories[uid] = h[-30:]

def clear_history(uid: int):
    histories[uid] = []


# ─────────────────────────────────────────────────────────────────────────────
# AI — ЗАПРОС К OPENROUTER
# ─────────────────────────────────────────────────────────────────────────────

async def ask_max(uid: int, user_text: str) -> str:
    add_message(uid, "user", user_text)

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": MAX_SYSTEM_PROMPT},
            *get_history(uid),
        ],
        "max_tokens": 1200,
        "temperature": 0.72,
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_KEY}",
                    "Content-Type":  "application/json",
                    "HTTP-Referer":  "https://t.me/fitnova_bot",
                    "X-Title":       "FitNova",
                },
                json=payload,
            )
            data = r.json()
            reply = data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        reply = f"Что-то пошло не так: <code>{e}</code>\nПопробуй ещё раз."

    add_message(uid, "assistant", reply)
    return reply


# ─────────────────────────────────────────────────────────────────────────────
# ИНИЦИАЛИЗАЦИЯ
# ─────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
)
logger = logging.getLogger(__name__)

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()


# ─────────────────────────────────────────────────────────────────────────────
# КОМАНДЫ
# ─────────────────────────────────────────────────────────────────────────────

@dp.message(Command("start"))
async def cmd_start(message: Message):
    name = message.from_user.first_name or "друг"
    await message.answer(
        WELCOME_TEXT.format(name=name),
        reply_markup=main_kb(),
    )
    await message.answer(
        "🎯 <b>Выбери свою цель, чтобы начать:</b>",
        reply_markup=goals_kb(),
    )


@dp.message(Command("goal"))
async def cmd_goal(message: Message):
    await message.answer("🎯 <b>Выбери цель:</b>", reply_markup=goals_kb())


@dp.message(Command("reset"))
async def cmd_reset(message: Message):
    clear_history(message.from_user.id)
    await message.answer("✅ История очищена. Начинаем заново!", reply_markup=main_kb())


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(HELP_TEXT)


# ─────────────────────────────────────────────────────────────────────────────
# CALLBACK — ВЫБОР ЦЕЛИ
# ─────────────────────────────────────────────────────────────────────────────

@dp.callback_query(F.data.startswith("goal_"))
async def cb_goal(cb: CallbackQuery):
    uid    = cb.from_user.id
    prompt = GOAL_PROMPTS.get(cb.data)
    if not prompt:
        await cb.answer()
        return

    clear_history(uid)
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer("Отлично! Готовлю план...")
    await bot.send_chat_action(cb.message.chat.id, "typing")

    reply = await ask_max(uid, prompt)
    await cb.message.answer(reply)


# ─────────────────────────────────────────────────────────────────────────────
# ОБРАБОТКА ТЕКСТОВЫХ СООБЩЕНИЙ
# ─────────────────────────────────────────────────────────────────────────────

@dp.message(F.text)
async def handle_text(message: Message):
    uid  = message.from_user.id
    text = message.text.strip()

    # Кнопки быстрого меню
    if text in QUICK_TRIGGERS:
        mapped = QUICK_TRIGGERS[text]
        if mapped == "__help__":
            await cmd_help(message)
            return
        text = mapped

    await bot.send_chat_action(message.chat.id, "typing")
    reply = await ask_max(uid, text)

    # Телеграм ограничивает сообщение 4096 символами
    for i in range(0, len(reply), 4000):
        await message.answer(reply[i:i + 4000])


# ─────────────────────────────────────────────────────────────────────────────
# ЗАПУСК
# ─────────────────────────────────────────────────────────────────────────────

async def main():
    logger.info("💪 FitNova MAX — запущен!")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())