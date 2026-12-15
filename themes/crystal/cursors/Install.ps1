#requires -Version 5.1
param([switch]$CheckOnly)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-Digest($path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $stream = [IO.File]::OpenRead($path)
        try { return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') }
        finally { $stream.Dispose() }
    } finally { $sha.Dispose() }
}

$manifest = Join-Path $PSScriptRoot 'Crystal.json'
$pack = Get-Content -LiteralPath $manifest -Encoding UTF8 -Raw | ConvertFrom-Json
$gems = @($pack.gems.PSObject.Properties)
if ($gems.Count -ne 5 -or $pack.roles.Count -ne 17) { throw 'Incomplete Crystal package.' }
$release = (Get-Digest $manifest).Substring(0, 16)
$destination = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) "Crystal\$release"
if ($destination.Contains(',')) { throw 'Windows cursor scheme paths cannot contain commas.' }

function Confirm-File($path, $digest) {
    if ((Get-Digest $path) -ne $digest) {
        throw "File verification failed: $path"
    }
}

function Register-Schemes($key, $schemes) {
    $before = @{}
    try {
        foreach ($title in $schemes.Keys) {
            $old = $key.GetValue($title, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            $before[$title] = if ($null -ne $old) { @($old, $key.GetValueKind($title)) } else { $null }
            $key.SetValue($title, $schemes[$title], [Microsoft.Win32.RegistryValueKind]::String)
            if ($key.GetValue($title) -ne $schemes[$title]) { throw "Cannot register $title." }
        }
    } catch {
        foreach ($title in $before.Keys) {
            $snapshot = $before[$title]
            if ($null -eq $snapshot) { $key.DeleteValue($title, $false) }
            else { $key.SetValue($title, $snapshot[0], $snapshot[1]) }
        }
        throw
    }
}

$schemes = @{}
foreach ($gem in $gems) {
    foreach ($format in 'ani', 'cur') {
        $paths = foreach ($role in $pack.roles) {
            if ($gem.Name -notmatch '^[A-Za-z]+$' -or $role -notmatch '^[A-Za-z]+$') {
                throw 'Unrecognized cursor name.'
            }
            $name = $gem.Name + '/' + $role + '.' + $format
            $source = Join-Path $PSScriptRoot $name
            $target = Join-Path $destination $name
            $digest = $pack.files.$name
            Confirm-File $source $digest
            if (!$CheckOnly) {
                if (![IO.File]::Exists($target)) {
                    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
                    $temp = $target + '.' + [guid]::NewGuid().ToString('N')
                    try {
                        [IO.File]::Copy($source, $temp)
                        Confirm-File $temp $digest
                        try { [IO.File]::Move($temp, $target) }
                        catch [IO.IOException] {
                            if (![IO.File]::Exists($target)) { throw }
                        }
                    } finally {
                        if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
                    }
                }
                Confirm-File $target $digest
            }
            $target
        }
        $style = if ($format -eq 'ani') { 'Animated' } else { 'Static' }
        $title = 'Crystal - ' + $gem.Value + ' (' + $gem.Name + ') - ' + $style
        $schemes[$title] = $paths -join ','
    }
}
if ($schemes.Count -ne 10) { throw 'Incomplete Crystal schemes.' }
if ($CheckOnly) {
    Write-Host 'Crystal: verified 10 schemes, 85 animated and 85 static cursors.'
    return
}
$key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors\Schemes')
try { Register-Schemes $key $schemes }
finally { $key.Dispose() }
Write-Host 'Select a Crystal scheme in Mouse Properties, then click Apply.'
