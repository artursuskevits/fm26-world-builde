# Pin / unpin the Editor 26 window above all others (flag on the editor's own window only). -off to unpin.
param([switch]$off)
Add-Type @"
using System;using System.Runtime.InteropServices;
public class TM{[DllImport("user32.dll")]public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int cx,int cy,uint f);[DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr h);}
"@
$h=(Get-Process editor).MainWindowHandle
$after = if($off){[IntPtr]-2}else{[IntPtr]-1}   # HWND_NOTOPMOST / HWND_TOPMOST
[TM]::SetWindowPos($h,$after,0,0,0,0,0x0001 -bor 0x0002 -bor 0x0040)|Out-Null   # NOSIZE|NOMOVE|SHOWWINDOW
if(-not $off){[TM]::SetForegroundWindow($h)|Out-Null}
