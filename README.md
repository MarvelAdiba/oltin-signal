# Oltin signal

XAU/USD H1 ni har soatda tekshiradi (EMA 50/200, RSI, ATR) va Telegramga signal yuboradi.
**Savdo ochmaydi. Bu moliyaviy maslahat emas.** Yangiliklar filtri yo'q.

## Sozlash
1. Telegram: `@BotFather` -> `/newbot` -> tokenni oling. Yangi botga `/start` yozing.
2. Chat ID: `@userinfobot` ga `/start` yozing, `Id` raqamini oling.
3. https://twelvedata.com da bepul API kalit oling.
4. Repo: **Settings -> Secrets and variables -> Actions -> New repository secret**
   - `TELEGRAM_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `TWELVE_API_KEY`
5. **Actions -> Oltin signal -> Run workflow** (test yoqilgan holda). Telegramga sinov xabari kelishi kerak.

Token va kalitlarni kodga yozmang.

## Ikkinchi strategiya ("mening strategiyam")
Oxirgi to'liq kunning tepa/past narxidan: sabzi chiziq = kun o'rtasi, qizil chiziqlar = tepa/pastdan yarim kun nariga.
H1 shami sabzi chiziqdan tepaga yopilsa BUY, pastga yopilsa SELL. SL sabzi chiziqdan 5$ narida, TP qizil chiziqda.
Har yo'nalishda kuniga bitta signal. Sinov xabarida chiziqlar ham ko'rsatiladi.

Kuzatiladigan paralar: XAU/USD va EUR/USD (EUR/USD da SL zaxirasi 10 pips). Ro'yxat: `oltin.py` dagi `PAIRS`.
