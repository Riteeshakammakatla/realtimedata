# Uses Microsoft Word (local) to: convert equation lines to Word math, fill the Table of Contents and
# the lists of tables/figures/equations, style them, save, and export a PDF preview.
param([string]$Docx = "$PSScriptRoot\Course_Project_Report.docx")
$Docx = (Resolve-Path $Docx).Path
$Pdf = [IO.Path]::ChangeExtension($Docx, ".pdf")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx)

    # 1. equations -> professional math
    $n = 0
    foreach ($p in @($doc.Paragraphs)) {
        if ($p.Style.NameLocal -eq "Equation") {
            $r = $p.Range
            $null = $r.MoveEnd(1, -1)
            $m = $doc.OMaths.Add($r)
            $m.OMaths.Item(1).BuildUp()
            $n++
        }
    }
    "equations built: $n"

    # 2. style the TOC / list entries like the body text
    foreach ($s in "TOC 1", "TOC 2", "TOC 3", "Table of Figures") {
        try {
            $st = $doc.Styles.Item($s)
            $st.Font.Name = "Book Antiqua"; $st.Font.Size = 12
            $st.ParagraphFormat.SpaceAfter = 4
        } catch { }
    }
    try { $doc.Styles.Item("TOC 1").Font.Bold = $true } catch { }

    # 3. update all fields (twice, page numbers move when lists grow)
    for ($k = 0; $k -lt 2; $k++) {
        $null = $doc.Fields.Update()
        foreach ($t in @($doc.TablesOfContents)) { $t.Update() }
        foreach ($t in @($doc.TablesOfFigures)) { $t.Update() }
    }
    "TOCs: $($doc.TablesOfContents.Count)  lists: $($doc.TablesOfFigures.Count)  pages: $($doc.ComputeStatistics(2))"

    $doc.Save()
    $doc.ExportAsFixedFormat($Pdf, 17)
    "saved $Docx"; "preview $Pdf"
    $doc.Close()
} finally { $word.Quit() }
