"""Preview sample requests locally. Execution requires your own JSON on stdin."""
import argparse
import base64
import os
from pathlib import Path
import json
import sys

from casperlab import CasperLab, CasperLabError
from casperlab.operations import prepare

HOSTING = json.loads(Path(__file__).with_name("hosting.json").read_text(encoding="utf-8"))
PORTAL = json.loads(Path(__file__).with_name("portal.json").read_text(encoding="utf-8"))
SAMPLES = {
    **PORTAL,
    **HOSTING,
    "reinstall_vps": {"vm_id": 7, "iso_image_id": 2, "ssh_keys": "<public key>", "confirm": True},
    "reset_vps_password": {"vm_id": 7, "password": "<new secret>"},
    "vps_app": {"vm_id": 7},
    "set_user_data": {"vm_id": 7, "user_data": "#cloud-config\ntimezone: UTC\n"},
    "vps_console": {"vm_id": 7},
    "vps_apps": {},
    "format_disk": {"vm_id": 7, "volume_id": 9, "mount": "/mnt/data"},
    "list_images": {},
    "import_iso": {"vm_id": 7, "name": "rescue", "url": "https://example.org/rescue.iso"},
    "delete_image": {"image_id": 8},
    "node_images": {"vm_id": 7},
    "node_iso_images": {"vm_id": 7},
    "create_image": {"vm_id": 7, "name": "before-upgrade"},
    "clone_vps": {"vm_id": 7, "hostname": "clone", "ssh_keys": "<public key>", "billing_period": 1},
    "set_speed": {"vm_id": 7, "mbps": 500, "monthly": 300, "charge": 100},
    "reset_network": {"vm_id": 7, "confirm": True},
    "enter_rescue": {"vm_id": 7, "image_id": 8},
    "leave_rescue": {"vm_id": 7},
    "vps_tasks": {"vm_id": 7, "page": 1},
    "vps_stats": {"vm_id": 7, "timeframe": "day"},
    "set_alerts": {"vm_id": 7, "cpu": 90, "mem": 90, "disk": 85, "down": True, "cooldown_hours": 12},
    "vps_traffic": {"vm_id": 7},
    "list_disks": {"vm_id": 7},
    "disk_quote": {"vm_id": 7, "size_gb": 20},
    "add_disk": {"vm_id": 7, "size_gb": 20},
    "grow_system_disk": {"vm_id": 7, "size_gb": 100},
    "grow_disk": {"vm_id": 7, "volume_id": 9, "size_gb": 40},
    "delete_disk": {"vm_id": 7, "volume_id": 9, "confirm": True},
    "set_ptr": {"vm_id": 7, "ip_id": 2, "ptr": "mail.example.org"},
    "ip_quote": {"vm_id": 7},
    "add_ipv4": {"vm_id": 7},
    "remove_ip": {"vm_id": 7, "ip_id": 2},
    "enable_ipv6": {"vm_id": 7},
    "list_offsite": {"vm_id": 7},
    "enable_offsite": {"vm_id": 7},
    "disable_offsite": {"vm_id": 7},
    "create_offsite_backup": {"vm_id": 7, "note": "before deploy"},
    "delete_offsite_backup": {"vm_id": 7, "volid": "<from list_offsite>"},
    "restore_offsite_backup": {"vm_id": 7, "volid": "<from list_offsite>", "confirm": True},
    "renew_service": {"service_id": 8, "billing_period": 3},
    "change_period": {"service_id": 8, "billing_period": 6},
    "change_billing": {"service_id": 8, "mode": "hourly"},
    "pause_service": {"service_id": 8},
    "resume_service": {"service_id": 8},
    "check_promo": {"promo_code": "DEMO", "product_id": 1, "billing_period": 3},
    "trial_status": {},
    "welcome_status": {},
    "offsite_offer": {},
    "products": {"category": "vps", "vps_offers": 1},
    "order_vps": {"product_id": 1, "region_id": 2, "iso_image_id": 3,
                  "billing_period": 1, "hostname": "demo", "ssh_keys": "<public key>"},
    "change_plan": {"vm_id": 7, "product_id": 2, "reboot": False},
    "create_backup": {"vm_id": 7, "note": "before deploy"},
    "restore_backup": {"vm_id": 7, "volid": "<from list_backups>", "confirm": True},
    "delete_backup": {"vm_id": 7, "volid": "<from list_backups>"},
    "create_snapshot": {"vm_id": 7, "name": "before"},
    "delete_snapshot": {"vm_id": 7, "snapshot": "before"},
    "set_firewall": {"vm_id": 7, "enabled": True, "policy_in": "ACCEPT", "rules": [
        {"type": "in", "action": "DROP", "proto": "tcp", "dport": "8080", "source": "192.0.2.1"}]},
    "create_database": {"service_id": 8, "name": "demo", "password": "<secret>"},
    "create_mailbox": {"service_id": 8, "domain": "example.org", "account": "demo", "password": "<secret>"},
    "register_domain": {"name": "example.org", "domain_contact_id": 9, "expected_price": 1000},
    "renew_domain": {"domain_id": 5, "expected_price": 1000},
    "order_ssl": {"plan": "<from ssl_plans>", "domain": "example.org", "period_years": 1, "expected_price": 1000},
    "install_ssl_vm": {"vm_id": 7, "certificate_id": 3},
    "create_ticket": {"subject": "Question", "department": "technical", "priority": "low", "message": "Example"},
    "create_webhook": {"url": "https://example.org/hook", "events": ["ticket.replied"], "enabled": False},
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=SAMPLES)
    parser.add_argument("--apply", metavar="OPERATION")
    parser.add_argument("--output", help="New private result file for hosting calls")
    args = parser.parse_args()
    name = args.operation
    if args.apply is None:
        method, path, body = prepare(name, SAMPLES[name], name)
        if name in HOSTING:
            print(method, path.split("?")[0], json.dumps(SAMPLES[name] if "url" not in SAMPLES[name] else {"url": "<signed URL>"}))
        else:
            print(method, path, json.dumps(body))
        return
    if args.apply != name:
        parser.error("Repeat the operation name after --apply")
    try:
        params = json.load(sys.stdin)
        if not isinstance(params, dict):
            parser.error("Expected a JSON object")
        if name == "vps_console":
            prepare(name, params, name)
            print("https://lk.casperlab.ru/console/" + str(params["vm_id"]))
            return
        if name in HOSTING or name in PORTAL:
            if not args.output:
                parser.error("Provide --output for private responses")
            with open(args.output, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as output:
                result = CasperLab().execute(name, params, confirmation=name)
                if name.startswith("download_"):
                    output.write(base64.b64decode(result["base64"], validate=True))
                else:
                    output.write(json.dumps(result, ensure_ascii=False).encode())
            print("Response saved. Check remote state before retrying.")
            return
        CasperLab().execute(name, params, confirmation=name)
    except (ValueError, OSError, CasperLabError):
        parser.exit(1, "Check input, permissions and remote state before retrying.\n")
    print("Request accepted. Check the portal for status and credentials.")


if __name__ == "__main__":
    main()
