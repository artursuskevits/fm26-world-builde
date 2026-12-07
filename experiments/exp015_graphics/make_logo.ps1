# Square PNG with a transparent background from an emblem on white (decoded by Windows imaging, webp included).
# Usage: powershell -File make_logo.ps1 -Source emblem.webp -Target tapa.png
param([string]$Source, [string]$Target, [int]$Size = 400)
Add-Type -AssemblyName PresentationCore, WindowsBase, System.Drawing

$stream = [IO.File]::OpenRead($Source)
$frame = [Windows.Media.Imaging.BitmapDecoder]::Create($stream, 'None', 'OnLoad').Frames[0]
$stream.Close()
$bgra = New-Object Windows.Media.Imaging.FormatConvertedBitmap($frame, [Windows.Media.PixelFormats]::Bgra32, $null, 0)
$w = $bgra.PixelWidth; $h = $bgra.PixelHeight
$px = New-Object byte[] ($w * $h * 4)
$bgra.CopyPixels($px, $w * 4, 0)

Add-Type -ReferencedAssemblies System.Drawing @'
using System; using System.Collections.Generic; using System.Drawing; using System.Drawing.Drawing2D; using System.Drawing.Imaging;
public static class Emblem {
  public static void Save(byte[] p, int w, int h, int size, string target) {
    // flood the near-white background from the border; the dark outer rim stops it
    var seen = new bool[w * h]; var todo = new Stack<int>();
    Action<int> push = i => { if (!seen[i] && p[i*4] > 200 && p[i*4+1] > 200 && p[i*4+2] > 200) { seen[i] = true; todo.Push(i); } };
    for (int x = 0; x < w; x++) { push(x); push((h-1)*w + x); }
    for (int y = 0; y < h; y++) { push(y*w); push(y*w + w - 1); }
    while (todo.Count > 0) { int i = todo.Pop(), x = i % w, y = i / w;
      if (x > 0) push(i-1); if (x < w-1) push(i+1); if (y > 0) push(i-w); if (y < h-1) push(i+w); }
    // trim two pixels of light fringe around the rim
    for (int pass = 0; pass < 2; pass++) { var edge = new List<int>();
      for (int i = 0; i < w*h; i++) { if (seen[i]) continue; int x = i % w, y = i / w;
        if (((x > 0 && seen[i-1]) || (x < w-1 && seen[i+1]) || (y > 0 && seen[i-w]) || (y < h-1 && seen[i+w])) && p[i*4+1] > 90) edge.Add(i); }
      foreach (int i in edge) seen[i] = true; }
    int l = w, t = h, r = 0, b = 0;
    for (int i = 0; i < w*h; i++) { if (seen[i]) { p[i*4+3] = 0; continue; } int x = i % w, y = i / w;
      l = Math.Min(l, x); r = Math.Max(r, x); t = Math.Min(t, y); b = Math.Max(b, y); }
    using (var src = new Bitmap(w, h, PixelFormat.Format32bppArgb)) {
      var data = src.LockBits(new Rectangle(0,0,w,h), ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
      System.Runtime.InteropServices.Marshal.Copy(p, 0, data.Scan0, p.Length); src.UnlockBits(data);
      int cw = r - l + 1, ch = b - t + 1; double k = (size - 8.0) / Math.Max(cw, ch);
      using (var dst = new Bitmap(size, size, PixelFormat.Format32bppArgb)) using (var g = Graphics.FromImage(dst)) {
        g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.PixelOffsetMode = PixelOffsetMode.HighQuality;
        g.DrawImage(src, new RectangleF((float)((size - cw*k)/2), (float)((size - ch*k)/2), (float)(cw*k), (float)(ch*k)),
                    new RectangleF(l, t, cw, ch), GraphicsUnit.Pixel);
        dst.Save(target, ImageFormat.Png); } } } }
'@
[Emblem]::Save($px, $w, $h, $Size, $Target)
"saved $Target from ${w}x$h"
