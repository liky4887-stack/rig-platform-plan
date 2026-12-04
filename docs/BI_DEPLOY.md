# BI tool deployment notes (NOT MEASURED, nothing here was run)

The owner said Insights, Metabase and similar are fine, internal use only. Which one is OPEN. Each is a separate service, so this CI does not host or test them. Every line below is READ from the page named, not run.

## Frappe Insights
- Source: https://raw.githubusercontent.com/frappe/insights/develop/README.md (read). Offers a Frappe Cloud route, a docker-compose route (`docker-compose.yml` and `init.sh` from its repo, then `docker compose up -d`) and a bench route. It also says `server_script_enabled` must be set in the site config for the docker route (read).
- Fit: runs on the same Frappe stack. INFERENCE: it can read the ERPNext database directly. OPEN: whether v16 of ERPNext is supported by the Insights release the owner would install.

## Metabase (open source edition)
- Source: https://www.metabase.com/docs/latest/installation-and-operation/running-metabase-on-docker (read): `docker run -d -p 3000:3000 --name metabase metabase/metabase:<tag>`, port 3000. Use a pinned tag, not latest.
- Licence: https://www.metabase.com/license/ (read): the open source edition is AGPL. Internal use fits the owner's steering.
- INFERENCE: for real use it needs its own application database (the default embedded one is meant for trials; check the page). Connect it to MariaDB with a READ-ONLY database user limited to the Rig Platform tables.

## Apache Superset
- Source: https://superset.apache.org/docs/installation/docker-compose (read). Its docs describe docker compose as a way to try it; check that page before production use. OPEN.

## Rules that apply to any of them (owner / plan)
- Read-only database user. No write access to ERPNext tables.
- A BI chart is a view, never a signature or an approval (automation boundary).
- Client users (Rig Client role) never get BI access; BI sees all rows, so it is for internal roles only. INFERENCE from the client row rules in permissions.py.
- Reports to the client come from the app's own documents page, not from BI.
- Run it once on a copy and write the result here as MEASURED. Until then it is only a plan.
