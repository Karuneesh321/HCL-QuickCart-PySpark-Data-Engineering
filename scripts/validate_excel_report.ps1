$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$bookPath = Join-Path $root 'reports\dashboard\QuickCart_Executive_Report.xlsx'
$validationPath = Join-Path $root 'reports\dashboard\dashboard_validation.csv'
$validation = @(Import-Csv -LiteralPath $validationPath)
$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false; $excel.DisplayAlerts = $false; $excel.AskToUpdateLinks = $false
$wb = $null
try {
    $wb = $excel.Workbooks.Open($bookPath,0,$true)
    $quality = $wb.Worksheets.Item('Data Quality')
    $sourceSheet = $wb.Worksheets.Item('Source Data')
    $sourceLine = $sourceSheet.ListObjects.Item('QuickCartLines')
    $csvFirst = Import-Csv -LiteralPath (Join-Path $root 'reports\dashboard\order_line_fact.csv') | Select-Object -First 1
    $idCol = 2 + $sourceLine.ListColumns.Item('order_line_id').Index - 1
    $firstSourceLineId = [string]$sourceSheet.Cells.Item(7,$idCol).Value2
    if($firstSourceLineId -ne [string]$csvFirst.order_line_id){ throw 'Source Data first order_line_id differs from the Power BI-ready CSV.' }
    $checks = @()
    for($i=0;$i -lt 9;$i++) {
        $r=$i+6
        $checks += [ordered]@{name=[string]$quality.Cells.Item($r,2).Text; expected=[double]::Parse($validation[$i].expected,[Globalization.CultureInfo]::InvariantCulture); actual=[double]$quality.Cells.Item($r,8).Value2; status=[string]$quality.Cells.Item($r,9).Text; formula=[string]$quality.Cells.Item($r,8).Formula}
    }
    $metrics=[ordered]@{orders=[double]$wb.Worksheets.Item('Executive Summary').Range('B7').Value2; order_lines=[double]$quality.Range('H6').Value2; gross_sales=[double]$quality.Range('H8').Value2; discounts=[double]$quality.Range('H9').Value2; net_sales=[double]$quality.Range('H10').Value2}
    $charts=@()
    foreach($ws in $wb.Worksheets){ for($i=1;$i -le $ws.ChartObjects().Count;$i++){ $chart=$ws.ChartObjects().Item($i).Chart; $series=@(); for($j=1;$j -le $chart.SeriesCollection().Count;$j++){ $series += [string]$chart.SeriesCollection().Item($j).Formula }; $charts += [ordered]@{sheet=$ws.Name; title=[string]$chart.ChartTitle.Text; series=$series} } }
    if($wb.Worksheets.Count -ne 8){ throw 'Workbook sheet count is not 8.' }
    if($charts.Count -lt 6){ throw 'Expected at least six native Excel charts.' }
    if(@($checks | Where-Object {$_.status -ne 'PASS'}).Count -gt 0){ throw 'At least one workbook reconciliation failed.' }
    foreach($check in $checks){ if([math]::Abs($check.actual-$check.expected) -gt 0.01){ throw "Reconciliation mismatch: $($check.name)" } }
    $result=[ordered]@{status='PASS'; sheets=@(for($i=1;$i -le $wb.Worksheets.Count;$i++){[string]$wb.Worksheets.Item($i).Name}); metrics=$metrics; check_count=$checks.Count; checks=$checks; chart_count=$charts.Count; charts=$charts; source_first_order_line_id=$firstSourceLineId; source_matches_csv=$true; reopened_in_excel=$true}
    $result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path (Split-Path $bookPath) 'excel_validation.json') -Encoding utf8
    Write-Output ($result | ConvertTo-Json -Depth 5)
}
finally {
    if($wb){$wb.Close($false)}
    $excel.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}
