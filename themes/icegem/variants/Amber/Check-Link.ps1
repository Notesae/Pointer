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
 $known=@('C9770730EFD414BF5BCD278A6822DFE98426FA3102A80A67836D59F627B6A5BA','04ACD411D1C0A2480812F74796E4C0A50DEB9C77568ECF10B18EE03898CD3E24','A7B0C5A1A8EA1C5A1E79B25E0B941EDBCB5C2CC877318C52DE0B75DEB11C6965','E93B87B9BD6FB9A938BD0529E0BDD88090F778DBCD81E87313810B32C3BD8848','3E9A1DA06FA00DE974F00677BC5389B93CBC9D4677D7F3136A1CE1DD7C9199A9','8B8CDD9A4A867B8FE179E4F7D3ED7AEBB24CABE6674E10F7DFEBA75C4EDCBED8','C5A050CD31EF98E459FAAB8672F746E312A01CD0A3082AFB47F2B21439D2D73E','8871516D781417352D995B6B650C08DA1CD0F7D2CC60DF7A1EF190148A019271')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.7 Amber ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
