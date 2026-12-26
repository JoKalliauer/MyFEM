; AI created the file
; Author: Claude Opus 5.6
; Copyright, License: GPLv3
; Created: 2026-12-25

; Last Changes:
; YYYY-MM-DD HH:mm CET: Author: Changes
; 2026-12-25 08:26 CET: Claude Opus 5.6: Installs MyFEM on Windows for the current user
; 2026-12-26 16:31 CET: Claude Opus 5.6: Offers MyFEM for IQ 100 files (.esw)
; 2026-12-26 23:10 CET: Claude Opus 5.6: Adds the version and the product name for signing

; makensis -DVERSION=... -DBUNDLE=<program folder> -DOUTPUT=<setup.exe> myfem.nsi

Unicode true
!include MUI2.nsh
!include FileFunc.nsh

Name "MyFEM"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\MyFEM"
; No administrator rights: MyFEM is installed for the current user only.
RequestExecutionLevel user
SetCompressor /SOLID lzma
; Other names than in install-windows-mfs.ps1, so that both can be installed.
!define TYPE "MyFEM.Installed.mfs"
!define IQ100 "MyFEM.Installed.esw"
!define SHORTCUTS "$SMPROGRAMS\MyFEM program"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\MyFEM"

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_FINISHPAGE_RUN "$INSTDIR\MyFEM.exe"
!insertmacro MUI_PAGE_LICENSE "${BUNDLE}/_internal/LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; The program holds the version as four numbers, and SignPath compares the texts.
!getdllversion "${BUNDLE}/MyFEM.exe" NUMBER
VIProductVersion "${NUMBER1}.${NUMBER2}.${NUMBER3}.${NUMBER4}"
VIAddVersionKey ProductName "MyFEM"
VIAddVersionKey ProductVersion "${VERSION}"
VIAddVersionKey FileVersion "${VERSION}"
VIAddVersionKey FileDescription "MyFEM Setup"
VIAddVersionKey CompanyName "MyFEM"
VIAddVersionKey LegalCopyright "Johannes Kalliauer, GPLv3"

; File finds files on Windows only without a slash in their path.
!cd "${BUNDLE}"

Section
  ; Remove only the program files of an older version, never other files.
  RMDir /r "$INSTDIR\_internal"
  SetOutPath "$INSTDIR"
  File /r "*"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  CreateDirectory "${SHORTCUTS}"
  CreateShortcut "${SHORTCUTS}\MyFEM.lnk" "$INSTDIR\MyFEM.exe"

  WriteRegStr HKCU "Software\Classes\${TYPE}" "" "MyFEM command script"
  WriteRegStr HKCU "Software\Classes\${TYPE}\DefaultIcon" "" "$INSTDIR\MyFEM.exe,0"
  WriteRegStr HKCU "Software\Classes\${TYPE}\shell\open\command" "" '"$INSTDIR\MyFEM.exe" "%1"'
  WriteRegStr HKCU "Software\Classes\.mfs\OpenWithProgids" "${TYPE}" ""
  ReadRegStr $0 HKCU "Software\Classes\.mfs" ""
  ${If} $0 == ""
    WriteRegStr HKCU "Software\Classes\.mfs" "" "${TYPE}"
  ${EndIf}

  ; Only an additional choice under "Open with"; the default program stays.
  WriteRegStr HKCU "Software\Classes\${IQ100}" "" "IQ 100 frame"
  WriteRegStr HKCU "Software\Classes\${IQ100}\DefaultIcon" "" "$INSTDIR\MyFEM.exe,0"
  WriteRegStr HKCU "Software\Classes\${IQ100}\shell\open\command" "" '"$INSTDIR\MyFEM.exe" "%1"'
  WriteRegStr HKCU "Software\Classes\.esw\OpenWithProgids" "${IQ100}" ""

  WriteRegStr HKCU "${KEY}" "DisplayName" "MyFEM"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "Publisher" "MyFEM"
  WriteRegStr HKCU "${KEY}" "URLInfoAbout" "https://github.com/JoKalliauer/MyFEM"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\MyFEM.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKCU "${KEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKCU "${KEY}" "EstimatedSize" $0
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

Section "Uninstall"
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\MyFEM.exe"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR" ; Stays if it holds other files.
  Delete "${SHORTCUTS}\MyFEM.lnk"
  RMDir "${SHORTCUTS}"
  DeleteRegKey HKCU "Software\Classes\${TYPE}"
  DeleteRegValue HKCU "Software\Classes\.mfs\OpenWithProgids" "${TYPE}"
  DeleteRegKey HKCU "Software\Classes\${IQ100}"
  DeleteRegValue HKCU "Software\Classes\.esw\OpenWithProgids" "${IQ100}"
  ReadRegStr $0 HKCU "Software\Classes\.mfs" ""
  ${If} $0 == "${TYPE}"
    DeleteRegValue HKCU "Software\Classes\.mfs" ""
  ${EndIf}
  DeleteRegKey HKCU "${KEY}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
