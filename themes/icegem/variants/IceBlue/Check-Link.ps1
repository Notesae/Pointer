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
 $known=@('C750FC3E1ED90127465CE7F211450416208579D7076457E4711DC9CD414DD883','62DDF309DEAD6B442A2399AD89C1952B32B77367D59555A33B37EE94F51B32A5','3563E5BD0DD0069A5581625AA683BB56B4721CAB7B4AC9408EE5740571D6E604','CEC16495531265FC75FEB9C2D19FDD8D803A19052AD6FA5E01AB98ACC5E71507','9866E53D934C908328540465A27730107C39DE4B9E3B2EDFED3BC87128AB6E0B','E1125B1696A9A397E8DE32B946D0D8477F94D694F424483AA8D2BFE6F636E0C2','69838AFF1CFFA3092F6BB91DA1D428E461768BFEFF6EC79C34DE087BCE197F47','D8DAA9BD55F370C9D83364AAA1A28E5ADEDBE26F71645647B761F8BA54B726D0')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.7 IceBlue ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
