# The real NVDA reads a real window with the voice, and a virtual sound cable records it.
$ErrorActionPreference = 'Stop'
$R = (Resolve-Path "$PSScriptRoot\..\..").Path; $out = "$R\out"; $n = "$env:RUNNER_TEMP\nvda"
New-Item -ItemType Directory -Force $out | Out-Null
Start-Process "$R\nvda.exe" "--create-portable-silent --portable-path=`"$n`"" -Wait
for ($i = 0; $i -lt 60 -and -not (Test-Path "$n\nvda.exe"); $i++) { Start-Sleep 1 }
$c = "$n\userConfig"; New-Item -ItemType Directory -Force "$c\addons\kantiTiny" | Out-Null
Copy-Item "$R\dist\kantiTiny-1.0.2.nvda-addon" "$out\a.zip"; Expand-Archive "$out\a.zip" "$c\addons\kantiTiny" -Force; Remove-Item "$out\a.zip"
@"
schemaVersion = 14
[general]
	language = en
	showWelcomeDialogAtStartup = False
	loggingLevel = DEBUG
	saveConfigurationOnExit = False
[update]
	autoCheck = False
	askedAllowUsageStats = True
[speech]
	synth = kanti_tiny
"@ | Set-Content "$c\nvda.ini" -Encoding UTF8
$ff = Start-Process ffmpeg '-loglevel error -y -f dshow -i audio="CABLE Output (VB-Audio Virtual Cable)" -t 40 -ac 1 -ar 24000 -f s16le out\nvda.raw' -PassThru -NoNewWindow -RedirectStandardError "$out\ffmpeg.txt"
Start-Process "$n\nvda.exe" "--log-file=`"$out\nvda.log`" --debug-logging"
Start-Sleep 14
"The kettle has finished. Your tea is ready.`r`nab" | Set-Content "$out\Tea.txt"
Start-Process notepad "$out\Tea.txt"; Start-Sleep 9
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[System.Windows.Forms.SendKeys]::SendWait('^{HOME}'); Start-Sleep 4
[System.Windows.Forms.SendKeys]::SendWait('{DOWN}'); Start-Sleep 2
[System.Windows.Forms.SendKeys]::SendWait('{RIGHT}'); Start-Sleep 2
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $m = New-Object System.Drawing.Bitmap $b.Width, $b.Height
[System.Drawing.Graphics]::FromImage($m).CopyFromScreen(0, 0, 0, 0, $m.Size); $m.Save("$out\nvda.png")
$ff.WaitForExit(30000) | Out-Null
$log = Get-Content "$out\nvda.log"
$log | Select-String 'synthDriver|kanti|Speaking \[|incompat|Error' | Select-Object -First 40 | ForEach-Object { "$_".Substring(0, [Math]::Min(220, "$_".Length)) }
Get-Content "$out\ffmpeg.txt" | Select-Object -First 5
if (-not ($log | Select-String 'Loaded synthDriver kanti_tiny')) { throw 'NVDA did not load the voice' }
if (-not ($log | Select-String 'Your tea is ready')) { throw 'NVDA did not read the window' }
if ($log | Select-String 'Kanti Tiny could not speak') { throw 'the voice had an error' }
python test\heard.py out\nvda.raw 3
if ($LASTEXITCODE) { throw 'no sound' }
'NVDA: PASS'
