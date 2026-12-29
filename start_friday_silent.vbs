Set WshShell = CreateObject("WScript.Shell")
' Launch FRIDAY's persistent watchdog supervisor completely hidden (0 = hidden window)
strPath = Wscript.ScriptFullName
Set objFSO = CreateObject("Scripting.FileSystemObject")
Set objFile = objFSO.GetFile(strPath)
strFolder = objFSO.GetParentFolderName(objFile)

WshShell.CurrentDirectory = strFolder
WshShell.Run """.\venv\Scripts\pythonw.exe"" scripts\friday_watchdog.py --port 5000 --host 0.0.0.0", 0, False
