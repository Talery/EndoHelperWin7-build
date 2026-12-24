$ErrorActionPreference = 'Stop'

if ($env:GITHUB_REF_NAME -notmatch '^release/(v([0-9]+\.[0-9]+\.[0-9]+))$') {
    throw 'Build release assets from a branch named release/vMAJOR.MINOR.PATCH.'
}
$tag = $Matches[1]
$version = $Matches[2]
$publicRepo = 'Talery/EndoHelper-releases'
$dist = 'dist/EndoHelper'
if (-not (Test-Path "$dist/EndoHelper.exe") -or -not (Test-Path "$dist/EndoHelperUpdater.exe")) {
    throw 'The tested application and updater are required.'
}

$releases = Invoke-RestMethod "https://api.github.com/repos/$publicRepo/releases?per_page=30" -Headers @{
    Accept = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
}
$latest = $releases |
    Where-Object { -not $_.draft -and -not $_.prerelease -and $_.tag_name -match '^v[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}$' } |
    Sort-Object { [version]$_.tag_name.Substring(1) } -Descending |
    Select-Object -First 1

$output = 'dist/release'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$fullName = 'EndoHelper-win7-x64.zip'
$fullZip = "$output/$fullName"
Compress-Archive -Path "$dist/*" -DestinationPath $fullZip -Force
python scripts/win7_spec_support.py $fullZip
if ($LASTEXITCODE) { throw 'Final ZIP verification failed.' }

$baseTag = $null
if ($latest) {
    $baseTag = $latest.tag_name
} elseif ($tag -eq 'v2.1.1') {
    $baseTag = 'v2.1.0'
}

if ($baseTag) {
    $baseVersion = $baseTag.Substring(1)
    if ([version]$version -le [version]$baseVersion) {
        throw "Version $version must be newer than $baseVersion."
    }
    $baseArchive = 'dist/base.zip'
    if ($latest) {
        $baseAsset = $latest.assets | Where-Object { $_.name -eq $fullName -and $_.state -eq 'uploaded' }
        if (-not $baseAsset -or $baseAsset.digest -notmatch '^sha256:[a-f0-9]{64}$') {
            throw 'The previous public build has no verified full archive.'
        }
        Invoke-WebRequest "https://github.com/$publicRepo/releases/download/$baseTag/$fullName" -OutFile $baseArchive
        $baseDigest = (Get-FileHash $baseArchive -Algorithm SHA256).Hash
        if ($baseDigest -ne $baseAsset.digest.Substring(7)) {
            throw 'The previous public build does not match its SHA-256 digest.'
        }
    } else {
        gh release download $baseTag --repo $env:GITHUB_REPOSITORY --pattern $fullName --output $baseArchive
        if ($LASTEXITCODE) { throw 'Could not retrieve the migration baseline v2.1.0.' }
    }
    $base = 'dist/base'
    Expand-Archive -Path $baseArchive -DestinationPath $base
    python scripts/build_update_bundle.py --dist-dir $dist --output-dir $output --target-version $version --base-dir $base --base-version $baseVersion
    if ($LASTEXITCODE) { throw 'Could not build the incremental update.' }
    Move-Item "$output/EndoHelper-$version-delta-update.zip" "$output/EndoHelper-$baseVersion-to-$version-delta-update.zip"
}
