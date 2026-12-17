"""One-shot checks for cron or GitHub Actions. Exit 2 means an alert."""
import argparse
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

from casperlab import CasperLab, CasperLabError

from .telegram import Telegram, TelegramError


def alerts(client, minimum, days, now):
    messages = []
    if minimum is not None:
        if not minimum.is_finite() or minimum < 0:
            raise ValueError("Invalid minimum")
        balance = client.account.balance()
        if balance < minimum:
            messages.append(f"Баланс {balance} ₽ ниже порога {minimum} ₽.")
    if days is not None:
        if not 0 <= days <= 365:
            raise ValueError("Invalid number of days")
        deadline = now + timedelta(days=days)
        for service in client.services.list():
            value = service.get("expires_at")
            if not value:
                continue
            expires = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
            if expires <= deadline:
                messages.append(f"Услуга #{service['id']}, срок до {expires.date()}.")
    return messages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum", help="Balance threshold in RUB")
    parser.add_argument("--days", type=int, help="Include expired and expiring services")
    parser.add_argument("--notify", action="store_true", help="Send alerts via Telegram")
    parser.add_argument("--quiet", action="store_true", help="Only print the count")
    args = parser.parse_args()
    if args.minimum is None and args.days is None:
        parser.error("Choose --minimum and/or --days")
    minimum = Decimal(args.minimum) if args.minimum is not None else None
    messages = alerts(CasperLab(), minimum, args.days, datetime.now(timezone.utc))
    print(f"Alerts: {len(messages)}")
    if messages and not args.quiet:
        print(*messages, sep="\n")
    if args.notify and messages:
        bot = Telegram()
        for start in range(0, len(messages), 25):
            bot.send("\n".join(messages[start:start + 25]))
    return 2 if messages else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, InvalidOperation, CasperLabError, TelegramError) as exc:
        sys.exit(f"Monitor failed: {type(exc).__name__}")
