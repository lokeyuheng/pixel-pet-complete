$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /platform:x64 /target:winexe '/out:Desktop Pet.exe' '/win32icon:source\pet.ico' /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll /r:Microsoft.Web.WebView2.Core.dll /r:Microsoft.Web.WebView2.WinForms.dll '.\source\DesktopPet.cs'
    if ($LASTEXITCODE -ne 0) { throw 'Desktop Pet build failed.' }
} finally { Pop-Location }
