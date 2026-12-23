# Opt-in desktop Word acceptance check

**Desktop result pending.** The Linux tests exercise the harness and synthetic OOXML fixture only. They do not run Microsoft Word. This manual gate supplements [Word redlining](WORD_REDLINING.md).

## Preparation

Use a disposable, interactive Windows desktop with a licensed, already activated Microsoft Word installation and a dedicated local user profile. Complete Word first-run prompts and close Word. Disable add-ins and startup templates. Set TEMP and TMP to private local storage, outside synchronised folders. Disconnect networking or deny all network access to both Python and Word before running. The script makes no network requests, but cannot enforce isolation for the desktop application, its profile or operating system. Never use an unattended production service account.

Provision Python 3.10 or above with python-docx, lxml and Windows-only pywin32 in a dedicated environment before isolation. For example, from the repository root with an authorised local wheel directory:

```powershell
python -m venv .word-test
.word-test\Scripts\python.exe -m pip install --no-index --find-links C:\approved-wheels python-docx lxml pywin32
.word-test\Scripts\python.exe tools\check_desktop_word.py --offline-desktop
```

The switch explicitly confirms these conditions. There is no filename, directory, document URL or input template argument. The runner creates only a fixed fictional document pair and native tracked comparison under a temporary directory. It requests a separate Word automation instance, sets macro automation security to force-disable before opening documents, disables automatic repair on open and avoids adding files to the recent list. It asks Word to close each document and quit the instance, even when a check fails. External interruption may require manual cleanup. Destroy the disposable profile afterwards.

## Evidence and limits

Capture the exact checkout revision, OS and package versions, console output, process exit code and any unexpected prompts or recovery behaviour. The first JSON line identifies Word version and build, comparison boundaries and hashes of the generated original, revised and tracked documents. A version line alone is not success.

The test opens two fresh copies of the tracked file. It checks Word recognises pending changes, accepts all in one and rejects all in the other, saves, closes and reopens each. It requires zero remaining main-story revisions and compares each result against the corresponding clean control opened through Word. Checks include main-story text with hidden text and field codes excluded, table dimensions and every cell's text, primary header and footer text, and selected bold, italic and underline properties. The table payment period should read 45 days after acceptance or 30 days after rejection. The unrelated 30-day paragraph stays unchanged.

Require exit 0 and a final JSON result of matched with both actions. Exit 2 indicates an invocation or platform refusal. Exit 1 indicates a failed or incomplete run. If Word hangs, prompts for repair or fails to start, record an incomplete check and investigate in the disposable desktop. Never bypass protection or mark a partial run passed. The saved file hashes identify this run only. Word can update package metadata on save.

This check does not establish visual layout parity, arbitrary document fidelity, compatibility with other versions, rendering of unsupported features or legal correctness. Record each supported desktop version separately. The manual inspection in [the Word guide](WORD_REDLINING.md) remains a separate check.

Offline regression command:

```sh
python -m unittest discover -s tests -p test_desktop_word.py -v
```
