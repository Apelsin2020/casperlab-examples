"""Read-only checks. Never contacts Telegram or applies power or backup changes."""
import subprocess
import sys
from datetime import datetime, timezone
from decimal import Decimal

from casperlab import CasperLab
from examples.monitor import alerts
from examples.telegram import reply


def main():
    client = CasperLab()
    alerts(client, Decimal("500"), 7, datetime.now(timezone.utc))
    print("Billing and service checks OK")
    message = {"chat": {"type": "private", "id": 1}, "from": {"id": 1}}
    for command in ["/balance", "/vps"]:
        reply(client, dict(message, text=command), 1)
        print(command, "OK")
    vm = next(iter(client.vps.list()), None)
    if vm:
        vm_id = str(vm["id"])
        reply(client, dict(message, text="/status " + vm_id), 1)
        print("VM live status OK")
        result = subprocess.run(["node", "node/vps.mjs", "load", vm_id], stdout=subprocess.DEVNULL)
        if result.returncode:
            return 1
        print("VM metrics OK")
    else:
        print("VM checks skipped: empty inventory")
    return 0


if __name__ == "__main__":
    sys.exit(main())
