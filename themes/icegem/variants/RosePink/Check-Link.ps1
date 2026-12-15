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
 $known=@('DE43BE4F72FB5382DD6C3CEA363BB1C198DA81C357B5969A41C0493CFAED03B7','BC24923493A3B7FADA5FD5DDB23178995C9BE14C74B3538CB697C029184DB0C6','6BC874E94DEDCFE9AB14160FE13BE2B0CE59F3C485B88A471CAD5457F34817F9','E360CD6A7BE7345F1076F8F46CFE1661298512B340B7497B35166361921248E2','A2F933099F14119E2C83EE464C52D0CBA49C968C77C0F0F3C9418BEC34CE3163','743C5E9806F64A66E35D1135EE18B57278A5322D084960803D6539136F3C5442','B415DAFC83BEBA5A74ED07003B93D88FE47B223B52781EC997C744AAE516615B','C8183D516D1B65E6B90D74EE9C9D2A65FF036E31CCB532B78A0B706A9A9F7F26')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.7 RosePink ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
