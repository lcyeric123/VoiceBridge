; VoiceBridge NSIS installer — choose components, Next, done, opens.
Name "VoiceBridge"
OutFile "VoiceBridge-Setup.exe"
InstallDir "$PROGRAMFILES\VoiceBridge"
Page components
Page directory
Page instfiles
Section "VoiceBridge GUI (required)"
  SectionIn RO
  SetOutPath "$INSTDIR"
  File /r "dist\voicebridge-windows\gui\*.*"
  CreateShortcut "$DESKTOP\VoiceBridge.lnk" "$INSTDIR\VoiceBridge.exe"
SectionEnd
Section "Command line version"
  SetOutPath "$INSTDIR"
  File /r "dist\voicebridge-windows\cli\*.*"
SectionEnd
Section "Local models (split / STT / speakers / TTS)"
  SetOutPath "$INSTDIR\models"
  File /r "dist\voicebridge-windows\models\*.*"
SectionEnd
Section "GPU fusion (Kaggle)"
  SetOutPath "$INSTDIR"
  File "dist\voicebridge-windows\voicebridge_gpu.py"
SectionEnd
Section "-Launch"
  Exec "$INSTDIR\VoiceBridge.exe"
SectionEnd
