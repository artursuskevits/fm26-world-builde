# Temporarily hides windows titled "Discord Overlay" (SW_HIDE) so they stop covering the editor. Reversible: -show.
param([switch]$show)
Add-Type @"
using System;using System.Text;using System.Runtime.InteropServices;using System.Collections.Generic;
public class HO{public delegate bool CB(IntPtr h,IntPtr l);
[DllImport("user32.dll")]public static extern bool EnumWindows(CB cb,IntPtr l);
[DllImport("user32.dll")]public static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll")]public static extern bool ShowWindow(IntPtr h,int c);
public static int Run(int cmd){int n=0;EnumWindows((h,x)=>{var s=new StringBuilder(80);GetWindowText(h,s,80);if(s.ToString()=="Discord Overlay"){ShowWindow(h,cmd);n++;}return true;},IntPtr.Zero);return n;}}
"@
"affected: " + [HO]::Run($(if($show){5}else{0}))
