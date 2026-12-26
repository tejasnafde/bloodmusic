<#
Starts the player, measures it while idle, searches for a song by typing, picks it, and quits.
No account is used. YouTube often refuses the sound to a cloud computer, so playing is not checked:
the pictures show what happened.
#>
param(
    [Parameter(Mandatory)] [string]$Exe,
    [int]$Seconds = 60,
    [string]$Pictures = ''
)
$ErrorActionPreference = 'Stop'

Add-Type @'
using System;
using System.Runtime.InteropServices;
public struct Rect { public int Left, Top, Right, Bottom; }
public static class Win {
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out Rect rect);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindow(string cls, string title);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern uint GetGuiResources(IntPtr process, uint kind);
}
'@

$app = Start-Process $Exe -PassThru
$null = $app.Handle
Start-Sleep 8
if ($app.HasExited) { throw "The player stopped by itself with code $($app.ExitCode)" }
$window = [Win]::FindWindow('Bloodmusic', 'Bloodmusic')
if ($window -eq [IntPtr]::Zero) { throw 'The window was not created' }

function Send($message, $w = 0, $l = 0) { $null = [Win]::PostMessage($window, $message, [IntPtr]$w, [IntPtr]$l) }

function Measure-App {
    $app.Refresh()
    [pscustomobject]@{
        PrivateMB = [math]::Round($app.PrivateMemorySize64 / 1MB, 1)
        CpuMs     = $app.TotalProcessorTime.TotalMilliseconds
        Handles   = $app.HandleCount
        Gdi       = [Win]::GetGuiResources($app.Handle, 0)
        User      = [Win]::GetGuiResources($app.Handle, 1)
    }
}

function Save-Picture($name) {
    if (-not $Pictures) { return }
    try {
        Add-Type -AssemblyName System.Drawing
        $r = New-Object Rect
        $null = [Win]::GetWindowRect($window, [ref]$r)
        $image = New-Object System.Drawing.Bitmap ($r.Right - $r.Left), ($r.Bottom - $r.Top)
        [System.Drawing.Graphics]::FromImage($image).CopyFromScreen($r.Left, $r.Top, 0, 0, $image.Size)
        $image.Save((Join-Path (Get-Location) "$Pictures\$name.png"))
    } catch { Write-Warning "No picture: $_" }
}

$before = Measure-App
Start-Sleep $Seconds
$idle = Measure-App
$cpuPercent = ($idle.CpuMs - $before.CpuMs) / ($Seconds * 10)
Write-Host ('smoke: idle {0} MB private, {1:N3}% of one core' -f $idle.PrivateMB, $cpuPercent)

if ([Win]::IsWindowVisible($window)) { throw 'The window should start hidden' }
# A click on the tray icon.
Send 0x8001 0 0x0202
Start-Sleep 2
if (-not [Win]::IsWindowVisible($window)) { throw 'The tray icon did not open the window' }
Save-Picture 'empty'
foreach ($c in 'daft punk'.ToCharArray()) { Send 0x0102 ([int]$c) }
Start-Sleep 6
Save-Picture 'search'
# Enter picks the first song.
Send 0x0102 13
Start-Sleep 10
Save-Picture 'queue'
$settled = Measure-App
Start-Sleep 10
$used = Measure-App
$usedPercent = ($used.CpuMs - $settled.CpuMs) / 100
Write-Host ('smoke: {0:N3}% of one core once the search is over' -f $usedPercent)
Write-Host "smoke: after a search and a song $($used.PrivateMB) MB private"
$before, $idle, $used | Format-Table | Out-String | Write-Host

Send 0x0010
Start-Sleep 1
if ([Win]::IsWindowVisible($window)) { throw 'The window did not close' }
Send 0x0010
if (-not $app.WaitForExit(20000)) { $app.Kill(); throw 'smoke: the player did not quit' }
if ($app.ExitCode -ne 0) { throw "The player quit with code $($app.ExitCode)" }
if ($idle.PrivateMB -gt 25) { throw "Idle memory is $($idle.PrivateMB) MB; the limit is 25" }
if ($cpuPercent -gt 0.5) { throw 'Idle CPU is above 0.5% of one core' }
if ($usedPercent -gt 0.5) { throw 'The player stays busy after a search' }
if ($used.Gdi - $before.Gdi -gt 4) { throw 'The player leaks GDI objects' }
Write-Host 'smoke: ok'
