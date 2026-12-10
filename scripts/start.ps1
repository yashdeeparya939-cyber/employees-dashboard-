$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$ImageName = if ($env:IMAGE_NAME) { $env:IMAGE_NAME } else { "workforce-app" }
$ContainerName = if ($env:CONTAINER_NAME) { $env:CONTAINER_NAME } else { "workforce-app" }
$Port = if ($env:PORT) { $env:PORT } else { "8000" }

Set-Location $RootDir

$existing = docker ps -a --format "{{.Names}}" | Where-Object { $_ -eq $ContainerName }
if ($existing) {
  docker rm -f $ContainerName | Out-Null
}

docker build -t $ImageName .
docker run -d --name $ContainerName -p "${Port}:8000" --env-file .env $ImageName | Out-Null

Write-Host "App running at http://localhost:$Port"
