#!/bin/bash
# Adapted from frappe/hrms .github/helper/install.sh (pilot route). UNVERIFIED until the Actions run page shows it.
set -eo pipefail
export PATH="$HOME/pilot/bin:$HOME/.local/bin:$PATH"
export UV_PYTHON="${UV_PYTHON:-3.14}"
[ -n "${GITHUB_PATH:-}" ] && printf '%s\n' "$HOME/pilot/bin" "$HOME/.local/bin" >> "$GITHUB_PATH"
FB=version-16

curl -fsSL https://raw.githubusercontent.com/frappe/pilot/develop/install.sh | sh -s -- --ci
pilot new frappe-bench --frappe-branch "$FB"
pilot -b frappe-bench set-bench-config python "3.14"
pilot -b frappe-bench set-bench-config admin_allow_site_to_pilot_communication false
pilot -b frappe-bench set-bench-config watch_apps_js false
pilot -b frappe-bench set-bench-config mariadb_existing true
pilot -b frappe-bench set-bench-config mariadb_host 127.0.0.1
pilot -b frappe-bench set-bench-config mariadb_port 3306
pilot -b frappe-bench set-bench-config mariadb_admin_user root
pilot -b frappe-bench set-bench-config mariadb_password root
pilot -b frappe-bench init

printf '[client]\nskip-ssl\n' > ~/.my.cnf
mariadb --host 127.0.0.1 --port 3306 -u root -proot -e "SET GLOBAL character_set_server = 'utf8mb4'"
mariadb --host 127.0.0.1 --port 3306 -u root -proot -e "SET GLOBAL collation_server = 'utf8mb4_unicode_ci'"

# the app must be the root of its own git repo
rm -rf /tmp/rig_platform_app && cp -r apps/rig_platform /tmp/rig_platform_app
git -C /tmp/rig_platform_app init -q -b main
git -C /tmp/rig_platform_app add -A
git -C /tmp/rig_platform_app -c user.email=ci@example.invalid -c user.name=ci commit -q -m ci

cd "$HOME/pilot/benches/frappe-bench"
uv pip install --python env/bin/python -e "apps/frappe[test]"
pilot get-app https://github.com/frappe/payments --branch "$FB" --skip-assets
pilot get-app https://github.com/frappe/erpnext --branch "$FB" --skip-assets
pilot get-app /tmp/rig_platform_app --branch main --skip-assets

pilot -b frappe-bench start > "${RUNNER_TEMP:-/tmp}/pilot.log" 2>&1 &
curl --fail --silent --show-error --retry 30 --retry-connrefused --retry-delay 1 http://127.0.0.1:7000/api/v1/health

pilot build --apps frappe
pilot new-site test_site --admin-password admin --apps frappe payments erpnext rig_platform --skip-assets
pilot frappe --site test_site set-config -p allow_tests True
pilot frappe --site test_site set-config -p use_mysqlclient 1
