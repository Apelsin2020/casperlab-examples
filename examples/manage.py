"""Preview by default. Write only with --apply and a matching target ID."""
import argparse
import sys

from casperlab import CasperLab, CasperLabError


def manage(client, action, target, apply=False, confirm_id=None):
    if target <= 0 or (apply and target != confirm_id):
        raise ValueError("Check the target ID and repeat it using --confirm-id when applying")
    if action == "delete-vm":
        vm = client.vps.get(target)
        if vm.get("id") != target:
            raise ValueError("Unexpected VM identity")
        if not apply:
            return f"Preview: destroy VM {target} ({vm['status']}) and cancel its linked service"
        return client.vps.delete(target, confirm_id=confirm_id)["message"]
    if action == "cancel":
        preview = client.services.cancel_preview(target)
        if preview.get("cancellable") is not True:
            raise ValueError("Service is not cancellable")
        if not apply:
            return f"Preview: cancel service {target}, including any linked VPS. Estimated refund: {preview['refund']} RUB"
        return client.services.cancel(target, confirm_id=confirm_id)["message"]
    enabled = {"renew-on": True, "renew-off": False}[action]
    current = client.services.get(target)["auto_renew"]
    if current is enabled:
        return "Already in desired state"
    if not apply:
        return f"Preview: service {target}, auto_renew {current} -> {enabled}"
    result = client.services.set_auto_renew(target, enabled)
    return f"Service {target}, auto_renew {result['auto_renew']}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["renew-on", "renew-off", "cancel", "delete-vm"])
    parser.add_argument("target", type=int)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-id", type=int)
    args = parser.parse_args()
    try:
        print(manage(CasperLab(), args.action, args.target, args.apply, args.confirm_id))
    except (ValueError, KeyError, CasperLabError) as exc:
        sys.exit(str(exc))
