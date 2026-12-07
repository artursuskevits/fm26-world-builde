# Window helper: list / restore / move top-level windows of a process (plain Win32, no injection).
param([string]$proc="fm",[string]$action="list",[int]$x=0,[int]$y=0,[int]$w=1280,[int]$ht=800)
Add-Type @"
using System;using System.Text;using System.Runtime.InteropServices;using System.Collections.Generic;
public class WC{public delegate bool CB(IntPtr h,IntPtr l);
[DllImport("user32.dll")]public static extern bool EnumWindows(CB cb,IntPtr l);
[DllImport("user32.dll")]public static extern bool IsWindowVisible(IntPtr h);
[DllImport("user32.dll")]public static extern bool IsIconic(IntPtr h);
[DllImport("user32.dll")]public static extern bool GetWindowRect(IntPtr h,out R r);
[DllImport("user32.dll")]public static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll")]public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
[DllImport("user32.dll")]public static extern bool ShowWindow(IntPtr h,int c);
[DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")]public static extern bool MoveWindow(IntPtr h,int x,int y,int w,int ht,bool r);
public struct R{public int L,T,Rt,B;}
public static List<IntPtr> ForPid(uint pid){var l=new List<IntPtr>();EnumWindows((h,x)=>{uint p;GetWindowThreadProcessId(h,out p);if(p==pid){var s=new StringBuilder(100);GetWindowText(h,s,100);if(s.Length>0)l.Add(h);}return true;},IntPtr.Zero);return l;}
}
"@
foreach($p in Get-Process $proc -EA SilentlyContinue){
 foreach($h in [WC]::ForPid($p.Id)){
  $r=New-Object WC+R; [WC]::GetWindowRect($h,[ref]$r)|Out-Null
  $s=New-Object Text.StringBuilder 100; [WC]::GetWindowText($h,$s,100)|Out-Null
  if($action -eq "list"){ "$($p.Id) [$s] vis=$([WC]::IsWindowVisible($h)) min=$([WC]::IsIconic($h)) rect=$($r.L),$($r.T),$($r.Rt),$($r.B)" }
  if($action -eq "min"){ [WC]::ShowWindow($h,6)|Out-Null }
  if($action -eq "front"){ [WC]::SetForegroundWindow($h)|Out-Null }
  if($action -eq "show"){ [WC]::ShowWindow($h,9)|Out-Null; [WC]::MoveWindow($h,$x,$y,$w,$ht,$true)|Out-Null }
 }
}
