# Registers a Windows Task Scheduler job to publish World Steel Tribune every Saturday at 10:00 KST.
# Run in PowerShell: .\scripts\register_windows_task.ps1

$TaskName = "WorldSteelTribune_Weekly_Sat10AM"
$ProjectDir = "c:\Users\kyung.kang\Documents\개인업무\파이선스터디\13. 철강뉴스 큐레이션 에이전트"
$BatPath = Join-Path $ProjectDir "scripts\run_weekly.bat"

$Action = New-ScheduledTaskAction -Execute $BatPath -WorkingDirectory $ProjectDir
$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Saturday -At 10:00AM
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "World Steel Tribune 주간 철강 신문 자동 크롤링 및 발행 (매주 토요일 10:00 KST, 전주 토요일 09:00 KST 이후 기사 수집)" `
    -Force

Write-Host "Registered Windows Scheduled Task: $TaskName (Every Saturday 10:00 AM)" -ForegroundColor Green
