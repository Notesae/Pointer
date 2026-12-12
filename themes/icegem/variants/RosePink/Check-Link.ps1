$ErrorActionPreference='Stop'
try {
 $k=[Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors')
 try {$scheme=$k.GetValue('');$hand=[Environment]::ExpandEnvironmentVariables([string]$k.GetValue('Hand'))} finally {$k.Dispose()}
 Write-Host "Scheme: $scheme"
 Write-Host "Active Hand: $hand"
 if([string]::IsNullOrWhiteSpace($hand) -or -not (Test-Path -LiteralPath $hand)){throw 'Active Hand path is empty or missing.'}
 $hash=(Get-FileHash -LiteralPath $hand -Algorithm SHA256).Hash
 Write-Host "SHA256: $hash"
 # 接受 4.6 的静态和动态链接光标，覆盖全部导出尺寸。
 $known=@('C314985AB959838A638E88FABCED328F4D6040E3BD3EE1D73B70CBFCD46D3643','D94975DF9FEE59AAA01887B3446A5423884474715FD876FC143FD47A255250D8','82978525E689356B6A0A41DE8E236C2DC29173369800EBC59C6D5417D8DEF134','1C6C44741E166B0BDE923FE957DB2F874F4CCF3B11555FB4AD7329656446989F','98195D6819CE852992DCD388E99AA10E1D09DEF6A4A6D2A02EA95CAC101A500B','3887D22DC09829D5EB7D3646AA73859E732693F993BAAE60A70A39F246C3F9F7','3B3B0A025E54AE6E3BC2B1186294F819FD5B83595AF4FF94DBB748FAE0666E29','BA874581245640EE0221377F54BFC08FF7E22A1E7473BF217042A2085981BEDA')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.6 RosePink ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
