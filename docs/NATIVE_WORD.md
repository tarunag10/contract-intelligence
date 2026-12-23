# Native Word acceptance on Windows

**Pending desktop execution.** Linux can verify the controlled OOXML inputs and refusal behaviour. Only a completed interactive Word run supplies evidence for that specific Word version and build.

## Reproduce the controls on Linux

Use Python 3.10 or later with python-docx and lxml installed. From the checkout root run

~~~sh
python -B -m unittest discover -s tests -p '*word*.py'
python -I -B tools/native_word_fixtures.py "$(mktemp -d)/controls"
~~~

The generator requires a new directory. Keep the path if inspecting the results. The manifest on stdout records dependencies, code hashes and the SHA-256 of each fictional DOCX. The controls have fixed ZIP timestamps and a fixed fictional revision date. Compare hashes within the same tool and dependency environment. The only successful generator status is "fixtures_only".

The original contains a £100 fee and a 30-day payment period. The clean control changes these to £250 and 45 days. The comparison must change only paragraph 1 and the fifth paragraph, inside the second row and second column of the table. A separate 30-day period stays untouched. The independent projection checker verifies text, supported formatting and package consistency. Adding a table row must produce the exact structure refusal with no output file. A different exception or partial file fails the gate. The structural case exercises the comparison engine before Word starts.

## Run the desktop gate

Use an isolated, disposable, interactive Windows profile with private local TEMP, TMP and LocalAppData on fixed storage outside synchronised folders. Provision a trusted checkout, Windows PowerShell 5.1, a local Python environment with python-docx and lxml, and an activated desktop copy of Microsoft Word. Finish first-run prompts. Disable add-ins and startup templates. Close all Word sessions. Disconnect networking or deny network access to Word, PowerShell and Python before starting. The switch confirms these prerequisites. The script cannot enforce desktop isolation.

From the checkout root with the intended Python environment active run

~~~powershell
powershell.exe -NoProfile -File .\tools\check_native_word.ps1 -OfflineDesktop
$LASTEXITCODE
~~~

Respect local script-signing policy. The script takes no document arguments and generates fresh controls locally. It uses Word COM directly, without pywin32. The [separate Python desktop harness](WORD_ACCEPTANCE.md) remains available. The PowerShell runner disables automated macros, requests no repair and no recent-file entry, and uses two independent copies of the tracked file. Word must recognise revisions in both copies. The test accepts all in one and rejects all in the other, saves each, closes it and reopens it read-only with no outstanding revisions.

The accepted result must match the revised control. The rejected result must match the original. Comparison uses ordinal equality for main-story visible text, primary header and footer, table structure, every cell's text, width, vertical alignment, shading and character font properties, table style and border enablement, and selected unaffected paragraph formatting. The payment period also has an explicit 45-day or 30-day check.

## Read the evidence

Require exit code zero, no prompts or recovery, and a fresh private evidence.json with status "matched", stage "complete", Word version and build, both reopened checks marked "matched", and the extra-row refusal. The script prints the path under LocalAppData in a unique WordCheck directory restricted to the current user. It records OS, interpreter and package versions, times, code and control hashes, recognised revision counts and saved document hashes. Record the checkout revision separately with the private run log. Do not commit these records. Hashes identify files and do not authenticate a reviewer.

Treat a missing record, error, timeout, prompt or interrupted cleanup as incomplete. On a hang, stop the test in the disposable desktop and discard that profile. Preserve only authorised private evidence. Repeat for every supported build. This does not establish visual pagination, all formatting properties, unrestricted DOCX compatibility or legal correctness. Keep the manual checks in [Word redlining](WORD_REDLINING.md).
