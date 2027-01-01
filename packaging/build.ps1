# Run from a clean Windows x64 checkout with CPython 3.14 and Inno Setup 6.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$stage = Join-Path (Get-Location) 'build\app'
if (Test-Path $stage) { throw 'Use a fresh build directory.' }
New-Item -ItemType Directory -Path $stage -Force | Out-Null
$archive = Join-Path (Get-Location) 'build\python.zip'
Invoke-WebRequest 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip' -OutFile $archive
if ((Get-FileHash $archive).Hash -ne '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964') {
    throw 'Unexpected Python archive hash'
}
Expand-Archive -LiteralPath $archive -DestinationPath $stage
# Process the bundled pywin32.pth so MCP can resolve pywintypes and its DLLs.
@('python314.zip','.','Lib\site-packages','import site') | Set-Content "$stage\python314._pth" -Encoding ascii
python -m pip install --disable-pip-version-check --only-binary=:all: --no-compile --target "$stage\Lib\site-packages" 'mcp==2.3.0'
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
& "$stage\python.exe" -B -I -X utf8 -c "import pywintypes; from mcp.server.mcpserver import MCPServer"
if ($LASTEXITCODE) { throw 'MCP dependency check failed' }
# Only allow tracked app code, the runtime assets and license files into the package.
$tracked = git ls-files -- agentmemory bridge.py LICENSE docs/site/assets/logo.png packaging/AgentMemory.ico
foreach ($file in $tracked) {
    $dest = Join-Path $stage $file
    if ($file -eq 'packaging/AgentMemory.ico') { $dest = "$stage\AgentMemory.ico" }
    New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
    Copy-Item -LiteralPath $file -Destination $dest
}
$compiler = Get-ChildItem -Path 'C:\Program Files (x86)\Inno Setup *\ISCC.exe','C:\Program Files\Inno Setup *\ISCC.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
if (!$compiler) { throw 'Inno Setup is required' }
& $compiler.FullName /Qp packaging\setup.iss
if ($LASTEXITCODE) { throw 'Installer compilation failed' }
$installer = Get-Item dist\*-Setup.exe
$hash = (Get-FileHash $installer.FullName).Hash.ToLower()
"$hash  $($installer.Name)" | Set-Content dist\SHA256SUMS.txt -Encoding ascii
Write-Output $hash
