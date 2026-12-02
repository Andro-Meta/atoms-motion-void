# Save the AcoustID application API key for song identification (research/identify_songs.py).
# Kept outside the repo, in your user folder, so it is never committed. Paste with right-click or Ctrl+V; it isn't shown.
$path = Join-Path $env:USERPROFILE ".acoustid_key"
Write-Host "AcoustID API key (from acoustid.org > My applications > your app's 'API key'):" -ForegroundColor Cyan
$sec = Read-Host -AsSecureString "Paste key, then Enter"
$key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)).Trim()
if (-not $key) { Write-Host "Nothing pasted; nothing saved." -ForegroundColor Yellow; Read-Host "Enter to close"; exit 1 }
[IO.File]::WriteAllText($path, $key)
Write-Host ("Saved to {0} ({1} characters). You can close this window." -f $path, $key.Length) -ForegroundColor Green
Read-Host "Enter to close"
