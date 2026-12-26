# Read captures with the local 8x8 game font.
Add-Type -AssemblyName System.Drawing
if (-not ('FoundryFrame' -as [type])) {
    $references = @('System.Drawing.Common','System.Drawing.Primitives')
    $references += @(Get-ChildItem -LiteralPath $PSHOME -Filter 'System.Private.Windows*.dll' |
        Select-Object -ExpandProperty FullName)
    Add-Type -ReferencedAssemblies $references -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public class FoundryFrame {
    private readonly int[] pixels;
    private readonly int scale;
    private const int Width = 1280, Height = 720;
    public FoundryFrame(string path, int size) {
        scale = size;
        using (var bmp = new Bitmap(path)) {
            if (bmp.Width != Width || bmp.Height != Height)
                throw new ArgumentException("Expected a 1280x720 capture");
            var data = bmp.LockBits(new Rectangle(0,0,Width,Height),
                ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            try {
                pixels = new int[Width * Height];
                for (int y = 0; y < Height; ++y)
                    Marshal.Copy(IntPtr.Add(data.Scan0, data.Stride*y), pixels, Width*y, Width);
            } finally { bmp.UnlockBits(data); }
        }
    }

    // Compare both ink and blank pixels. One sample per logical pixel
    // accommodates the final partial column at 1280 / 3.
    public bool Contains(Bitmap font, string text, int rgb) {
        // Only accept white tooltips below the factory title.
        return ContainsInBand(font, text, rgb, rgb == 0xffffff ? Height/2 - 96*scale : 0, Height);
    }

    public bool ContainsInBand(Bitmap font, string text, int rgb, int top, int bottom) {
        return ContainsAt(font, text, rgb, top, bottom, 0, Width - 1);
    }

    // Constrain the starting column so a shorter number cannot match a suffix.
    public bool ContainsAt(Bitmap font, string text, int rgb, int top, int bottom, int left, int right) {
        if (top < 0 || bottom > Height || top >= bottom || left < 0 || right >= Width || left > right)
            throw new ArgumentOutOfRangeException();
        int color = rgb | unchecked((int)0xff000000);
        bool[,] target = new bool[text.Length * 9,8];
        int width = 0;
        foreach (char c in text) {
            if (c == ' ') { width += 4; continue; }
            int advance = 0;
            for (int y = 0; y < 8; ++y)
                for (int x = 0; x < 8; ++x)
                    if (font.GetPixel(c%16*8+x, c/16*8+y).A != 0) {
                        target[width+x,y] = true;
                        advance = Math.Max(advance, x+2);
                    }
            if (advance == 0) throw new ArgumentException("Unsupported character");
            width += advance;
        }
        int first = 0;
        while (first < width && !target[first,0]) ++first;
        if (first == width) throw new ArgumentException("Expected ink on the first row");
        for (int y = top + scale/2; y + 7*scale < bottom; ++y) {
            int row = y * Width;
            for (int x = Math.Max(left, scale/2); x <= right && x + (width-1)*scale < Width; ++x) {
                if (pixels[row+x+first*scale] != color) continue;
                bool match = true;
                for (int j = 0; j < 8 && match; ++j)
                    for (int i = 0; i < width; ++i)
                        if ((pixels[row+x+scale*(i+Width*j)] == color) != target[i,j]) {
                            match = false;
                            break;
                        }
                if (match) return true;
            }
        }
        return false;
    }
}
"@
}
