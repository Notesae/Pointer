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
 $known=@('D738C293868FD62957040DB7C11B25BE89C4161AFA8E6E7B6E806344A291070B','73638244899A42C9819F2EB4D022C6D77942B9DB660EE1918CE9DB9AA5645E85','B5BDD080580618ACD4F2CCD7EC22D9DC5985A09E6FE2572E7493F5D73671196A','7E5B62FBC6EA0FE830DE8C4355E73BD8F03E5151A3FDC379869D10B28CE7535E','67A3559F6DC1D72EC1987C60B89C63D165179FF7E41D0881214532A4C2B977F8','773F154D533930B6916E55F3A44CF5D9BB6616530F0239310C34C2C6FF2AD928','7406422DAB5982F46F300BA42B26D4BB84E5BB9833A5BB4F80DDD2E9AF8F5EFB','4B73356A84DAE1CDB074AAE9879E904C70C700E1C9DF8FA51CB6F2F6F5071118')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.6 Mint ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
