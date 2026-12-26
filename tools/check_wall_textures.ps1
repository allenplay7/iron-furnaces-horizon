# Compare the generated wall with the front textures in the tested Foundry archive.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Archive
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ('FoundryWall' -as [type])) {
    $references = @('System.Drawing.Common','System.Drawing.Primitives')
    $references += @(Get-ChildItem -LiteralPath $PSHOME -Filter 'System.Private.Windows*.dll' |
        Select-Object -ExpandProperty FullName)
    Add-Type -ReferencedAssemblies $references -TypeDefinition @"
using System;
using System.Drawing;
public static class FoundryWall {
    // Project the centre of each texel through the test camera. At 70 degrees
    // vertical FOV, a block spans approximately 77 screen pixels at this distance.
    public static double[] Sample(Bitmap image, int column, int row, int frame) {
        double[] result = new double[768];
        double f = 360 / Math.Tan(35 * Math.PI / 180);
        double a = 3 * Math.PI / 180;
        double c = Math.Cos(a), s = Math.Sin(a);
        for (int y=0; y<16; y++) {
            double dy = 203 - row - (y+0.5)/16 - 201.62;
            double depth = 6.65*c + dy*s;
            for (int x=0; x<16; x++) {
                double dx = column - 6.5 + (x+0.5)/16;
                int px = (int)(640 + f*dx/depth);
                int py = (int)(360 - f*(dy*c - 6.65*s)/depth);
                Color colour = frame < 0 ? image.GetPixel(px, py) : image.GetPixel(x,y+frame*16);
                int n = (16*y+x)*3;
                // The crystal model has open space between its two apertures.
                // Transparent source pixels show the background in the capture.
                if (frame >= 0 && colour.A == 0) {
                    result[n] = result[n+1] = result[n+2] = double.NaN;
                    continue;
                }
                result[n] = colour.R;
                result[n+1] = colour.G;
                result[n+2] = colour.B;
            }
        }
        return result;
    }
    // Remove a single brightness factor. Keep the RGB relationship, including
    // differences between the silver, iron and netherite fronts.
    public static double Similarity(double[] observed, double[] source) {
        double dot = 0, norm = 0, target = 0;
        for (int i=0; i<source.Length; ++i) {
            if (double.IsNaN(source[i])) continue;
            dot += observed[i]*source[i];
            norm += observed[i]*observed[i];
            target += source[i]*source[i];
        }
        return norm*target > 0 ? dot/Math.Sqrt(norm*target) : 0;
    }
}
"@
}
$tiers = 'copper','iron','silver','gold','diamond','emerald','crystal','obsidian','netherite','million','allthemodium','vibranium','unobtainium'
$models = @{}
$zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $Archive).Path)
try {
    foreach ($name in ($tiers + @('spooky','xmas'))) {
        foreach ($suffix in @('','_on')) {
            $key = $name + '_furnace_front' + $suffix
            $stream = $zip.GetEntry("assets/ironfurnaces/textures/block/$key.png").Open()
            try {
                $bitmap = [Drawing.Bitmap]::new($stream)
                try {
                    if ($bitmap.Width -ne 16 -or ($bitmap.Height % 16) -ne 0) { throw $key }
                    $models[$key] = [Collections.Generic.List[double[]]]::new()
                    for ($i=0; $i -lt $bitmap.Height/16; $i++) {
                        $models[$key].Add([FoundryWall]::Sample($bitmap,0,0,$i))
                    }
                } finally { $bitmap.Dispose() }
            } finally { $stream.Dispose() }
        }
    }
} finally { $zip.Dispose() }
$errorsFound = @()
foreach ($state in @('cold','hot')) {
    $image = [Drawing.Bitmap]::new((Resolve-Path -LiteralPath (Join-Path $Run "wall-$state.png")).Path)
    try {
        if ($image.Width -ne 1280 -or $image.Height -ne 720) { throw 'Expected the 1280 by 720 wall fixture' }
        for ($row=0; $row -lt 3; $row++) {
            for ($col=0; $col -lt 13; $col++) {
                $sample = [FoundryWall]::Sample($image,$col,$row,-1)
                $expected = @($tiers[$col],'spooky','xmas')[$row] + '_furnace_front'
                if ($state -eq 'hot') { $expected += '_on' }
                $other = 0.0
                $score = 0.0
                $alternative = ''
                foreach ($key in $models.Keys) {
                    foreach ($frame in $models[$key]) {
                        $matchScore = [FoundryWall]::Similarity($sample,$frame)
                        if ($key -eq $expected) { $score = [math]::Max($score,$matchScore) }
                        elseif ($matchScore -gt $other) { $other = $matchScore; $alternative = $key }
                    }
                }
                if ($score -lt 0.98 -or $score -le $other) {
                    $errorsFound += "$state row $row column $col expected $expected, similarity $score, alternative $alternative $other"
                }
                [pscustomobject]@{
                    state=$state; tier=$tiers[$col]; row=$row; expected=$expected
                    similarity=[math]::Round($score,6); alternative=$alternative
                    margin=[math]::Round(($score-$other),6)
                }
            }
        }
    } finally { $image.Dispose() }
}
if ($errorsFound.Count) {
    throw "$($errorsFound.Count) mismatched furnace faces. First mismatch $($errorsFound[0])"
}
