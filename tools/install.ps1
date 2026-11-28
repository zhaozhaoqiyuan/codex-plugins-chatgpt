param([switch]$NoSchedule,[string]$Source,[string]$ClientRoot,[string]$CodexHome)
$ErrorActionPreference='Stop'
if(-not $ClientRoot){$ClientRoot=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CodexChatGptMarket'}
[IO.Directory]::CreateDirectory($ClientRoot)|Out-Null
$target=Join-Path $ClientRoot 'sync.ps1';$sourceScript=Join-Path $PSScriptRoot 'sync.ps1'
if([IO.Path]::GetFullPath($target) -ne [IO.Path]::GetFullPath($sourceScript)){Copy-Item -LiteralPath $sourceScript -Destination $target -Force}
$parameters=@{Mode='Install';ClientRoot=$ClientRoot}
if($NoSchedule){$parameters.NoSchedule=$true};if($Source){$parameters.Source=$Source};if($CodexHome){$parameters.CodexHome=$CodexHome}
& $target @parameters
exit $LASTEXITCODE
