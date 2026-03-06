# 图片处理工具环境准备脚本（Windows）
# 检测并安装：Python（若无）-> pip（若无）-> Pillow

$ErrorActionPreference = "Stop"

function Find-Python {
    $candidates = @("py", "python3", "python")
    foreach ($cmd in $candidates) {
        try {
            $v = & $cmd -3 -c "import sys; print(sys.executable)" 2>$null
            if ($v) { return $v.Trim() }
        } catch {}
        try {
            $v = & $cmd -c "import sys; print(sys.executable)" 2>$null
            if ($v) { return $v.Trim() }
        } catch {}
    }
    return $null
}

function Install-PythonViaWinget {
    Write-Host "正在尝试通过 winget 安装 Python..." -ForegroundColor Yellow
    try {
        winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Python 安装完成。请关闭并重新打开终端后再运行本脚本或 image_tool.py。" -ForegroundColor Green
            return $true
        }
    } catch {
        Write-Host "winget 安装失败: $_" -ForegroundColor Red
    }
    return $false
}

Write-Host "=== 图片处理工具环境检查 ===" -ForegroundColor Cyan

$pythonExe = Find-Python
if (-not $pythonExe) {
    Write-Host "未检测到 Python。" -ForegroundColor Red
    $install = Read-Host "是否尝试自动安装 Python？(Y/n)"
    if ($install -ne "n" -and $install -ne "N") {
        if (-not (Install-PythonViaWinget)) {
            Write-Host "请手动安装 Python：https://www.python.org/downloads/ 安装时勾选 'Add Python to PATH'。" -ForegroundColor Yellow
            exit 1
        }
        exit 0
    }
    Write-Host "请安装 Python 后重新运行本脚本。下载：https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

Write-Host "已找到 Python: $pythonExe" -ForegroundColor Green

# 检查 pip
$pipOk = $false
try {
    & $pythonExe -m pip --version 2>$null
    if ($LASTEXITCODE -eq 0) { $pipOk = $true }
} catch {}
if (-not $pipOk) {
    Write-Host "未检测到 pip，正在安装 pip..." -ForegroundColor Yellow
    & $pythonExe -m ensurepip --upgrade --default-pip
    if ($LASTEXITCODE -ne 0) {
        Write-Host "pip 安装失败。" -ForegroundColor Red
        exit 1
    }
    Write-Host "pip 安装完成。" -ForegroundColor Green
}

# 安装 Pillow
Write-Host "正在检查/安装 Pillow..." -ForegroundColor Yellow
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$skillRoot = Split-Path -Parent $scriptDir
$req = Join-Path $skillRoot "requirements.txt"
if (Test-Path $req) {
    & $pythonExe -m pip install -r $req
} else {
    & $pythonExe -m pip install Pillow
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "Pillow 安装失败。" -ForegroundColor Red
    exit 1
}
Write-Host "Pillow 已就绪。" -ForegroundColor Green
Write-Host "环境准备完成，可直接运行: python scripts/image_tool.py <子命令> ..." -ForegroundColor Cyan
