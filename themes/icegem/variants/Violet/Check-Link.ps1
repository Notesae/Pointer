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
 $known=@('EE9084353BEFCDE76211D9C60E8F2D68D6D647E5D06247BDD3EEE95CB3C334FC','B4A4780EE044CDFFF2F4031671EB2EB8772B4765FFA346F4F546773A74038BFA','A539BAC6E0133664D8B667548F85151A50EF892EA882F7F7A1A30997DA439C75','41F21900424C71180D2B46EEEDEBFEA8C942E682FA6EF2B12B5EAC2F00503BB7','DBD99076B9A35F456C60F509ADAE98D2D694FA4E6184809E1935875AC7F56A1C','D4B12CF0116F7E2798E374A1D0C7A160BEBB5D5FFDA04A3F3871B0405CECE7AC','FBE6B4341449333D0925FA73668FB24A6E79E8F0A139839CC1015A19E731F530','5FDBBEC9DFD952A8F756DD7886D9EB89EBD6C53D08C8DD7B0E6DCDDA34BF1B22')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.6 Violet ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
