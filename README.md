# Hispofactory_bot

Telegram-бот заявок для HISPO (производство спортивной формы, Зеленоград).

## Что делает

- `/start` — показывает каталог и запускает квалификацию заявки.
- Квалификация: вид спорта → объём → сроки → имя → телефон.
- Готовую заявку бот отправляет менеджеру в Telegram (Admin ID из переменной `ADMIN_ID`).
- `/catalog` — повторно показать каталог.

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Токен бота от @BotFather |
| `ADMIN_ID` | Telegram ID менеджера, по умолчанию 884794993 |

Токен **не хранится в коде** — только в переменных окружения хостинга.

## Деплой на Railway

1. Открыть https://railway.app/new → New Project → Deploy from GitHub repo → `roden72-tech/Hispofactory_bot`.
2. В Variables добавить `TELEGRAM_BOT_TOKEN` и `ADMIN_ID`.
3. Deployments → Generate Domain — получить внешний адрес.
4. В @BotFather: /newbot → токен; /setwebhook не нужен, бот работает на polling.

## Локальный запуск

```bash
pip install -r requirements.txt
export TELEGRAM_BOT_TOKEN=123456:ABC
export ADMIN_ID=884794993
python bot.py
```

## Каталог и прайсы

Каталог лежит в `data/catalog.json`. Прайсы сейчас «по запросу» — менеджер присылает их в ответ на заявку.