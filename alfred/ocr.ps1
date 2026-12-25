# Szovegfelismeres kepbol vagy szkennelt PDF-bol a Windows beepitett felismerojevel, a gepen. (ASCII: a regi PowerShell BOM nelkul is jol olvassa.)
# Kimenet soronkent, tabulatorral: OLDAL n | SZO n x y szelesseg magassag szoveg | NYELV kod | HIBA ok
param([Parameter(Mandatory = $true)][string]$Ut, [int]$Oldalak = 10)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$sz = [Globalization.CultureInfo]::InvariantCulture
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $asTask = [WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
    $opMod = $asTask | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
    $actMod = $asTask | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' } | Select-Object -First 1
    function Kivar($op, [Type]$t) { $f = $opMod.MakeGenericMethod($t).Invoke($null, @($op)); $null = $f.Wait(-1); $f.Result }
    function KivarSemmi($op) { $f = $actMod.Invoke($null, @($op)); $null = $f.Wait(-1) }
    $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
    $null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
    $null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
    $null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
    $null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
    $null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
    $motor = $null
    try { $motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language 'hu')) } catch { }
    if (-not $motor) { $motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
    if (-not $motor) {
        $ny = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | Select-Object -First 1
        if ($ny) { $motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($ny) }
    }
    if (-not $motor) { "HIBA`tnyelv"; exit 0 }
    "NYELV`t" + $motor.RecognizerLanguage.LanguageTag
    $legnagyobb = [double][Windows.Media.Ocr.OcrEngine]::MaxImageDimension

    function Kep($folyam, [int]$oldal) {
        $d = Kivar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($folyam)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $w = [double]$d.OrientedPixelWidth; $h = [double]$d.OrientedPixelHeight
        # a tul kicsi kepet nagyitjuk, a tul nagyot kicsinyitjuk
        $a = 1.0
        if ([Math]::Max($w, $h) -lt 1600) { $a = 2.0 }
        if ([Math]::Max($w, $h) * $a -gt $legnagyobb) { $a = $legnagyobb / [Math]::Max($w, $h) }
        $t = New-Object Windows.Graphics.Imaging.BitmapTransform
        $t.ScaledWidth = [uint32][Math]::Floor($d.PixelWidth * $a); $t.ScaledHeight = [uint32][Math]::Floor($d.PixelHeight * $a)
        $t.InterpolationMode = [Windows.Graphics.Imaging.BitmapInterpolationMode]::Fant
        $kep = Kivar ($d.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied, $t,
                [Windows.Graphics.Imaging.ExifOrientationMode]::RespectExifOrientation, [Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $e = Kivar ($motor.RecognizeAsync($kep)) ([Windows.Media.Ocr.OcrResult])
        "OLDAL`t$oldal"
        # a ferden fotozott lapot a szogevel visszaforgatjuk
        $fok = 0.0; if ($null -ne $e.TextAngle) { $fok = [double]$e.TextAngle }
        $c = [Math]::Cos(-$fok * [Math]::PI / 180); $s = [Math]::Sin(-$fok * [Math]::PI / 180)
        foreach ($sor in $e.Lines) {
            foreach ($szo in $sor.Words) {
                $r = $szo.BoundingRect; $x = $r.X; $y = $r.Y + $r.Height / 2
                $x2 = $x * $c - $y * $s; $y2 = $x * $s + $y * $c - $r.Height / 2
                [string]::Format($sz, "SZO`t{0}`t{1:0.0}`t{2:0.0}`t{3:0.0}`t{4:0.0}`t{5}", $oldal, $x2, $y2, $r.Width, $r.Height, ($szo.Text -replace "\s", ''))
            }
        }
        $kep.Dispose()
    }

    $fajl = Kivar ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path -LiteralPath $Ut).ProviderPath)) ([Windows.Storage.StorageFile])
    if ([IO.Path]::GetExtension($Ut).ToLowerInvariant() -eq '.pdf') {
        $pdf = Kivar ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($fajl)) ([Windows.Data.Pdf.PdfDocument])
        for ($i = 0; $i -lt [Math]::Min([int]$pdf.PageCount, $Oldalak); $i++) {
            $lap = $pdf.GetPage([uint32]$i)
            $be = New-Object Windows.Data.Pdf.PdfPageRenderOptions
            $be.DestinationWidth = [uint32][Math]::Min(3000, $lap.Size.Width * 2.6)
            $m = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
            KivarSemmi ($lap.RenderToStreamAsync($m, $be))
            Kep $m ($i + 1)
            $lap.Dispose(); $m.Dispose()
        }
    } else {
        $m = Kivar ($fajl.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        Kep $m 1
        $m.Dispose()
    }
} catch {
    "HIBA`t" + ($_.Exception.Message -replace "\s+", ' ')
}
