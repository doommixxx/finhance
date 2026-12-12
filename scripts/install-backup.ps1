$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = (Resolve-Path -LiteralPath (Join-Path $root 'finhance-backend\.venv\Scripts\python.exe')).Path
$script = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'backup.py')).Path
$name = 'Finhance-PostgreSQL'
$action = New-ScheduledTaskAction -Execute $python -Argument ('"{0}" auto' -f $script) -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At '20:00'
$options = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $options -Principal $principal -Description 'Finhance encrypted weekly full and daily differential backups'
Get-ScheduledTaskInfo -TaskName $name | Select-Object TaskName, NextRunTime
