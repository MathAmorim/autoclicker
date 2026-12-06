; Inno Setup Script para criar o instalador do AutoClicker Pro

[Setup]
AppId={{5E0E4632-47BA-41B0-9C3E-F29D3EF4FF9D}}
AppName=AutoClicker Pro
AppVersion=1.3.0
DefaultDirName={commonpf}\AutoClicker Pro
DefaultGroupName=AutoClicker Pro
UninstallDisplayIcon={app}\AutoClickerPro.exe
Compression=lzma2
SolidCompression=yes
OutputDir=dist
OutputBaseFilename=AutoClickerPro_Setup
SetupIconFile=icon.ico
ArchitecturesInstallIn64BitMode=x64

[Files]
Source: "dist\AutoClickerPro.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\AutoClicker Pro"; Filename: "{app}\AutoClickerPro.exe"
Name: "{commondesktop}\AutoClicker Pro"; Filename: "{app}\AutoClickerPro.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na Área de Trabalho"; GroupDescription: "Atalhos adicionais:"; Flags: unchecked
