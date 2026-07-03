# bazaar-filemanager-icons

Lightweight Bazaar/Breezy status emblems for Linux file managers.

This project provides small icon overlays for Bazaar working trees in:

- Nemo
- Caja
- Nautilus

The package is intentionally minimal. It does not try to be a full graphical
Bazaar client, and it does not provide context menus, commit dialogs, merge
wizards, or a Tortoise/RabbitVCS-style interface. It only adds visual emblems so
you can quickly see whether a file or directory belongs to a Bazaar/Breezy tree
and whether it has local changes.

## Why Breezy?

GNU Bazaar used the `bzr` command. Modern Python 3-compatible Bazaar workflows
are normally handled by Breezy, which uses the `brz` command and supports Bazaar
formats and network protocols. The extension therefore prefers `brz` and falls
back to legacy `bzr` when available.

## Emblems

The installed emblem names are:

- `bzr-repo`
- `bzr-clean`
- `bzr-modified`
- `bzr-added`
- `bzr-removed`
- `bzr-missing`
- `bzr-renamed`
- `bzr-conflicted`
- `bzr-unknown`
- `bzr-ignored`
- `bzr-error`

## Debian/Ubuntu package split

Source package:

- `bazaar-filemanager-icons`

Binary packages:

- `bazaar-filemanager-icons-common`
- `nemo-bazaar-filemanager-icons`
- `caja-bazaar-filemanager-icons`
- `nautilus-bazaar-filemanager-icons`

The file-manager packages depend on the common icon/core package and on a
Bazaar-compatible command-line client:

- `brz | bzr`

## Development checks

```sh
python3 -m unittest discover -s tests -v
python3 -m py_compile extensions/bazaar-filemanager-icons.py src/bazaar_filemanager_icons_core.py
```

If `brz` or `bzr` is installed, an offline local fixture can be created with:

```sh
tools/create-local-bazaar-fixture.sh /tmp/bazaar-filemanager-icons-fixture
tools/inspect-status.py /tmp/bazaar-filemanager-icons-fixture/work
```

## License

BSD 2-Clause. See `LICENSE` and `debian/copyright`.
