# CasperLab Examples

[Релиз 1.0.0](CHANGELOG.md) · [Безопасность](SECURITY.md) · [MIT](LICENSE)

Готовые примеры автоматизации через [API кабинета CasperLab](https://lk.casperlab.ru/docs/api). Запускайте команды из корня проекта. Каждый пример можно использовать отдельно.

## Установка

Для Python-примеров нужен Python 3.10 или новее. В каталог `vendor` включены локальные сборки Python SDK и Ansible Collection, поэтому публикации в реестрах ждать не нужно.

В PowerShell 7.1+ выполните следующие команды.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --no-index -r requirements.txt
$env:CASPERLAB_API_TOKEN = Read-Host -MaskInput
python -m examples.monitor --minimum 500 --days 7
```

В Bash используйте `python3 -m venv .venv`, `source .venv/bin/activate`, ту же команду установки и ввод ключа через `read -rsp 'Token: ' CASPERLAB_API_TOKEN`, затем `export CASPERLAB_API_TOKEN`. Примеры не загружают файлы .env. Завершив работу, очистите переменную через `Remove-Item Env:CASPERLAB_API_TOKEN` или `unset CASPERLAB_API_TOKEN`.

## 1. Мониторинг баланса и сроков услуг

[Скрипт мониторинга](examples/monitor.py) можно запускать по расписанию из корня проекта. Параметр `--minimum 500` проверяет баланс в рублях с правом `billing:read`. Параметр `--days 7` находит просроченные услуги и услуги, срок которых заканчивается в ближайшие семь дней, с правом `services:read`. Можно выбрать только одну проверку.

Код завершения 0 означает норму, 2 — предупреждение, 1 — ошибку выполнения. Флаг `--quiet` оставляет в журнале только число предупреждений. С флагом `--notify` скрипт при каждом запуске отправляет действующие предупреждения в Telegram.

## 2. Личный Telegram-бот

Для [бота](examples/telegram.py) нужны `billing:read`, `vps:read`, ключ бота в `TELEGRAM_BOT_TOKEN` и числовой ID владельца в `TELEGRAM_OWNER_ID`. Используйте отдельного бота без активного вебхука. Откройте личный чат и запустите `python -m examples.telegram`. Доступны команды `/balance`, `/vps` и `/status 42`. Бот игнорирует группы и других пользователей. Остановить процесс можно через Ctrl+C.

## 3–5. Питание VPS, нагрузка и расписание резервных копий

Вместо 42 укажите ID виртуальной машины. Для просмотра нужен `vps:read`. Для Node.js 22+ установка пакетов не нужна.

```bash
python -m examples.power 42 restart
node node/vps.mjs load 42
node node/vps.mjs backup 42 weekly
```

[Управление питанием](examples/power.py) поддерживает start, stop и restart. [Скрипт Node.js](node/vps.mjs) показывает среднюю и пиковую загрузку CPU за час и использование памяти по последней точке с данными CPU. Команда backup включает встроенное расписание daily или weekly, если тариф поддерживает резервное копирование. Немедленная копия при этом не создаётся.

Команды питания и настройки копий по умолчанию показывают план. Для выполнения нужны `vps:write` и флаг `--apply`. Перезагрузка прерывает работу сервера. При обрыве связи проверьте состояние до повторного запуска.

## 6–7. DNS и развёртывание через Ansible

В Linux или WSL с ansible-core 2.19+ установите коллекцию и проверьте план.

```bash
ansible-galaxy collection install --offline vendor/casperlab-cloud-1.0.0.tar.gz
ansible-playbook -i localhost, ansible/dns.yml --check -e "domain_id=42 subdomain=demo ipv4=192.0.2.10"
ansible-inventory -i ansible/inventory.casperlab.yml --graph
ansible-playbook -i ansible/inventory.casperlab.yml ansible/deploy.yml --limit casperlab_42 -e vm_id=42 --check
```

[DNS-плейбук](ansible/dns.yml) требует `domains:read` для просмотра и `domains:write` для записи. Чтобы заменить существующий адрес, укажите `-e old_ipv4=192.0.2.9`. Без этого параметра добавляется ещё одно значение. Для применения замените `--check` на `-e apply_dns=true`.

[Плейбук развёртывания](ansible/deploy.yml) использует `vps:read` для получения IP. Проверьте адрес, ключ хоста, SSH-доступ и sudo. На сервере должен быть настроен веб-сервер с каталогом /var/www/html. Для применения замените `--check` на `-e apply_deploy=true`. Плейбук публикует отдельную страницу casperlab-demo.html и сохраняет резервную копию предыдущей версии.

## 8–9. GitHub Actions и n8n

[Проверки кода](.github/workflows/test.yml) работают без ключей. [Мониторинг](.github/workflows/monitor.yml) запускается вручную из Actions. Задайте секрет `CASPERLAB_API_TOKEN` в окружении `monitoring` с правами `billing:read` и `services:read`. Запускайте только доверенные ветки. Задание завершится ошибкой при балансе ниже 500 рублей или приближении срока оплаты в течение семи дней.

Импортируйте [сценарий n8n](n8n/vps.json). В узле HTTP Request подключите Header Auth с именем заголовка `Authorization` и значением `Bearer <токен>` с правом `vps:read`. Запустите вручную. Узел HTTP получает первую страницу списка, а последняя операция оставляет только ID, имя и статус VPS.

## Проверка

```bash
python -m unittest discover -s tests
node --test tests/vps.test.mjs
```

Для отдельной проверки чтения реального API выполните `python -m tests.live` с правами `billing:read`, `services:read` и `vps:read`. Сообщения в Telegram эта команда не отправляет.

## Управление услугами

```bash
python -m examples.manage renew-off 42
python -m examples.manage cancel 42
python -m examples.manage delete-vm 17
```

Это команды предпросмотра. Для автопродления и отмены укажите ID услуги, для delete-vm — ID машины. Чтобы применить изменение, добавьте `--apply` и `--confirm-id ID`, повторив тот же номер. Нужны права services:write или vps:write соответственно. Отмена услуги VPS уничтожает привязанную машину. Удаление VPS также может отменить услугу. Выберите одну операцию. Сначала проверьте расчёт возврата. После сетевого сбоя проверьте результат перед повтором.

## Операции в 1.0.0

[Каталог операций и прав токена](OPERATIONS.md) охватывает заказ VPS и смену тарифа, резервные копии, снапшоты, Firewall, базы и почту хостинга, домены, SSL, тикеты и вебхуки. Для записи подтвердите точное имя операции. Проверьте ID и стоимость перед заказом. Восстановление перезаписывает данные. После тайм-аута проверьте состояние до повтора. Ответы могут содержать секреты, не записывайте их в журнал.

Предпросмотр работает без ключа. Для --apply передайте собственный JSON через stdin, например `{"vm_id":7,"name":"before"}`. Цены и ID условные. Firewall заменяет весь список правил. Копии и снапшоты могут создаваться в фоне.

```sh
python -m examples.operations --help
python -m examples.operations order_vps
python -m examples.operations set_firewall
# python -m examples.operations create_snapshot --apply create_snapshot < snapshot.json
```

## Инфраструктура в 0.4.0

Добавлены 30 операций. В [каталоге](OPERATIONS.md) указаны параметры и права для мониторинга, дисков, IP и PTR, копий в другом дата-центре, управления оплатой услуг и проверки скидок. Для disk_quote укажите прибавку в ГБ, для grow_disk и grow_system_disk задайте итоговый размер. Расширение необратимо. set_alerts заменяет все пять настроек. Удаление диска и восстановление копии требуют confirm=true и подтверждения имени операции. Перед списанием проверьте цену, после сбоя проверьте состояние услуги.

```sh
python -m examples.operations disk_quote
python -m examples.operations restore_offsite_backup
```

## Управление VPS в 0.5.0

[Каталог](OPERATIONS.md) включает 18 новых операций. Перед переустановкой или Rescue выберите один источник из node_images или node_iso_images. Для клона и переустановки нужен публичный SSH-ключ или пароль. Переустановка уничтожает данные. Сброс сети и переустановка требуют confirm=true и имени операции. Сверяйте стоимость клона и хранения образа. Для set_speed скопируйте mbps, monthly и charge из одного предложения vps_traffic. Не записывайте в журнал пароли, user_data, вывод приложения или данные консоли.

По умолчанию доступен предпросмотр. Пример консоли при выполнении возвращает ссылку для входа в кабинет.

```sh
python -m examples.operations reinstall_vps
python -m examples.operations import_iso
python -m examples.operations enter_rescue
```

## Хостинг в 0.6.0

Добавлены 84 маршрута. См. [каталог](OPERATIONS.md) для прав и параметров. Укажите service_id хостинга. Для записи повторите имя операции. Перед восстановлением явно выберите web, db, mail, cron и dns. Проверьте стоимость тарифа и опций. Git-деплой и загрузка могут перезаписать файлы. Используйте пути внутри web/. Файлы передаются в памяти, содержимое кодируется в base64. Временные ссылки и пароли храните вне журналов.

Все 84 примера по умолчанию локальные. Для выполнения передайте свой JSON через stdin и новый файл в защищённом каталоге. Скачивания сохраняются в двоичном виде. Подписанные ссылки в примерах вымышленные.

```sh
python -m examples.operations hosting_domains
python -m examples.operations upload_files
python -m examples.operations deploy_git
# python -m examples.operations hosting_domains --apply hosting_domains --output domains.json < params.json
```

## Домены, мониторинг, финансы и поддержка в 0.7.0

В [каталог](OPERATIONS.md) добавлены 52 операции. Для записи укажите точное имя операции в подтверждении. Перед оплатой проверьте счёт и платёжный профиль. После тайм-аута проверьте invoice_status до повтора. Перенос домена и приватность WHOIS могут быть платными.

Для download_attachment используйте stored_name из сообщения. Скачивания в SDK возвращают base64. Архив download_ssl может содержать закрытый ключ. Для webhook_secret нужен доступ webhooks:write. Храните файлы и пароли вне журналов.

В [portal.json](examples/portal.json) есть 52 локальных примера. Первые две команды только показывают запрос. Третья запрашивает отчёт с вашими параметрами из params.json (например, {"months":3}) и создаёт новый файл. Для выполнения всегда нужны собственный JSON и --output.

```sh
python -m examples.operations pay_invoice
python -m examples.operations download_attachment
python -m examples.operations spend_report --apply spend_report --output report.json < params.json
```
