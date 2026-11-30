# Moves/resizes the Editor 26 main window (plain Win32 MoveWindow; no process injection).
param([int]$x=0,[int]$y=0,[int]$w=860,[int]$h=1040)
Add-Type @"
using System;using System.Runtime.InteropServices;
public class MWX{[DllImport("user32.dll")]public static extern bool MoveWindow(IntPtr h,int x,int y,int w,int ht,bool r);}
"@
$p=Get-Process editor
[MWX]::MoveWindow($p.MainWindowHandle,$x,$y,$w,$h,$true)
