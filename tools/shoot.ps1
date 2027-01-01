# Starts Bloodex, clicks through it and saves what the screen shows: shoot.ps1 PROGRAM FOLDER
param([string]$Program, [string]$Out)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class W {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, IntPtr e);
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int t, bool r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
  public struct R { public int L, T, Rt, B; } public struct P { public int X, Y; }
}
'@
[void][W]::SetProcessDPIAware()
New-Item -ItemType Directory -Force $Out | Out-Null
try { Set-DisplayResolution -Width 1600 -Height 1000 -Force } catch { "no resolution change: $_" }
function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($i); $g.CopyFromScreen(0, 0, 0, 0, $i.Size)
  $i.Save("$Out\$name.png"); $g.Dispose(); $i.Dispose()
}
$clock = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process $Program -PassThru -RedirectStandardError "$Out\stderr.txt"
while (-not $p.HasExited -and $p.MainWindowHandle -eq 0 -and $clock.Elapsed.TotalSeconds -lt 30) { Start-Sleep -Milliseconds 50; $p.Refresh() }
"window after $($clock.ElapsedMilliseconds) ms, handle $($p.MainWindowHandle), exited $($p.HasExited)"
if ($p.HasExited) { Get-Content "$Out\stderr.txt"; "exit code $($p.ExitCode)"; exit 1 }
$h = $p.MainWindowHandle
[void][W]::MoveWindow($h, 0, 0, 1300, 900, $true); [void][W]::SetForegroundWindow($h)
$o = New-Object W+P; [void][W]::ClientToScreen($h, [ref]$o)
function Click($x, $y) { [void][W]::SetCursorPos($o.X + $x, $o.Y + $y); Start-Sleep -Milliseconds 150; [W]::mouse_event(2, 0, 0, 0, 0); [W]::mouse_event(4, 0, 0, 0, 0); Start-Sleep 2 }
Start-Sleep 4; Shot 'discover'
Click 92 220; Shot 'desktop'
Click 92 72; Click 256 395; Shot 'project'
Click 305 219; Start-Sleep 12; Shot 'installed'
Click 305 219; Start-Sleep 5; Shot 'opened'
Get-Process | Where-Object Path -like '*\Bloodex\*' | ForEach-Object { "started $($_.Path)"; if ($_.Id -ne $p.Id) { $_.Kill() } }
Click 92 190; Click 92 627; Shot 'library'
Click 92 660; Shot 'settings'
$clock.Restart(); [void]$p.CloseMainWindow(); [void]$p.WaitForExit(20000)
"closed after $($clock.ElapsedMilliseconds) ms, exit code $($p.ExitCode)"
Get-Content "$Out\stderr.txt"
