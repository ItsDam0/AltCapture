Unicode true
Target amd64-unicode
!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "WinVer.nsh"

Name "AltCapture 0.7.0 Beta"
OutFile "../../AltCapture-0.7.0-Beta-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AltCapture"
InstallDirRegKey HKCU "Software\AltCapture" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 32
ShowInstDetails nevershow

VIProductVersion "0.7.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "AltCapture"
VIAddVersionKey /LANG=1033 "FileDescription" "AltCapture Setup"
VIAddVersionKey /LANG=1033 "FileVersion" "0.7.0-beta"
VIAddVersionKey /LANG=1033 "ProductVersion" "0.7.0-beta"
VIAddVersionKey /LANG=1033 "LegalCopyright" "AltCapture contributors"

Var VideoDir
Var VideoEdit
Var DesktopCheckbox
Var CreateDesktop
Var AppLocale
Var InstallGuard
Var IsUpgrade

!define MUI_ICON "../stage/app/icono.ico"
!define MUI_UNICON "../stage/app/icono.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\AltCapture.exe"
!define MUI_LANGDLL_REGISTRY_ROOT HKCU
!define MUI_LANGDLL_REGISTRY_KEY "Software\AltCapture"
!define MUI_LANGDLL_REGISTRY_VALUENAME "Language"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
Page custom VideoPage VideoLeave
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "PortugueseBR"
!insertmacro MUI_LANGUAGE "French"
!insertmacro MUI_LANGUAGE "German"

LangString VideoTitle ${LANG_ENGLISH} "Videos and shortcut"
LangString VideoTitle ${LANG_SPANISH} "Videos y acceso directo"
LangString VideoTitle ${LANG_PORTUGUESEBR} "Vídeos e atalho"
LangString VideoTitle ${LANG_FRENCH} "Vidéos et raccourci"
LangString VideoTitle ${LANG_GERMAN} "Videos und Verknüpfung"

LangString VideoHelp ${LANG_ENGLISH} "Choose where AltCapture will save recordings."
LangString VideoHelp ${LANG_SPANISH} "Elige dónde guardar las grabaciones de AltCapture."
LangString VideoHelp ${LANG_PORTUGUESEBR} "Escolha onde salvar as gravações do AltCapture."
LangString VideoHelp ${LANG_FRENCH} "Choisissez où enregistrer les vidéos d’AltCapture."
LangString VideoHelp ${LANG_GERMAN} "Wähle den Ordner für AltCapture-Aufnahmen."

LangString BrowseLabel ${LANG_ENGLISH} "Browse…"
LangString BrowseLabel ${LANG_SPANISH} "Examinar…"
LangString BrowseLabel ${LANG_PORTUGUESEBR} "Procurar…"
LangString BrowseLabel ${LANG_FRENCH} "Parcourir…"
LangString BrowseLabel ${LANG_GERMAN} "Durchsuchen…"

LangString DesktopLabel ${LANG_ENGLISH} "Create a desktop shortcut"
LangString DesktopLabel ${LANG_SPANISH} "Crear acceso directo en el escritorio"
LangString DesktopLabel ${LANG_PORTUGUESEBR} "Criar atalho na área de trabalho"
LangString DesktopLabel ${LANG_FRENCH} "Créer un raccourci sur le bureau"
LangString DesktopLabel ${LANG_GERMAN} "Desktopverknüpfung erstellen"

LangString FailedVideoDir ${LANG_ENGLISH} "Choose a valid folder for videos."
LangString FailedVideoDir ${LANG_SPANISH} "Elige una carpeta válida para los videos."
LangString FailedVideoDir ${LANG_PORTUGUESEBR} "Escolha uma pasta válida para os vídeos."
LangString FailedVideoDir ${LANG_FRENCH} "Choisissez un dossier vidéo valide."
LangString FailedVideoDir ${LANG_GERMAN} "Wähle einen gültigen Videoordner."

LangString Need64Bit ${LANG_ENGLISH} "AltCapture requires 64-bit Windows 10 or Windows 11."
LangString Need64Bit ${LANG_SPANISH} "AltCapture requiere Windows 10 u 11 de 64 bits."
LangString Need64Bit ${LANG_PORTUGUESEBR} "O AltCapture requer Windows 10 ou 11 de 64 bits."
LangString Need64Bit ${LANG_FRENCH} "AltCapture nécessite Windows 10 ou 11 en 64 bits."
LangString Need64Bit ${LANG_GERMAN} "AltCapture benötigt Windows 10 oder 11 in 64 Bit."

LangString AppMustClose ${LANG_ENGLISH} "Stop any recording and close AltCapture before running the installer again."
LangString AppMustClose ${LANG_SPANISH} "Detén la grabación y cierra AltCapture antes de volver a abrir el instalador."
LangString AppMustClose ${LANG_PORTUGUESEBR} "Pare a gravação e feche o AltCapture antes de abrir o instalador novamente."
LangString AppMustClose ${LANG_FRENCH} "Arrêtez l’enregistrement et fermez AltCapture avant de relancer l’installation."
LangString AppMustClose ${LANG_GERMAN} "Beende die Aufnahme und schließe AltCapture, bevor du das Installationsprogramm erneut startest."

LangString FilesNotWritten ${LANG_ENGLISH} "Some files could not be copied. Check disk space and retry the installation."
LangString FilesNotWritten ${LANG_SPANISH} "No se pudieron copiar todos los archivos. Revisa el espacio libre y vuelve a instalar."
LangString FilesNotWritten ${LANG_PORTUGUESEBR} "Alguns arquivos não puderam ser copiados. Verifique o espaço livre e reinstale."
LangString FilesNotWritten ${LANG_FRENCH} "Certains fichiers n’ont pas pu être copiés. Vérifiez l’espace libre et relancez l’installation."
LangString FilesNotWritten ${LANG_GERMAN} "Einige Dateien konnten nicht kopiert werden. Prüfe den Speicherplatz und starte die Installation erneut."

!macro AcquireDesktopGuard
    ; Use the existing desktop launcher's named mutex across upgrades.
    System::Call 'kernel32::CreateMutexW(p 0, i 0, w "Local\AltCapture.Desktop.06") p.r0 ?e'
    Pop $1
    ${If} $0 == 0
    ${OrIf} $1 == 183
        ${If} $0 != 0
            System::Call 'kernel32::CloseHandle(p r0)'
        ${EndIf}
        MessageBox MB_OK|MB_ICONEXCLAMATION "$(AppMustClose)" /SD IDOK
        SetErrorLevel 1
        Abort
    ${EndIf}
    StrCpy $InstallGuard $0
!macroend

Function .onInit
    SetShellVarContext current
    ${If} ${RunningX64}
        SetRegView 64
    ${EndIf}
    !insertmacro MUI_LANGDLL_DISPLAY
    ${IfNot} ${RunningX64}
    ${OrIfNot} ${AtLeastWin10}
        MessageBox MB_OK|MB_ICONSTOP "$(Need64Bit)"
        SetErrorLevel 1
        Abort
    ${EndIf}
    !insertmacro AcquireDesktopGuard
    ReadRegStr $0 HKCU "Software\AltCapture" "InstallDir"
    ${If} $0 != ""
        StrCpy $INSTDIR "$0"
    ${EndIf}
    StrCpy $VideoDir "$PROFILE\Videos\AltCapture"
    ReadINIStr $0 "$LOCALAPPDATA\AltCapture\install.ini" "install" "folder"
    ${If} $0 != ""
        StrCpy $VideoDir $0
    ${EndIf}
    StrCpy $CreateDesktop 1
    StrCpy $IsUpgrade 0
    ${If} ${FileExists} "$INSTDIR\AltCapture.exe"
        StrCpy $IsUpgrade 1
        ${Unless} ${FileExists} "$DESKTOP\AltCapture.lnk"
            StrCpy $CreateDesktop 0
        ${EndUnless}
    ${EndIf}
FunctionEnd

Function VideoPage
    ${If} $IsUpgrade == 1
        Abort
    ${EndIf}
    !insertmacro MUI_HEADER_TEXT "$(VideoTitle)" "$(VideoHelp)"
    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
        Abort
    ${EndIf}
    ${NSD_CreateLabel} 0 6u 100% 15u "$(VideoHelp)"
    Pop $0
    ${NSD_CreateDirRequest} 0 24u 74% 13u "$VideoDir"
    Pop $VideoEdit
    ${NSD_CreateBrowseButton} 76% 23u 24% 15u "$(BrowseLabel)"
    Pop $0
    ${NSD_OnClick} $0 VideoBrowse
    ${NSD_CreateCheckbox} 0 52u 100% 14u "$(DesktopLabel)"
    Pop $DesktopCheckbox
    ${NSD_SetState} $DesktopCheckbox $CreateDesktop
    nsDialogs::Show
FunctionEnd

Function VideoBrowse
    Pop $0
    ${NSD_GetText} $VideoEdit $1
    nsDialogs::SelectFolderDialog "$(VideoHelp)" "$1"
    Pop $1
    ${If} $1 != error
        ${NSD_SetText} $VideoEdit "$1"
    ${EndIf}
FunctionEnd

Function VideoLeave
    ${NSD_GetText} $VideoEdit $VideoDir
    ${NSD_GetState} $DesktopCheckbox $CreateDesktop
    ${If} $VideoDir == ""
        StrCpy $VideoDir "$PROFILE\Videos\AltCapture"
    ${EndIf}
    ClearErrors
    CreateDirectory "$VideoDir"
    ${If} ${Errors}
        MessageBox MB_OK|MB_ICONEXCLAMATION "$(FailedVideoDir)"
        Abort
    ${EndIf}
FunctionEnd

Section
    SetShellVarContext current
    SetOutPath "$INSTDIR"
    ClearErrors
    File /r /x __pycache__ /x *.pyc "..\stage\*"
    ${If} ${Errors}
        MessageBox MB_OK|MB_ICONSTOP "$(FilesNotWritten)" /SD IDOK
        SetErrorLevel 1
        Abort
    ${EndIf}
    SetOutPath "$INSTDIR"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    CreateDirectory "$SMPROGRAMS\AltCapture"
    CreateShortCut "$SMPROGRAMS\AltCapture\AltCapture.lnk" "$INSTDIR\AltCapture.exe"
    ${If} $CreateDesktop == ${BST_CHECKED}
        CreateShortCut "$DESKTOP\AltCapture.lnk" "$INSTDIR\AltCapture.exe"
    ${EndIf}
    CreateDirectory "$LOCALAPPDATA\AltCapture"
    ${If} $IsUpgrade == 0
        CreateDirectory "$VideoDir"
    ${EndIf}
    StrCpy $AppLocale "en"
    ${If} $LANGUAGE == ${LANG_SPANISH}
        StrCpy $AppLocale "es"
    ${ElseIf} $LANGUAGE == ${LANG_PORTUGUESEBR}
        StrCpy $AppLocale "pt"
    ${ElseIf} $LANGUAGE == ${LANG_FRENCH}
        StrCpy $AppLocale "fr"
    ${ElseIf} $LANGUAGE == ${LANG_GERMAN}
        StrCpy $AppLocale "de"
    ${EndIf}
    ${If} $IsUpgrade == 0
    ${OrIfNot} ${FileExists} "$LOCALAPPDATA\AltCapture\install.ini"
        WriteINIStr "$LOCALAPPDATA\AltCapture\install.ini" "install" "language" "$AppLocale"
        WriteINIStr "$LOCALAPPDATA\AltCapture\install.ini" "install" "folder" "$VideoDir"
    ${EndIf}
    WriteRegStr HKCU "Software\AltCapture" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "DisplayName" "AltCapture 0.7.0 Beta"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "DisplayIcon" "$INSTDIR\AltCapture.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "DisplayVersion" "0.7.0-beta"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "InstallLocation" "$INSTDIR"
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "NoModify" 1
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture" "NoRepair" 1
    ; Release the guard before the Finish page can start the new launcher.
    System::Call 'kernel32::CloseHandle(p $InstallGuard)'
SectionEnd

Function un.onInit
    SetShellVarContext current
    SetRegView 64
    !insertmacro MUI_UNGETLANGUAGE
    !insertmacro AcquireDesktopGuard
FunctionEnd

Section "Uninstall"
    SetShellVarContext current
    SetRegView 64
    Delete "$DESKTOP\AltCapture.lnk"
    Delete "$SMPROGRAMS\AltCapture\AltCapture.lnk"
    RMDir "$SMPROGRAMS\AltCapture"
    !include "uninstall-files.nsh"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AltCapture"
    DeleteRegKey HKCU "Software\AltCapture"
SectionEnd
