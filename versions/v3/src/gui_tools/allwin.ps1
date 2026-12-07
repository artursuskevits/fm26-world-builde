# Lists visible, large top-level windows (owner process, title, rect) in z-order (front first).
Add-Type @"
using System;using System.Text;using System.Runtime.InteropServices;using System.Collections.Generic;
public class AW{public delegate bool CB(IntPtr h,IntPtr l);
[DllImport("user32.dll")]public static extern bool EnumWindows(CB cb,IntPtr l);
[DllImport("user32.dll")]public static extern bool IsWindowVisible(IntPtr h);
[DllImport("user32.dll")]public static extern bool IsIconic(IntPtr h);
[DllImport("user32.dll")]public static extern bool GetWindowRect(IntPtr h,out R r);
[DllImport("user32.dll")]public static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll")]public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
public struct R{public int L,T,Rt,B;}
public static List<string> Get(){var l=new List<string>();EnumWindows((h,x)=>{if(IsWindowVisible(h)&&!IsIconic(h)){R r;GetWindowRect(h,out r);if(r.Rt-r.L>150&&r.B-r.T>150){var s=new StringBuilder(80);GetWindowText(h,s,80);uint p;GetWindowThreadProcessId(h,out p);l.Add(p+"|"+s+"|"+r.L+","+r.T+","+r.Rt+","+r.B);}}return true;},IntPtr.Zero);return l;}}
"@
[AW]::Get() | ForEach-Object { $pp=($_ -split '\|')[0]; "$((Get-Process -Id $pp -EA SilentlyContinue).ProcessName) $_" }
