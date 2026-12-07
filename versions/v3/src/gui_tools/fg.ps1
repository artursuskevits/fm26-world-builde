# Prints the process name that owns the foreground window. GUI automation must only proceed when this is "editor".
Add-Type @"
using System;using System.Runtime.InteropServices;
public class FG{[DllImport("user32.dll")]public static extern IntPtr GetForegroundWindow();[DllImport("user32.dll")]public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);}
"@
$p=0; [FG]::GetWindowThreadProcessId([FG]::GetForegroundWindow(),[ref]$p)|Out-Null
(Get-Process -Id $p -EA SilentlyContinue).ProcessName
