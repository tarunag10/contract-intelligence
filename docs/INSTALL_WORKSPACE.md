# Offline per-user workspace installation

Use a trusted checkout and a regular local account on POSIX with Python 3.10 or newer, a POSIX shell, SQLite, ZIP support, directory locking and an executable local filesystem. Neither a plugin nor a model account is required. The default launcher uses **unencrypted SQLite for fictional data only**. Do not put actual contracts, personal data or secrets in the exercise.

## Install and start

From the repository root run

~~~sh
python3 -I -B tools/install_workspace.py
"$HOME/Contract-Workspace/start" --check
"$HOME/Contract-Workspace/start"
~~~

The installer builds the archive locally. It never downloads packages, changes PATH, creates a service, starts a listener during installation or modifies a system installation. The default directory must be absent. To choose a different path, run the installer once with a new directory argument, for example

~~~sh
python3 -I -B tools/install_workspace.py "$HOME/Workspace test"
"$HOME/Workspace test/start" --check
"$HOME/Workspace test/start"
~~~

Choose unsynchronised local storage outside any Git checkout. The existing parent must belong to the account and must not be writable by its group or other users. Symbolic links, parent traversal and unsafe shared ancestors are refused. Use a real path if a home or temporary path is a symbolic link.

The launcher prints an address on 127.0.0.1 with an automatically assigned port and a fresh access token. Open that address in a local browser and enter the token. Keep the terminal private. Never publish, forward or log the token. Press Ctrl+C in the terminal to stop the server. Restart with the same launcher to reopen the same data. No browser starts automatically.

## What is installed

| Path relative to the selected directory | Contents |
| --- | --- |
| start | Owner-only launcher bound to the Python interpreter used to install |
| program/workspace.pyz | Local Python application archive |
| program/SHA256SUMS | Expected archive digest |
| data/ | Separate private working directory. The first launch creates workspace.sqlite3 |

The installer builds in a temporary sibling directory, checks the launcher and the isolated application's help command, then publishes by a single rename. Concurrent installers coordinate with a parent directory lock. Existing destinations are refused, even if empty. Failed builds remove staging files under ordinary error handling. After abrupt termination, inspect any leftover .workspace- directories privately before cleanup.

The launcher checks ownership, permissions, file types and the archive digest before every start. The digest must match both the checksum file and a value embedded in the launcher. The --check option does this without starting a server or opening the database. It cannot verify the trustworthiness of the original checkout, launcher, interpreter, installed libraries or stored matters. Use a trusted account and filesystem. A same-account attacker can modify the launcher.

The launcher uses isolated Python, so keep the original interpreter or virtual environment available outside any disposable build directory. Optional PDF and Word features require their dependencies in that environment. No user-site or inherited PYTHONPATH packages are loaded. A successful integrity check does not test these optional tools.

## Updates and recovery

If verification fails, stop and investigate. Keep the data directory private. Never edit the checksum to force a launch. Install a reviewed version in another new directory and verify it independently. The new installation starts with its own empty storage. This installer performs no migration, rollback, deletion or compatibility conversion. Keep the prior installation intact until its data has been separately backed up and any migration verified. Removing the entire installation also removes its data.

## Regression test

~~~sh
python3 -B -m unittest discover -s tests -p test_install_workspace.py -v
~~~

These checks use temporary storage, launch a real loopback HTTP process, verify file modes and exercise tampering, unsafe paths, failed builds and concurrent destination creation. No production workspace is opened.
