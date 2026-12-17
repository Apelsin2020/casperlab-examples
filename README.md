# CasperLab Examples

[Release 1.0.0](CHANGELOG.md) · [Security](SECURITY.md) · [MIT](LICENSE)

Run small automation tasks against the [CasperLab API](https://lk.casperlab.ru/docs/api). Each example works independently. Use a separate personal token with the minimum permissions for each job.

[Русское руководство](README.ru.md)

| Example | Runtime | API scope |
| --- | --- | --- |
| [Balance and renewal alerts](examples/monitor.py) | Python 3.10+ | `billing:read` for balance, `services:read` for expiry |
| [Private Telegram bot](examples/telegram.py) | Python 3.10+ | `billing:read`, `vps:read` |
| [VPS power](examples/power.py) | Python 3.10+ | `vps:read` for preview, `vps:write` for changes |
| [CPU and memory](node/vps.mjs) | Node.js 22+ | `vps:read` |
| [Automatic backup schedule](node/vps.mjs) | Node.js 22+ | `vps:read` for preview, `vps:write` for changes |
| [DNS record](ansible/dns.yml) | Ansible Core 2.19+ | `domains:read` for preview, `domains:write` for changes |
| [Static page deployment](ansible/deploy.yml) | Ansible and SSH | `vps:read` |
| [GitHub Actions](.github/workflows/monitor.yml) | GitHub-hosted runner | `billing:read`, `services:read` |
| [n8n workflow](n8n/vps.json) | n8n | `vps:read` |

## Quick start

From the repository root, set `CASPERLAB_API_TOKEN` through your shell or secret manager. No example loads a .env file. The vendor directory contains two CasperLab packages built locally before registry publication. Install only the dependencies you need.

```bash
read -rsp 'CasperLab token: ' CASPERLAB_API_TOKEN
export CASPERLAB_API_TOKEN
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index -r requirements.txt
python -m examples.monitor --minimum 500 --days 7
```

On PowerShell 7.1+ use `$env:CASPERLAB_API_TOKEN = Read-Host -MaskInput`, `python -m venv .venv` and `.venv\Scripts\Activate.ps1`. Clear the token after use with `Remove-Item Env:CASPERLAB_API_TOKEN` or `unset CASPERLAB_API_TOKEN` in Bash.

## Monitoring and Telegram

The monitor checks only the requested thresholds. It includes overdue services, ignores missing expiry dates and uses UTC for dates without a timezone. Exit codes are 0 for OK, 2 for alerts and 1 for runtime errors. Use `--quiet` to print only the count. Schedule it with cron using the repository as the working directory. Every invocation with `--notify` sends current alerts again if any exist.

For Telegram, set `TELEGRAM_BOT_TOKEN` and your positive numeric `TELEGRAM_OWNER_ID`. Start a private chat with your bot. Use a dedicated bot without a webhook or another poller. Launch `python -m examples.telegram` and try `/balance`, `/vps` or `/status 42`. The bot ignores groups and other users. Only the monitor's optional `--notify` flag sends unsolicited alerts. [Telegram Bot API](https://core.telegram.org/bots/api#getupdates)

## VPS

Replace 42 with the VM ID. Node scripts use built-in fetch and report hourly CPU statistics and the latest memory sample with CPU data.

```bash
node node/vps.mjs load 42
node node/vps.mjs backup 42 daily
python -m examples.power 42 restart
```

Backup and power commands preview by default. Append `--apply` to submit the change. Backup enables the portal's daily or weekly schedule for an eligible plan. It does not create an immediate copy. Power accepts start, stop and restart. A restart is disruptive. Check current status before retrying an interrupted operation.

## Ansible

Run on Linux or WSL. The inventory reads VM addresses without logging in to the guests. Verify the selected host, SSH account and host key. Deployment requires an existing web server serving /var/www/html and sudo access. It writes casperlab-demo.html and backs up an existing copy.

```bash
ansible-galaxy collection install --offline vendor/casperlab-cloud-1.0.0.tar.gz
ansible-playbook -i localhost, ansible/dns.yml --check -e "domain_id=42 subdomain=demo ipv4=192.0.2.10"
ansible-inventory -i ansible/inventory.casperlab.yml --graph
ansible-playbook -i ansible/inventory.casperlab.yml ansible/deploy.yml --limit casperlab_42 -e vm_id=42 --check
```

To replace an existing A record, include `-e old_ipv4=192.0.2.9`. Otherwise the task adds a value. To apply, remove `--check` and add `-e apply_dns=true` or `-e apply_deploy=true` to the corresponding command.

## Integrations and tests

The test workflow uses no account secrets. The manually triggered monitor workflow expects `CASPERLAB_API_TOKEN` in the GitHub environment `monitoring`. It fails when the balance is below 500 RUB or a service expires within seven days. Only run trusted branches with secrets.

Import [vps.json](n8n/vps.json) into n8n. In the HTTP Request node select a [Header Auth credential](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/) named `Authorization` with value `Bearer <token>`. Run manually. Only the first API page is queried. The final node keeps ID, name and status. The HTTP node receives the full page.

Run `python -m unittest discover -s tests` and `node --test tests/vps.test.mjs` offline. Optional `python -m tests.live` uses real read access to billing, services and VPS. It never sends Telegram messages.

## Service management

```bash
python -m examples.manage renew-off 42
python -m examples.manage cancel 42
python -m examples.manage delete-vm 17
```

These commands only preview. Use service IDs for renewal and cancellation and VM IDs for delete-vm. To apply, add both `--apply` and `--confirm-id ID` with the same ID. Requires services:write or vps:write respectively. Cancellation of a VPS service destroys the linked VM. Deleting a VM can also cancel its service. Use one operation only. Check the cancellation preview first. Never automatically retry a write after a timeout.

## Operations in 1.0.0

See the [operation and token scope reference](OPERATIONS.md) for VPS orders and plans, backups, snapshots, firewall, hosting databases and email, domains, SSL, tickets and webhooks. Confirm writes with the exact operation name. Check IDs and prices before ordering. Restores overwrite data. Check state after timeouts before retrying. Keep responses out of logs as they can contain secrets.

Preview locally without credentials. With --apply supply your own JSON on stdin, e.g. `{"vm_id":7,"name":"before"}`. Sample IDs and prices are fictitious. Firewall rules replace the entire list. Backups and snapshots can run asynchronously.

```sh
python -m examples.operations --help
python -m examples.operations order_vps
python -m examples.operations set_firewall
# python -m examples.operations create_snapshot --apply create_snapshot < snapshot.json
```

## Infrastructure in 0.4.0

The [catalog](OPERATIONS.md) adds 30 operations for monitoring, disks, IPs, PTR, offsite backups, billing and offers. Use additional GB for disk_quote and the final size for grow_disk or grow_system_disk. Growth is irreversible. set_alerts replaces all five settings. Disk deletion and offsite restore require confirm=true and operation confirmation. Verify prices and check remote state before retrying.

```sh
python -m examples.operations disk_quote
python -m examples.operations restore_offsite_backup
```

## VPS management in 0.5.0

See the [catalog](OPERATIONS.md) for 18 new operations. Choose one node image for reinstall or rescue. Provide a public SSH key or password for clones and reinstalls. Reinstallation erases data. Both reinstall and network reset require confirm=true and operation confirmation. Check clone and image storage fees. Pass mbps, monthly and charge from one vps_traffic offer to set_speed. Keep passwords, user_data, app output and console sessions out of logs.

Preview only by default. The console example opens no session and returns a portal link when applied.

```sh
python -m examples.operations reinstall_vps
python -m examples.operations import_iso
python -m examples.operations enter_rescue
```

## Hosting in 0.6.0

See the [catalog](OPERATIONS.md) for all 84 additions. Use the hosting service_id and confirm writes by name. Select web, db, mail, cron and dns explicitly for restores. Review plan and add-on charges. Deployment and uploads can overwrite files. Use paths under web/. File transfers are buffered in memory with base64 content. Keep passwords and signed links out of logs.

All 84 previews are offline. Supply your own JSON on stdin and a new file under a private directory when applying. Downloads are saved as bytes. Signed URLs in fixtures are fictitious.

```sh
python -m examples.operations hosting_domains
python -m examples.operations upload_files
python -m examples.operations deploy_git
# python -m examples.operations hosting_domains --apply hosting_domains --output domains.json < params.json
```

## Domains, monitoring, billing and support in 0.7.0

The [catalog](OPERATIONS.md) adds 52 operations. Confirm writes with the exact operation name. Review the invoice and billing profile before paying. After a timeout check invoice_status before retrying. Domain transfer and WHOIS privacy can incur charges.

Use the message attachment's stored_name for download_attachment. SDK downloads return base64. The download_ssl archive may include a private key. Reading webhook_secret requires webhooks:write. Keep files and passwords out of logs.

See [portal.json](examples/portal.json) for 52 offline samples. The first two commands only preview requests. The third uses your params.json (for example {"months":3}) to fetch a report into a new file. Execution requires your own JSON and --output.

```sh
python -m examples.operations pay_invoice
python -m examples.operations download_attachment
python -m examples.operations spend_report --apply spend_report --output report.json < params.json
```
