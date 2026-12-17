"""Private Telegram bot. Only read operations are exposed."""
import json
import os
import re
import sys
import time
from http.client import HTTPException, HTTPSConnection

from casperlab import CasperLab, CasperLabError


class TelegramError(Exception):
    pass


class Telegram:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        owner = os.getenv("TELEGRAM_OWNER_ID", "")
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", self.token) or not re.fullmatch(r"[1-9][0-9]*", owner):
            raise ValueError("Set TELEGRAM_BOT_TOKEN and the numeric TELEGRAM_OWNER_ID")
        self.owner = int(owner)

    def call(self, method, **params):
        conn = HTTPSConnection("api.telegram.org", timeout=40)
        try:
            conn.request("POST", f"/bot{self.token}/{method}", json.dumps(params),
                         {"Content-Type": "application/json"})
            response = conn.getresponse()
            data = json.loads(response.read())
            if response.status != 200 or not data.get("ok"):
                raise TelegramError(f"Telegram request failed (HTTP {response.status})")
            return data["result"]
        except (OSError, HTTPException, ValueError, KeyError) as exc:
            raise TelegramError("Telegram communication failed") from exc
        finally:
            conn.close()

    def send(self, text):
        self.call("sendMessage", chat_id=self.owner, text=text[:3800])


def reply(client, message, owner):
    chat = message.get("chat", {})
    if (chat.get("type") != "private" or chat.get("id") != owner
            or message.get("from", {}).get("id") != owner):
        return None
    text = message.get("text", "").strip()
    if text == "/balance":
        return f"Баланс: {client.account.balance()} ₽"
    if text == "/vps":
        servers = list(client.vps.list())
        lines = [f"VPS: {len(servers)}"]
        lines.extend(f"#{vm['id']}  {vm['status']}" for vm in servers[:50])
        if len(servers) > 50:
            lines.append("Показаны первые 50.")
        return "\n".join(lines)
    if re.fullmatch(r"/status [1-9][0-9]{0,17}", text):
        live = client.vps.live(int(text.split()[1]))
        if not live.get("available"):
            return "Статус недоступен."
        return f"{live['status']}, uptime: {live['uptime']} с"
    return "Команды: /balance, /vps, /status 42"


def main():
    client = CasperLab()
    bot = Telegram()
    offset = 0
    while True:
        try:
            updates = bot.call("getUpdates", offset=offset, timeout=25, allowed_updates=["message"])
            for update in updates:
                offset = update["update_id"] + 1
                try:
                    answer = reply(client, update.get("message", {}), bot.owner)
                except (CasperLabError, KeyError):
                    answer = "Не удалось получить данные. Проверьте права токена."
                if answer:
                    bot.send(answer)
        except TelegramError as exc:
            print(exc, file=sys.stderr)
            time.sleep(10)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        pass
