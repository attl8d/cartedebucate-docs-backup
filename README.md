# Plane pages backup

Daily copy of every page in the Plane project CDB. Plane's free plan keeps no
page history, so this repo's git history is the history.

- `backup.py` reads all project pages through the Plane API and writes each
  one to `pages/` as HTML, plus `pages/index.json` with titles and dates.
- `.github/workflows/backup.yml` runs it every night and commits only when
  something changed. It can also be started by hand from the Actions tab.
- It needs one Actions secret, `PLANE_API_KEY` (a Plane personal access token).

To restore a page: open its file under `pages/`, click History, pick the
version you want, and paste its content back into the Plane page.
