$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$dataDir = Join-Path $root 'reports\dashboard'
$output = Join-Path $dataDir 'QuickCart_Executive_Report.xlsx'
$culture = [Globalization.CultureInfo]::InvariantCulture
$numeric = @('quantity','unit_price','discount','gross_amount','net_sales','list_price','payment_attempt_count','successful_payment_amount','refunded_payment_amount','successful_payment_count','failed_payment_count','delivery_duration_days','delivery_record_count','order_lines','orders','units')
$dateCols = @('order_date','registration_date','latest_payment_date','dispatch_date','delivery_date')
$boolCols = @('active_flag','payment_missing','delivery_missing')

function Import-CsvMatrix([string]$path) {
    $rows = @(Import-Csv -LiteralPath $path)
    if ($rows.Count -eq 0) { throw "No rows in $path" }
    $headers = @($rows[0].PSObject.Properties.Name)
    $matrix = [object[,]]::new($rows.Count + 1, $headers.Count)
    for ($c=0; $c -lt $headers.Count; $c++) { $matrix[0,$c] = $headers[$c] }
    for ($r=0; $r -lt $rows.Count; $r++) {
        for ($c=0; $c -lt $headers.Count; $c++) {
            $h = $headers[$c]; $v = $rows[$r].$h
            if ($null -eq $v -or $v -eq '') { $matrix[($r+1),$c] = $null }
            elseif ($numeric -contains $h) { $matrix[($r+1),$c] = [double]::Parse($v, $culture) }
            elseif ($dateCols -contains $h) { $matrix[($r+1),$c] = [datetime]::Parse($v, $culture) }
            elseif ($boolCols -contains $h) { $matrix[($r+1),$c] = [bool]::Parse($v) }
            else { $matrix[($r+1),$c] = $v }
        }
    }
    return ,@($headers, $matrix, $rows.Count)
}

function Put-Table($sheet, [int]$row, [int]$col, $imported, [string]$name) {
    $headers = $imported[0]; $matrix = $imported[1]; $n = [int]$imported[2]
    $endRow = $row + $n; $endCol = $col + $headers.Count - 1
    $range = $sheet.Range($sheet.Cells.Item($row,$col),$sheet.Cells.Item($endRow,$endCol))
    $range.Value2 = $matrix
    $table = $sheet.ListObjects.Add(1,$range,$null,1)
    $table.Name = $name
    $table.TableStyle = 'TableStyleMedium2'
    $table.ShowAutoFilter = $true
    return @{Table=$table; EndRow=$endRow; EndCol=$endCol; Headers=$headers; StartRow=$row; StartCol=$col}
}

function Write-Grid($sheet, [int]$row, [int]$col, [object[]]$headers, [object[]]$rows, [string]$tableName) {
    $matrix = [object[,]]::new($rows.Count + 1, $headers.Count)
    for ($c=0; $c -lt $headers.Count; $c++) { $matrix[0,$c] = $headers[$c] }
    for ($r=0; $r -lt $rows.Count; $r++) { for ($c=0; $c -lt $headers.Count; $c++) { $matrix[($r+1),$c] = $rows[$r][$c] } }
    $range = $sheet.Range($sheet.Cells.Item($row,$col),$sheet.Cells.Item($row+$rows.Count,$col+$headers.Count-1))
    $range.Value2 = $matrix
    if ($rows.Count -gt 0 -and $tableName) { $t=$sheet.ListObjects.Add(1,$range,$null,1); $t.Name=$tableName; $t.TableStyle='TableStyleMedium2'; return $t }
    return $range
}

function Style-Sheet($sheet, [string]$title, [string]$subtitle, [int]$lastCol) {
    $sheet.Cells.Font.Name = 'Aptos'
    $sheet.Cells.Font.Size = 10
    $sheet.Cells.Interior.Color = 16777215
    $sheet.Application.ActiveWindow.DisplayGridlines = $false
    $sheet.Cells.Item(2,2).Value2 = $title
    $sheet.Cells.Item(2,2).Font.Size = 20
    $sheet.Cells.Item(2,2).Font.Bold = $true
    $sheet.Cells.Item(2,2).Font.Color = 0x19324D
    $sheet.Cells.Item(3,2).Value2 = $subtitle
    $sheet.Cells.Item(3,2).Font.Italic = $true
    $sheet.Cells.Item(3,2).Font.Color = 0x666666
    $sheet.Rows.Item(4).RowHeight = 9
    $sheet.Columns.Item(1).ColumnWidth = 3
    $sheet.Columns.Item(2).ColumnWidth = 27
    $sheet.Tab.Color = 0xA65A18
}

function Put-Section($sheet, [int]$row, [int]$col, [string]$text, [int]$span=5) {
    $range = $sheet.Range($sheet.Cells.Item($row,$col),$sheet.Cells.Item($row,$col+$span-1))
    $range.Merge(); $sheet.Cells.Item($row,$col).Value2=$text
    $range.Interior.Color=0x19324D; $range.Font.Color=16777215; $range.Font.Bold=$true; $range.RowHeight=21
}

function Add-Chart($sheet, $sourceRange, [int]$left, [int]$top, [int]$width, [int]$height, [int]$type, [string]$title) {
    $obj=$sheet.ChartObjects().Add($left,$top,$width,$height); $chart=$obj.Chart
    $chart.SetSourceData($sourceRange); $chart.ChartType=$type; $chart.HasTitle=$true; $chart.ChartTitle.Text=$title
    $chart.HasLegend=($type -eq 5 -or $type -eq -4120)
    try { $chart.Axes(1).HasMajorGridlines=$false; $chart.Axes(2).HasMajorGridlines=$true } catch {}
    return $obj
}

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false; $excel.DisplayAlerts = $false; $excel.ScreenUpdating = $false
$excel.AskToUpdateLinks = $false
$wb = $excel.Workbooks.Add()
try {
    while ($wb.Worksheets.Count -lt 8) { $wb.Worksheets.Add() | Out-Null }
    while ($wb.Worksheets.Count -gt 8) { $wb.Worksheets.Item($wb.Worksheets.Count).Delete() }
    $names = @('Executive Summary','Sales Overview','Product Analysis','Customer Analysis','Payment Analysis','Delivery Analysis','Data Quality','Source Data')
    for ($i=1; $i -le 8; $i++) { $wb.Worksheets.Item($i).Name=$names[$i-1] }
    $summary=$wb.Worksheets.Item('Executive Summary'); $sales=$wb.Worksheets.Item('Sales Overview'); $products=$wb.Worksheets.Item('Product Analysis'); $customers=$wb.Worksheets.Item('Customer Analysis'); $payments=$wb.Worksheets.Item('Payment Analysis'); $delivery=$wb.Worksheets.Item('Delivery Analysis'); $quality=$wb.Worksheets.Item('Data Quality'); $source=$wb.Worksheets.Item('Source Data')

    $lineImport = Import-CsvMatrix (Join-Path $dataDir 'order_line_fact.csv')
    $orderImport = Import-CsvMatrix (Join-Path $dataDir 'order_summary.csv')
    $lineTable=Put-Table $source 6 2 $lineImport 'QuickCartLines'
    $orderCol=$lineTable.EndCol + 3
    $orderTable=Put-Table $source 6 $orderCol $orderImport 'QuickCartOrders'
    Style-Sheet $source 'Source Data' 'Full-refresh accepted sales lines and order-grain statuses' ($orderTable.EndCol)
    $source.Cells.Item(5,2).Value2='QuickCartLines: one row per order_line_id. QuickCartOrders: one row per order_id. Values come from the validated full-refresh CSV exports.'
    $source.Cells.Item(5,2).Font.Italic=$true
    $source.Columns.AutoFit() | Out-Null
    $source.Columns.Item(1).ColumnWidth=3
    $source.Columns.Item($orderCol).ColumnWidth=3
    $source.Columns.Item($lineTable.StartCol + 4).NumberFormat='yyyy-mm-dd'
    $source.Columns.Item($orderCol + 1).NumberFormat='@'
    $source.Activate(); $excel.ActiveWindow.SplitRow=6; $excel.ActiveWindow.FreezePanes=$true

    foreach ($entry in @(@($summary,'QuickCart Executive Report','Full-refresh sales and operational quality'),@($sales,'Sales Overview','Accepted order lines and net sales'),@($products,'Product Analysis','Revenue by category and leading products'),@($customers,'Customer Analysis','Customer sales concentration'),@($payments,'Payment Analysis','Payment status at order grain'),@($delivery,'Delivery Analysis','Delivery status and elapsed days'),@($quality,'Data Quality','Source reconciliation and grain checks'))) {
        Style-Sheet $entry[0] $entry[1] $entry[2] 12
    }

    Put-Section $summary 5 2 'Executive KPIs' 12
    $kpis=@(
      @('Orders','=COUNTA(QuickCartOrders[order_id])','#,##0'),
      @('Order lines','=COUNTA(QuickCartLines[order_line_id])','#,##0'),
      @('Gross sales','=SUM(QuickCartLines[gross_amount])','"$"#,##0.00'),
      @('Discounts','=SUM(QuickCartLines[discount])','"$"#,##0.00'),
      @('Net sales','=SUM(QuickCartLines[net_sales])','"$"#,##0.00'),
      @('Missing payment orders','=COUNTIF(QuickCartOrders[payment_missing],TRUE)','#,##0'),
      @('Missing delivery orders','=COUNTIF(QuickCartOrders[delivery_missing],TRUE)','#,##0'),
      @('Mean delivery duration','=AVERAGE(QuickCartOrders[delivery_duration_days])','0.00 "days"')
    )
    $positions=@(@(6,2),@(6,5),@(6,8),@(6,11),@(10,2),@(10,5),@(10,8),@(10,11))
    for ($i=0; $i -lt $kpis.Count; $i++) {
        $r=$positions[$i][0]; $c=$positions[$i][1]; $sheetRange=$summary.Range($summary.Cells.Item($r,$c),$summary.Cells.Item($r,$c+1)); $sheetRange.Merge(); $summary.Cells.Item($r,$c).Value2=$kpis[$i][0]
        $sheetRange.Interior.Color=0xE8EFF5; $sheetRange.Font.Bold=$true; $sheetRange.Font.Color=0x19324D
        $valRange=$summary.Range($summary.Cells.Item($r+1,$c),$summary.Cells.Item($r+2,$c+1)); $valRange.Merge(); $summary.Cells.Item($r+1,$c).Formula=$kpis[$i][1]; $summary.Cells.Item($r+1,$c).NumberFormat=$kpis[$i][2]
        $valRange.Font.Size=16; $valRange.Font.Bold=$true; $valRange.Font.Color=0x19324D; $valRange.Interior.Color=0xF4F7FA
    }
    Put-Section $summary 15 2 'Reconciliation status' 12
    $summary.Cells.Item(16,2).Value2='Dashboard source report checks'; $summary.Cells.Item(16,3).Formula="=COUNTIF('Data Quality'!I6:I14,""PASS"")"; $summary.Cells.Item(16,4).Value2='of 9 passed'
    $summary.Cells.Item(16,3).NumberFormat='0'
    $summary.Cells.Item(18,2).Value2='Source scope'; $summary.Cells.Item(18,3).Value2='Full-refresh integrated_sales only'
    $summary.Cells.Item(19,2).Value2='Incremental snapshot'; $summary.Cells.Item(19,3).Value2='Not combined; snapshot is cumulative'
    $summary.Range('B18:B19').Font.Bold=$true
    $summary.Cells.Item(22,2).Value2='Sales and discounts sum at order-line grain. Payment and delivery statuses use one row per order.'
    $summary.Cells.Item(22,2).Font.Italic=$true

    $monthly=Import-Csv (Join-Path $dataDir 'monthly_sales.csv')
    $monthRows=@(foreach($x in $monthly){ ,@([datetime]::ParseExact(($x.order_month+'-01'),'yyyy-MM-dd',$culture),[int]$x.order_lines,[int]$x.orders,[double]::Parse($x.gross_sales,$culture),[double]::Parse($x.discounts,$culture),[double]::Parse($x.net_sales,$culture)) })
    $monthTable=Write-Grid $sales 6 2 @('Month','Order lines','Orders','Gross sales','Discounts','Net sales') $monthRows 'MonthlySales'
    $sales.Range('B7:B18').NumberFormat='mmm yyyy'; $sales.Range('E7:G18').NumberFormat='"$"#,##0.00'
    $dailyCsv=Import-Csv (Join-Path $dataDir 'daily_sales.csv')
    $dailyRows=@(foreach($x in $dailyCsv){ ,@([datetime]::ParseExact($x.order_date,'yyyy-MM-dd',$culture),[int]$x.order_lines,[int]$x.orders,[double]::Parse($x.gross_sales,$culture),[double]::Parse($x.discounts,$culture),[double]::Parse($x.net_sales,$culture)) })
    $dailyTable=Write-Grid $sales 24 2 @('Order date','Order lines','Orders','Gross sales','Discounts','Net sales') $dailyRows 'DailySales'
    $sales.Range('B25:B'+(24+$dailyRows.Count)).NumberFormat='mmm d, yyyy'; $sales.Range('E25:G'+(24+$dailyRows.Count)).NumberFormat='"$"#,##0.00'
    Add-Chart $sales ($sales.Range('B6:B18').Resize(13,1).Offset(0,0)) 560 115 520 260 4 'Monthly net sales' | Out-Null
    $chart=$sales.ChartObjects().Item(1).Chart; $chart.SetSourceData($sales.Range('B6:B18,F6:F18'))
    Add-Chart $sales $sales.Range('B24:B'+(24+$dailyRows.Count)+',G24:G'+(24+$dailyRows.Count)) 560 395 520 260 4 'Daily net sales' | Out-Null
    $sales.Columns.AutoFit() | Out-Null; $sales.Columns.Item(1).ColumnWidth=3

    $catCsv=Import-Csv (Join-Path $dataDir 'category_revenue.csv'); $catRows=@(foreach($x in $catCsv){ ,@($x.category,[int]$x.order_lines,[double]::Parse($x.net_sales,$culture)) })
    Write-Grid $products 6 2 @('Category','Order lines','Net sales') $catRows 'CategoryRevenue' | Out-Null
    $prodCsv=Import-Csv (Join-Path $dataDir 'top_products.csv'); $prodRows=@(foreach($x in $prodCsv){ ,@($x.product_id,$x.product_name,[int]$x.order_lines,[double]::Parse($x.units,$culture),[double]::Parse($x.net_sales,$culture)) })
    Write-Grid $products 17 2 @('Product ID','Product','Order lines','Units','Net sales') $prodRows 'TopProducts' | Out-Null
    $products.Range('F18:F27').NumberFormat='"$"#,##0.00'; Add-Chart $products $products.Range('B6:B13,D6:D13') 500 110 560 280 51 'Net sales by category' | Out-Null
    Add-Chart $products $products.Range('C17:C27,F17:F27') 500 405 560 280 51 'Top 10 products by net sales' | Out-Null
    $products.Columns.AutoFit() | Out-Null; $products.Columns.Item(1).ColumnWidth=3

    $custCsv=Import-Csv (Join-Path $dataDir 'top_customers.csv'); $custRows=@(foreach($x in $custCsv){ ,@($x.customer_id,$x.customer_name,[int]$x.orders,[int]$x.order_lines,[double]::Parse($x.net_sales,$culture)) })
    Write-Grid $customers 6 2 @('Customer ID','Customer','Orders','Order lines','Net sales') $custRows 'TopCustomers' | Out-Null
    $customers.Range('F7:F16').NumberFormat='"$"#,##0.00'; Add-Chart $customers $customers.Range('C6:C16,F6:F16') 500 115 580 360 51 'Top 10 customers by net sales' | Out-Null
    $customers.Columns.AutoFit() | Out-Null; $customers.Columns.Item(1).ColumnWidth=3

    $payCsv=Import-Csv (Join-Path $dataDir 'payment_status.csv'); $payRows=@(foreach($x in $payCsv){ ,@($x.payment_status,[int]$x.orders) })
    Write-Grid $payments 6 2 @('Payment status','Orders') $payRows 'PaymentStatus' | Out-Null
    Add-Chart $payments $payments.Range('B6:C10') 500 115 560 360 5 'Orders by payment status' | Out-Null
    $payments.Cells.Item(14,2).Value2='Status counts are order-grain. Payment amounts are not summed across order lines.'
    $payments.Cells.Item(14,2).Font.Italic=$true; $payments.Columns.AutoFit() | Out-Null; $payments.Columns.Item(1).ColumnWidth=3

    $delCsv=Import-Csv (Join-Path $dataDir 'delivery_status.csv'); $delRows=@(foreach($x in $delCsv){ ,@($x.delivery_status,[int]$x.orders) })
    Write-Grid $delivery 6 2 @('Delivery status','Orders') $delRows 'DeliveryStatus' | Out-Null
    Add-Chart $delivery $delivery.Range('B6:C11') 500 110 560 320 51 'Orders by delivery status' | Out-Null
    $delivery.Cells.Item(14,2).Value2='Mean duration (days)'; $delivery.Cells.Item(14,3).Formula='=AVERAGE(QuickCartOrders[delivery_duration_days])'; $delivery.Cells.Item(14,3).NumberFormat='0.00'
    $delivery.Cells.Item(16,2).Value2='Duration is calculated from the selected delivery and dispatch dates per order.'
    $delivery.Cells.Item(16,2).Font.Italic=$true; $delivery.Columns.AutoFit() | Out-Null; $delivery.Columns.Item(1).ColumnWidth=3

    $validation=Import-Csv (Join-Path $dataDir 'dashboard_validation.csv')
    $checks=@(foreach($v in $validation){ ,@($v.check,[double]::Parse($v.expected,$culture),[double]::Parse($v.actual,$culture),$v.status) })
    Write-Grid $quality 5 2 @('Check','Expected','Actual','Source status') $checks 'DashboardChecks' | Out-Null
    $quality.Range('H5').Value2='Workbook actual'; $quality.Range('I5').Value2='Workbook status'
    $quality.Range('H5:I5').Font.Bold=$true; $quality.Range('H5:I5').Interior.Color=0xDCE6F1
    $actualFormulas=@('=COUNTA(QuickCartLines[order_line_id])','=COUNTA(UNIQUE(QuickCartLines[order_line_id]))','=SUM(QuickCartLines[gross_amount])','=SUM(QuickCartLines[discount])','=SUM(QuickCartLines[net_sales])','=COUNTIF(QuickCartOrders[payment_missing],TRUE)','=COUNTIF(QuickCartOrders[delivery_missing],TRUE)')
    for($i=0;$i -lt $actualFormulas.Count;$i++){
        $r=$i+6; $quality.Cells.Item($r,8).Formula=$actualFormulas[$i]
        if($i -in 2,3,4){ $quality.Cells.Item($r,9).Formula="=IF(ROUND(H${r}-C${r},2)=0,""PASS"",""FAIL"")" }
        else { $quality.Cells.Item($r,9).Formula="=IF(H${r}=C${r},""PASS"",""FAIL"")" }
    }
    $quality.Cells.Item(13,8).Value2=[double]::Parse($validation[7].actual,$culture); $quality.Cells.Item(13,9).Formula='=IF(H13=C13,"PASS","FAIL")'
    $quality.Cells.Item(14,8).Value2=[double]::Parse($validation[8].actual,$culture); $quality.Cells.Item(14,9).Formula='=IF(H14=C14,"PASS","FAIL")'
    $quality.Range('H8:H10').NumberFormat='"$"#,##0.00'; $quality.Range('C8:C10').NumberFormat='"$"#,##0.00'
    $quality.Range('B17').Value2='Order-line financials use QuickCartLines. Status and duration use QuickCartOrders. Unmatched record totals use the validated source report.'
    $quality.Range('B17').Font.Italic=$true; $quality.Columns.AutoFit() | Out-Null; $quality.Columns.Item(1).ColumnWidth=3

    $excel.Calculation = -4105
    $excel.CalculateFullRebuild()
    $summary.Activate(); $summary.Range('A1').Select()
    $wb.SaveAs($output,51)
    $wb.Close($true)
    $wb=$excel.Workbooks.Open($output,0,$true)
    $excel.CalculateFullRebuild()
    $assertions=[ordered]@{
      SheetCount=$wb.Worksheets.Count
      OrderLineCount=$wb.Worksheets.Item('Data Quality').Range('H6').Value2
      UniqueOrderLines=$wb.Worksheets.Item('Data Quality').Range('H7').Value2
      GrossSales=$wb.Worksheets.Item('Data Quality').Range('H8').Value2
      Discounts=$wb.Worksheets.Item('Data Quality').Range('H9').Value2
      NetSales=$wb.Worksheets.Item('Data Quality').Range('H10').Value2
      CheckStatuses=@(for($r=6;$r -le 14;$r++){ [string]$wb.Worksheets.Item('Data Quality').Cells.Item($r,9).Text })
      ChartCount=0
    }
    foreach($name in $names){ $assertions.ChartCount += $wb.Worksheets.Item($name).ChartObjects().Count }
    $expected=@{OrderLineCount=[double]::Parse($validation[0].expected,$culture);UniqueOrderLines=[double]::Parse($validation[1].expected,$culture);GrossSales=[double]::Parse($validation[2].expected,$culture);Discounts=[double]::Parse($validation[3].expected,$culture);NetSales=[double]::Parse($validation[4].expected,$culture)}
    foreach($key in $expected.Keys){ if([math]::Abs([double]$assertions[$key]-$expected[$key]) -gt 0.01){ throw "Workbook validation failed for ${key}: $($assertions[$key])" } }
    if($assertions.SheetCount -ne 8 -or $assertions.ChartCount -lt 6){ throw "Workbook sheet/chart validation failed: $($assertions | ConvertTo-Json -Compress)" }
    if(@($assertions.CheckStatuses | Where-Object { $_ -ne 'PASS' }).Count -gt 0){ throw "Workbook contains a failed reconciliation: $($assertions | ConvertTo-Json -Compress)" }
    $assertions | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $dataDir 'excel_validation.json') -Encoding utf8
    $wb.Close($false)
    Write-Output ($assertions | ConvertTo-Json -Depth 5)
}
finally {
    if($wb){ try{$wb.Close($false)}catch{} }
    $excel.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}
