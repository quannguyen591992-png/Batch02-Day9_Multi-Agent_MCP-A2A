$ErrorActionPreference = "Stop"

$services = @(
    @{ Name = "Registry"; Module = "registry"; Port = 10000; Delay = 2 },
    @{ Name = "Tax Agent"; Module = "tax_agent"; Port = 10102; Delay = 0 },
    @{ Name = "Compliance Agent"; Module = "compliance_agent"; Port = 10103; Delay = 3 },
    @{ Name = "Law Agent"; Module = "law_agent"; Port = 10101; Delay = 3 },
    @{ Name = "Customer Agent"; Module = "customer_agent"; Port = 10100; Delay = 0 }
)

$processes = @()

try {
    foreach ($service in $services) {
        Write-Host "Starting $($service.Name) on port $($service.Port)..."
        $processes += Start-Process `
            -FilePath "python" `
            -ArgumentList "-m", $service.Module `
            -WorkingDirectory $PSScriptRoot `
            -WindowStyle Hidden `
            -PassThru

        if ($service.Delay -gt 0) {
            Start-Sleep -Seconds $service.Delay
        }
    }

    Write-Host ""
    Write-Host "All services started. Run: python test_client.py"
    Write-Host "Press Ctrl+C to stop all services."

    while ($true) {
        Start-Sleep -Seconds 1
    }
}
finally {
    foreach ($process in $processes) {
        if (-not $process.HasExited) {
            Stop-Process -Id $process.Id -Force
        }
    }
}
