; VoiceBridge Windows Setup — NSIS graphical installer
; Build on Windows with NSIS: makensis voicebridge.nsi
; Output: VoiceBridge-Setup.exe (graphical Next / Next / Install / Finish)
Unicode True
!include "MUI2.nsh"

Name "VoiceBridge"
OutFile "VoiceBridge-Setup.exe"
InstallDir "$PROGRAMFILES64\VoiceBridge"
InstallDirRegKey HKLM "Software\VoiceBridge" "InstallDir"
RequestExecutionLevel admin
SetCompressor /SOLID lzma

!define MUI_ABORTWARNING
!define MUI_ICON "app\logo.ico"
!define MUI_WELCOMEPAGE_TITLE "Welcome to VoiceBridge Setup"
!define MUI_WELCOMEPAGE_TEXT "VoiceBridge dubs videos in the speaker's own voice.$\r$\n$\r$\nChoose components, then click Next. After install, open Settings and choose Install dependencies, or run VB setup in a terminal."
!define MUI_FINISHPAGE_RUN "$INSTDIR\VoiceBridge.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Launch VoiceBridge"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "TradChinese"

Section "VoiceBridge GUI (required)" SecGUI
  SectionIn RO
  SetOutPath "$INSTDIR"
  File /r "dist\voicebridge-windows\gui\*.*"
  CreateShortcut "$DESKTOP\VoiceBridge.lnk" "$INSTDIR\VoiceBridge.exe"
  CreateDirectory "$SMPROGRAMS\VoiceBridge"
  CreateShortcut "$SMPROGRAMS\VoiceBridge\VoiceBridge.lnk" "$INSTDIR\VoiceBridge.exe"
  WriteRegStr HKLM "Software\VoiceBridge" "InstallDir" "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
SectionEnd

Section "Command line version (VB / VB setup)" SecCLI
  SetOutPath "$INSTDIR"
  File /r "dist\voicebridge-windows\cli\*.*"
SectionEnd

Section "Local models (split / STT / speakers / TTS)" SecModels
  SetOutPath "$INSTDIR\models"
  File /r "dist\voicebridge-windows\models\*.*"
SectionEnd

Section "GPU fusion (Kaggle)" SecGPU
  SetOutPath "$INSTDIR"
  File "dist\voicebridge-windows\voicebridge_gpu.py"
  File "dist\voicebridge-windows\voicebridge_gpu_bridge.py"
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\VoiceBridge.lnk"
  RMDir /r "$SMPROGRAMS\VoiceBridge"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKLM "Software\VoiceBridge"
SectionEnd

LangString DESC_SecGUI ${LANG_ENGLISH} "Graphical VoiceBridge. Required."
LangString DESC_SecCLI ${LANG_ENGLISH} "Terminal commands, including VB setup to install dependencies."
LangString DESC_SecModels ${LANG_ENGLISH} "Local models for splitting, transcription, speakers and Mandarin TTS."
LangString DESC_SecGPU ${LANG_ENGLISH} "Connect your own Kaggle GPU for voice cloning."
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecGUI} $(DESC_SecGUI)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecCLI} $(DESC_SecCLI)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecModels} $(DESC_SecModels)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecGPU} $(DESC_SecGPU)
!insertmacro MUI_FUNCTION_DESCRIPTION_END
