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
 $known=@('ACFD40FEC71D228961E51310E03221923781FC80518150C010E1B3C8DBD1D88B','0D160BB0F1D439FE90B508232BB91259234F3A16CDDBB9E33C51A0C74181FD15','B54892FFA7D0114F4BA9AF7B02146F2058EBC051D074532600C6F85DFECBCEB0','72D49ED3E79469DE1D3334597B29C034857B37610B4AF751B3DC757D9A80B2F9','82AEF3536ED4CC37EAC609A50E204FF30E5E9B06BBB2F7B9A3A477ED2834B82D','E17B82D087BD690350C338D896FF3060C6A5DC85F82EA034302A8864536C064A','A9EAABA422C3BBA8EF9076D661FC8A250A4182A0D9FC4447414D1C96FF2F2B20','54F3E86366C8AD0437F2503781EB74AFE4445E27B3732CAE9F0A5DE9FD64F101')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.7 Mint ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
