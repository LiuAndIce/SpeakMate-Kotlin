$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $taskRoot 'report\课程设计报告_语伴SpeakMate_第一版.docx'
$target = Join-Path $taskRoot 'artifacts\internal\report.pdf'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$document = $null
try {
    $document = $word.Documents.Open($source, $false, $false)
    foreach ($toc in $document.TablesOfContents) { $toc.Update() }
    $document.Fields.Update() | Out-Null
    foreach ($toc in $document.TablesOfContents) {
        $toc.Range.Font.Name = 'Times New Roman'
        $toc.Range.Font.NameFarEast = '宋体'
        $toc.Range.Font.Size = 14
        $toc.Range.Font.Bold = 0
        $toc.Range.ParagraphFormat.LineSpacingRule = 5
        $toc.Range.ParagraphFormat.LineSpacing = 13.8
        $toc.Range.ParagraphFormat.SpaceBefore = 0
        $toc.Range.ParagraphFormat.SpaceAfter = 0
    }
    foreach ($section in $document.Sections) {
        foreach ($footer in $section.Footers) {
            $footer.Range.Font.Name = 'Times New Roman'
            $footer.Range.Font.Size = 9
        }
    }
    $document.Repaginate()
    foreach ($toc in $document.TablesOfContents) { $toc.UpdatePageNumbers() }
    $document.Save()
    $document.ExportAsFixedFormat($target, 17)
    Write-Output $target
}
finally {
    if ($null -ne $document) { $document.Close($false) }
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
