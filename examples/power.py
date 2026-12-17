"""Plan a VPS power command. Pass --apply to submit it."""
import argparse
import sys

from casperlab import CasperLab, CasperLabError


def power(client, vm_id, action, apply=False):
    live = client.vps.live(vm_id)
    status = live.get("status")
    if not live.get("available") or status not in ("running", "stopped"):
        raise ValueError("No stable status. No action taken.")
    if (status, action) in (("running", "start"), ("stopped", "stop")):
        return "Already in desired state"
    if action == "restart" and status != "running":
        raise ValueError("Cannot restart a stopped VM")
    commands = {"start": client.vps.start, "stop": client.vps.stop, "restart": client.vps.restart}
    if not apply:
        return f"Preview: {action} VM {vm_id}"
    commands[action](vm_id)
    return f"Submitted: {action} VM {vm_id}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vm_id", type=int)
    parser.add_argument("action", choices=["start", "stop", "restart"])
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        print(power(CasperLab(), args.vm_id, args.action, args.apply))
    except (ValueError, CasperLabError) as exc:
        sys.exit(str(exc))
