#requires -Version 5.1
param([switch]$CheckOnly)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-Digest([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $stream = [IO.File]::OpenRead($Path)
        try {
            return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '')
        } finally {
            $stream.Dispose()
        }
    } finally {
        $sha.Dispose()
    }
}

$manifest = Join-Path $PSScriptRoot 'Lustre.json'
$pack = Get-Content -LiteralPath $manifest -Encoding UTF8 -Raw | ConvertFrom-Json
$gems = @($pack.gems.PSObject.Properties)
if ($gems.Count -ne 6 -or $pack.roles.Count -ne 17) { throw 'Incomplete Lustre package.' }
$release = (Get-Digest $manifest).Substring(0, 16)
$destination = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) "Lustre\$release"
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
    $paths = foreach ($role in $pack.roles) {
        if ($gem.Name -notmatch '^[A-Za-z]+$' -or $role -notmatch '^[A-Za-z]+$') {
            throw 'Unrecognized cursor name.'
        }
        $name = $gem.Name + '/' + $role + '.ani'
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
                    [IO.File]::Move($temp, $target)
                } finally {
                    if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
                }
            }
            Confirm-File $target $digest
        }
        $target
    }
    $title = 'Lustre - ' + $gem.Value + ' (' + $gem.Name + ')'
    $schemes[$title] = $paths -join ','
}
if ($CheckOnly) {
    Write-Host 'Lustre: verified 6 schemes and 102 animated cursors.'
    return
}
$key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors\Schemes')
try { Register-Schemes $key $schemes }
finally { $key.Dispose() }
Write-Host 'Select a Lustre scheme in Mouse Properties, then click Apply.'
