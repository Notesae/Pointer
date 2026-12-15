$ErrorActionPreference='Stop'
try {
 $k=[Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors')
 try {$scheme=$k.GetValue('');$hand=[Environment]::ExpandEnvironmentVariables([string]$k.GetValue('Hand'))} finally {$k.Dispose()}
 Write-Host "Scheme: $scheme"
 Write-Host "Active Hand: $hand"
 if([string]::IsNullOrWhiteSpace($hand) -or -not (Test-Path -LiteralPath $hand)){throw 'Active Hand path is empty or missing.'}
 $hash=(Get-FileHash -LiteralPath $hand -Algorithm SHA256).Hash
 Write-Host "SHA256: $hash"
 # 接受 4.7 的静态和动态链接光标，覆盖全部导出尺寸。
 $known=@('D728CE3DF7559E905F07BCFBD41CCAE58E60372824D254E0523FC563FAA65EE8','2A69347595DD6960B0A1FD00F57E9B523274337F3B5583E24E073ACA6A8B6A54','4C1E0C2F172FCCABF15BF8503742E66F2654D11CBC55DE6BB06EA0C61567919D','CBB07224A68D263F82B3CE4AFFF63473E946C0FBA0A3B83A017EBA49B3C0A499','7CBFA156C9B8DE2E53A47A49508E8FC731E7FABF77233AA4F03675E95CEAA46C','E08D2F906EC12B38D62D4B7DCACDC1CB58F9A6B29E40986FFFE993A8BCE9A9A4','9EA530D8B47CD0F6C374AC2237DB302BCDEFE7CAFF4FA3EA57D8A0F2F6EB88B9','63CFA098FDE24385B12C54AC6FE4879C05AEEB6FEADCED887D02CC5C470490FC')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.7 Violet ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
