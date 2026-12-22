# Verify the displayed English text against the same local game's bitmap font.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources
)
$ErrorActionPreference = 'Stop'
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
        // The white factory title contains "Furnace" and sits ten units
        // above the panel. Only accept the tooltip inside its vertical band.
        int top = rgb == 0xffffff ? Height/2 - 96*scale : 0;
        for (int y = top + scale/2; y + 7*scale < Height; ++y) {
            int row = y * Width;
            for (int x = scale/2; x + (width-1)*scale < Width; ++x) {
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
$receipt = Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json
if ($receipt.menus.status -ne 'passed') { throw 'Incomplete menu interaction run' }
$frames = $receipt.menus.detail.frames
$fontFile = Join-Path $Resources 'assets/minecraft/textures/font/ascii.png'
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $fontFile).Path)
$split = 'Distribute matching input evenly across factory lanes'
$tips = @{
    factory = @{
        energy = @('28000 / 1000000 FE')
        split = @($split)
        shortcut = @($split)
        tab = @('Augments')
        augments = @('Furnace')
        comparator = @('Comparator with Subtraction')
        side = @('Down: Output', 'Left click: next; right click: previous')
    }
    heater = @{
        energy = @('640000 / 1000000 FE')
        receiver = @('Insert a Wireless Heat Receiver to link it.',
                     'Then put the receiver in a furnace fuel slot.')
    }
    generator = @{energy = @('3200 / 80000 FE')}
}
$labels = @{
    factory = @('28000 / 1000000 FE', 'Inventory', 'Settings')
    heater = @('640000 / 1000000 FE', 'Wireless Heat Transmitter')
    generator = @('3200 / 80000 FE', '40 FE/t', 'Iron Furnace')
}
function Read-FoundryFrame([string]$Name, [int]$Scale) {
    $file = Join-Path $Run "$Name.png"
    if ((Get-FileHash -LiteralPath $file).Hash -ne $frames.$Name) { throw "Changed frame $Name" }
    return [FoundryFrame]::new((Resolve-Path -LiteralPath $file).Path, $Scale)
}
$lines = 0
$positive = 0
$captures = 0
try {
    if ($font.Width -ne 128 -or $font.Height -ne 128) { throw 'Expected 8x8 game font' }
    foreach ($scale in 1..3) {
        foreach ($machine in 'factory','generator','heater') {
            $base = Read-FoundryFrame "$machine-$scale-base" $scale
            $captures++
            if ($machine -ne 'heater' -and
                (-not $base.Contains($font, 'Auto In', 0x202020) -or
                 -not $base.Contains($font, 'Auto Out', 0x202020))) {
                throw "Missing I/O button text on $machine at scale $scale"
            }
            foreach ($label in $labels[$machine]) {
                if (-not $base.Contains($font, $label, 0x404040)) { throw "Missing $machine $scale label $label" }
                $positive++
            }
            foreach ($part in $tips[$machine].Keys) {
                $frame = Read-FoundryFrame "$machine-$scale-$part" $scale
                $captures++
                if ($scale -eq 3 -and $machine -eq 'factory' -and $part -in @('tab','augments') -and
                    -not $frame.Contains($font, 'Jump with Space', 0x000000)) {
                    throw "Missing movement tutorial during the $part regression test"
                }
                foreach ($line in $tips[$machine][$part]) {
                    if ($base.Contains($font, $line, 0xffffff)) { throw "Unexpected tooltip $line on $machine $scale base" }
                    if (-not $frame.Contains($font, $line, 0xffffff)) { throw "Missing $machine $scale $part tooltip $line" }
                    $lines++
                }
            }
        }
    }
} finally { $font.Dispose() }
if ($captures -ne 39 -or $positive -ne 24 -or $lines -ne 36) { throw 'Incomplete frame set' }
Write-Output "Verified $captures frames, $positive labels, 12 I/O labels and $lines tooltip lines. Both scale 3 tab hints appeared with the tutorial visible."
