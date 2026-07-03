# bazaar-filemanager-icons project status

## Implemented

- Pure Python Bazaar/Breezy status parser and mapper.
- Runtime command selection: prefer `brz`, fall back to legacy `bzr`.
- Lightweight InfoProvider extension shared by Nemo, Caja, and Nautilus.
- Worker-process architecture so status calls do not run directly in the file
  manager UI process.
- Original SVG hicolor emblem set using `bzr-*` names.
- Split Debian packaging:
  - `bazaar-filemanager-icons-common`
  - `nemo-bazaar-filemanager-icons`
  - `caja-bazaar-filemanager-icons`
  - `nautilus-bazaar-filemanager-icons`
- Local fixture and inspection helper scripts.

## Validation performed while generating this repository

```sh
python3 -m unittest discover -s tests -v
python3 -m py_compile extensions/bazaar-filemanager-icons.py src/bazaar_filemanager_icons_core.py
```

Both checks passed.

## Not validated in the generation container

- Live Bazaar/Breezy fixture test, because neither `brz` nor `bzr` was
  installed in the container.
- Full Debian package build, because debhelper was not installed in the
  container.
- Real Nemo/Caja/Nautilus GUI integration, because the container has no desktop
  session.

## Suggested validation on the Codex VM

```sh
cd ~/Projects/deb-packages/source/bazaar-filemanager-icons

python3 -m unittest discover -s tests -v
python3 -m py_compile   extensions/bazaar-filemanager-icons.py   src/bazaar_filemanager_icons_core.py

# Optional live check, when brz or bzr is installed:
tools/create-local-bazaar-fixture.sh /tmp/bazaar-filemanager-icons-fixture
tools/inspect-status.py /tmp/bazaar-filemanager-icons-fixture/work
```

## Notes

Bazaar is legacy software. Breezy is the maintained Python 3-compatible
successor and supports Bazaar formats and protocols. This extension therefore
uses the Bazaar-compatible command that is available on the system, preferring
`brz` over `bzr`.
