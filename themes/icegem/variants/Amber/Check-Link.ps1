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
 $known=@('651937FECBC2455171E6405ECA389A611E3DB0DE9F7B5646AFD0DC909BE0DC86','2E9D7A107DBED158F7C53523ED8BDF3AA86BC76362CEF9C7C7C1A11FFB34954F','A21A435E355B208ACFE0C2FA55FEC5C36709C37124CB09EFDBA30481D7AE3A66','9921A3A21E45EC3B258B22B44A4C2C3E1407F431B1794E287775AEC26035145E','911E91FB1D3634C1B3AFC8A0D1094ED2A302A709F3BBA98782BBC3C772864659','F9EB9C1DBC6356662A20AB9F6C2A0DE2BE9BCC99A0AE4F13717E86052D4C1730','796D5FA14C947E1B2A518B5AF00F82B601C7A0BD267C5F33D0CC2ED868CDCAC9','7AC27D7659F6BC278D6250E767CA7B16032BEBCB2936616E366AD77D0901DC69')
 if($hash -in $known){Write-Host '[MATCH] Active registry points to the 4.6 Amber ROTATING CRYSTAL.' -ForegroundColor Green;Write-Host 'If only one app still shows the old icon, fully restart that app and test again.'}
 else {Write-Host '[MISMATCH] Windows Hand currently points to a different cursor. Run Install.cmd in THIS extracted folder.' -ForegroundColor Yellow}
 Write-Host 'This checks files and registry, not the cursor currently drawn by an application.'
} catch {Write-Host $_ -ForegroundColor Red;exit 1}
