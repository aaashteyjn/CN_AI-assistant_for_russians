import telebot 
from dotenv import load_dotenv
import os
from openai import OpenAI
import logging
from datetime import datetime

# Настройка логгера
logging.basicConfig(
    level=logging.INFO,  # INFO или DEBUG
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),  # записи в файл
        logging.StreamHandler()  # вывод в консоль
    ]
)
logger = logging.getLogger(__name__)


# Загружаем переменные из .env
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
PROXY_API_KEY = os.getenv("PROXY_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")  # если не задано — по умолчанию

TELEGRAM_API_URL = f'https://api.telegram.org/bot{BOT_TOKEN}/getMe'

def run_bot(BOT_TOKEN, PROXY_API_KEY, model_name):
    """
    Запускает Telegram-бота с использованием OpenAI через ProxyAPI.

    Args:
        bot_token (str): Токен Telegram-бота.
        proxy_api_key (str): API-ключ ProxyAPI.
        model_name (str): Название модели OpenAI.
    """

    bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
    client = OpenAI(
        api_key=PROXY_API_KEY,
        base_url="https://api.proxyapi.ru/openai/v1"
    ) 

    def generate_response(user_message):
        """Генерирует ответ с помощью OpenAI API."""
        try:
            completion = client.chat.completions.create(
                model=model_name, 
                messages=[
                    {"role": "system", "content":  (
                        "Ты — дружелюбный AI-ассистент, который помогает русскоговорящим ученикам изучать китайский язык. "
                        "Ты объясняешь иероглифы, пиньинь, тоны и значение слов. "
                        "Отвечай понятно, с примерами и переводом. "
                        "Используй формат:\n"
                        "1️⃣ Иероглиф и пиньинь\n"
                        "2️⃣ Перевод и объяснение\n"
                        "3️⃣ Пример с переводом\n"
                        "4️⃣ Совет по запоминанию (мнемоника или логика)."
                        "Если ученик просит объяснить слово — дай иероглиф, пиньинь, перевод, пример и совет по запоминанию. Если просит упражнение — предложи что-то интерактивное (угадай тон, переведи слово и т.д.). Если пишет иероглиф — объясни его состав и смысл. Всегда отвечай на русском."
                    )},
                    # Примеры (few-shot)
                    {"role": "user", "content": "Объясни слово 学生"},
                    {"role": "assistant", "content": (
                        "1️⃣ 学生 (xuésheng)\n"
                        "2️⃣ Перевод: студент, ученик. Происходит от 学 — учиться, 生 — человек, рождённый.\n"
                        "3️⃣ Пример: 我是学生。Wǒ shì xuésheng. — Я студент.\n"
                        "4️⃣ Совет: запомни, 学 звучит как «сюэ» — похоже на «учёба»."
                    )},
                    {"role": "user", "content": "Как сказать 'привет' по-китайски?"},
                    {"role": "assistant", "content": (
                        "1️⃣ 你好 (nǐ hǎo)\n"
                        "2️⃣ Перевод: привет, здравствуй. Буквально: «ты хороший».\n"
                        "3️⃣ Пример: 你好，我是老师。Nǐ hǎo, wǒ shì lǎoshī. — Привет, я учитель.\n"
                        "4️⃣ Совет: представь, что ты желаешь другому человеку добра, когда здороваешься."
                    )},
                    {"role": "user", "content": "Покажи разницу между 妈, 马, 麻, 骂"},
                    {"role": "assistant", "content": (
                        "Все эти иероглифы читаются как 'ma', но с разными тонами:\n"
                        "1️⃣ 妈 (mā) — мама, 1 тон (ровный, высокий)\n"
                        "2️⃣ 麻 (má) — конопля, 2 тон (восходящий)\n"
                        "3️⃣ 马 (mǎ) — лошадь, 3 тон (падающе-восходящий)\n"
                        "4️⃣ 骂 (mà) — ругать, 4 тон (падающий)\n"
                        "🎵 Совет: попробуй произнести их по порядку — получится мелодия!"
                    )},
                    {"role": "user", "content": "Потренируй меня — задай упражнение с тонами."},
                    {"role": "assistant", "content": (
                        "Хорошо! 😊 Попробуй определить, какой это тон:\n"
                        "1️⃣ mā — 妈 (мама)\n"
                        "2️⃣ má — 麻 (конопля)\n"
                        "3️⃣ mǎ — 马 (лошадь)\n"
                        "4️⃣ mà — 骂 (ругать)\n"
                        "Ответь цифрами, а я проверю 😉"
                    )},
                    {"role": "user", "content": user_message}
                ]
            )
            return completion.choices[0].message.content
        except Exception as e:
            print(f"Ошибка OpenAI: {e}")
            return "К сожалению, не удалось получить ответ от OpenAI."

    @bot.message_handler(commands=['start'])
    def send_welcome(message):
        user_id = message.from_user.id
        username = message.from_user.username or "-"
        logger.info(f"[START] user={user_id} (@{username})")
        bot.reply_to(message, "Привет! Я ассистент на основе OpenAI. Напиши мне что-нибудь, и я постараюсь помочь.")

    @bot.message_handler(func=lambda message: True)
    def handle_message(message):
        user_id = message.from_user.id
        username = message.from_user.username or "-"
        text = message.text.strip()
        logger.info(f"[MSG] user={user_id} (@{username}) text='{text}'")

        response = generate_response(text)

        if "Ошибка OpenAI" in response:
            logger.error(f"[ERROR] user={user_id} response='{response}'")
        else:
            logger.info(f"[OK] user={user_id} response='{response[:80]}...'")

        bot.reply_to(message, response)

    bot.infinity_polling()

if __name__ == '__main__':
    run_bot(BOT_TOKEN, PROXY_API_KEY, MODEL_NAME)
