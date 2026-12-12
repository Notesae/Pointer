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
 $known=@('2542AC0CBCC3FF50A3A2CA0E4CEB569F32C7BAAAE7DEB6E349AFBA942EBF51CF','72306C3A6B4AFB1CA5F9FB2EFDC129DD3A3798C6E8807F6A15CE8DCB66524383','0D04FBF8E8B5C1B80A9C9D2DCC1A22E7BF8F43F0CCB475F98E2D63C3C24EFDD7','27D1B8E6CA1229478631CF60DD2710B93AD960521CA63296F690C0B2BD155CC6','56233F246C7A292084F708162227933E2737B40DE0D0F8669ECFCB9FF62332B5','6A0D6FF8D4D56EA42DA38CD9BA4E5D37F098E0B40401013BFB5A8EB5429371F1','28CDD93DF52D8B120AFE13D90163C6565443BDFA3C70D3FAC8B307C7D0761CD8','8488366F95BDB70A532D8380E854C029D007003D68386DB1DAA21625DE707872')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.6 IceBlue ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
