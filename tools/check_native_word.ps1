# Windows PowerShell 5.1, interactive disposable Windows user, disconnected desktop.
[CmdletBinding()]
param([switch]$OfflineDesktop)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $OfflineDesktop -or $env:OS -ne 'Windows_NT') {
    throw 'Requires Windows and -OfflineDesktop. Read docs/NATIVE_WORD.md first.'
}
if (Get-Process -Name WINWORD -ErrorAction SilentlyContinue) {
    throw 'Close all Word sessions first.'
}
function Read-VisibleText($Range) {
    $mode = $Range.TextRetrievalMode
    $mode.IncludeHiddenText = $false
    $mode.IncludeFieldCodes = $false
    return [string]$Range.Text
}
function Open-Control($Application, $Path, $ReadOnly) {
    $skip = [Type]::Missing
    # ConfirmConversions, ReadOnly, AddToRecentFiles, then omit passwords and converters.
    return $Application.Documents.OpenNoRepairDialog(
        $Path, $false, $ReadOnly, $false, $skip, $skip, $skip, $skip,
        $skip, $skip, $skip, $false, $false, $skip, $true)
}
function Read-Control($Application, $Path, $Days) {
    $doc = Open-Control $Application $Path $true
    try {
        if ($doc.Revisions.Count -ne 0 -or $doc.Tables.Count -ne 1 -or $doc.Sections.Count -ne 1) {
            throw 'Unexpected revisions, table count or sections'
        }
        $table = $doc.Tables.Item(1)
        if ($table.Rows.Count -ne 2 -or $table.Columns.Count -ne 2) { throw 'Table shape changed' }
        $cells = @()
        foreach ($row in 1,2) {
            foreach ($column in 1,2) {
                $cell = $table.Cell($row,$column)
                $range = $cell.Range
                $text = Read-VisibleText $range
                if ($row -eq 2 -and $column -eq 2 -and $text.TrimEnd([char[]]@(13,7)) -cne "$Days days") {
                    throw 'Payment period mismatch'
                }
                $fonts = @()
                for ($i=1; $i -le $range.Characters.Count; $i++) {
                    $font = $range.Characters.Item($i).Font
                    $fonts += ,@($font.Bold,$font.Italic,$font.Underline,$font.Size,$font.Name)
                }
                $cells += [ordered]@{text=$text; fonts=$fonts; width=$cell.Width
                    alignment=$cell.VerticalAlignment; fill=$cell.Shading.BackgroundPatternColor}
            }
        }
        $section = $doc.Sections.Item(1)
        $style = $table.Style
        if ($style -isnot [string]) { $style = $style.NameLocal }
        if (-not $style) { throw "Missing table style" }
        $snapshot = [ordered]@{
            text=(Read-VisibleText $doc.Content)
            header=(Read-VisibleText ($section.Headers.Item(1).Range))
            footer=(Read-VisibleText ($section.Footers.Item(1).Range))
            firstBold=$doc.Content.Characters.Item(1).Font.Bold
            lastUnderline=$doc.Paragraphs.Last.Range.Characters.Item(1).Font.Underline
            tableStyle=[string]$style
            borders=$table.Borders.Enable
            cells=$cells
        }
        return ($snapshot | ConvertTo-Json -Depth 10 -Compress)
    } finally { $doc.Close(0) }
}
function Get-Digest($Path) {
    return (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}

$local = [Environment]::GetFolderPath('LocalApplicationData')
if ($local -notmatch '^[a-zA-Z]:\\' -or [IO.DriveInfo]::new($local.Substring(0,3)).DriveType -ne 'Fixed') {
    throw 'Local profile on fixed storage required'
}
$run = Join-Path $local ('WordCheck-' + [guid]::NewGuid().ToString('N'))
$null = New-Item -Path $run -ItemType Directory
$acl = Get-Acl -LiteralPath $run
$acl.SetAccessRuleProtection($true,$false)
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
    $sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
Set-Acl -LiteralPath $run -AclObject $acl
$folder = Join-Path $run 'controls'
$result = [ordered]@{status='incomplete'; started=[DateTime]::UtcNow.ToString('o')
    os=[Environment]::OSVersion.VersionString; powershell=$PSVersionTable.PSVersion.ToString()
    checks=@(); stage='fixtures'}
$word = $null
$passed = $false
try {
    $generator = Join-Path $PSScriptRoot 'native_word_fixtures.py'
    $json = & python -I -B $generator $folder
    if ($LASTEXITCODE -ne 0) { throw 'Fixture generation failed' }
    $manifest = $json | ConvertFrom-Json
    if ($manifest.status -cne 'fixtures_only' -or $manifest.structural_check -cne 'extra_row_refused_without_output') {
        throw 'Negative control missing'
    }
    $result.fixtures = $manifest
    foreach ($name in 'original','revised','tracked') {
        if ((Get-Digest (Join-Path $folder "$name.docx")) -cne $manifest.files.$name) { throw 'Control changed' }
    }
    $result.stage = 'startup'
    $word = New-Object -ComObject Word.Application
    $word.AutomationSecurity = 3
    $word.Visible = $false
    $word.DisplayAlerts = 0
    if ($word.AutomationSecurity -ne 3 -or $word.Documents.Count -ne 0) { throw 'Unsafe Word session' }
    $result.version = [string]$word.Version
    $result.build = [string]$word.Build
    if (-not $result.version -or -not $result.build) { throw 'Missing Word build' }
    foreach ($action in 'accept','reject') {
        $result.stage = $action
        $baseline = 'original'
        $days = 30
        if ($action -eq 'accept') { $baseline = 'revised'; $days = 45 }
        $expected = Read-Control $word (Join-Path $folder "$baseline.docx") $days
        $path = Join-Path $folder "$action.docx"
        [IO.File]::Copy((Join-Path $folder 'tracked.docx'),$path)
        $doc = Open-Control $word $path $false
        try {
            $count = $doc.Revisions.Count
            if ($doc.ReadOnly -or $count -lt 1) { throw 'Missing editable revisions' }
            $doc.TrackRevisions = $false
            if ($action -eq 'accept') { $doc.AcceptAllRevisions() } else { $doc.RejectAllRevisions() }
            if ($doc.Revisions.Count -ne 0) { throw 'Pending changes remain' }
            $doc.Save()
        } finally { $doc.Close(0) }
        $actual = Read-Control $word $path $days
        if (-not [string]::Equals($expected,$actual,[StringComparison]::Ordinal)) { throw 'Control mismatch' }
        $result.checks += [ordered]@{action=$action; baseline=$baseline; revisions=$count
            reopened='matched'; saved_sha256=(Get-Digest $path)}
    }
    $passed = $true
} finally {
    try {
        if ($null -ne $word) {
            $word.Quit(0)
            $null = [Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
        }
        if (Test-Path -LiteralPath $folder) { Remove-Item -LiteralPath $folder -Recurse -Force }
        if ($passed -and $result.checks.Count -eq 2) {
            $result.status = 'matched'
            $result.stage = 'complete'
        }
    } finally {
        $result.finished = [DateTime]::UtcNow.ToString('o')
        $record = Join-Path $run 'evidence.json'
        [IO.File]::WriteAllText($record, ($result | ConvertTo-Json -Depth 10))
        Write-Host "Private evidence: $record"
    }
}
if ($result.status -ne 'matched') { throw 'Incomplete Word acceptance' }
