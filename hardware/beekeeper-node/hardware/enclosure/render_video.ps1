# Renders the cinematic in 60-frame chunks (fresh Blender each time, so a GPU hiccup never loses work),
# retries a chunk that crashes, then joins the PNG frames into renders\HiveNode1_cinematic.mp4.
$blender = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
Set-Location $PSScriptRoot
$end = 780
for ($s = 1; $s -le $end; $s += 60) {
    $e = [Math]::Min($s + 59, $end)
    for ($try = 1; $try -le 3; $try++) {
        & $blender -b -P animate.py -- frames $s $e *> "renders\log_$s.txt"
        $have = @(Get-ChildItem renders\frames -Filter "f_*.png" | Where-Object {
            $n = [int]($_.BaseName.Substring(2)); $n -ge $s -and $n -le $e -and $_.Length -gt 0 }).Count
        Write-Output "frames $s-$e : $have / $($e - $s + 1) (try $try)"
        if ($have -eq ($e - $s + 1)) { break }
    }
}
& $blender -b -P animate.py -- encode *> "renders\log_encode.txt"
Get-Item renders\HiveNode1_cinematic.mp4 | Select-Object Name, Length, LastWriteTime
