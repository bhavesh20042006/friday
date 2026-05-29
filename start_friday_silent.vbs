Set WshShell = CreateObject("WScript.Shell")
' Run the python command via the virtual environment invisibly (0 means hidden window)
' We set the working directory to the folder where this script is located
strPath = Wscript.ScriptFullName
Set objFSO = CreateObject("Scripting.FileSystemObject")
Set objFile = objFSO.GetFile(strPath)
strFolder = objFSO.GetParentFolderName(objFile) 

WshShell.CurrentDirectory = strFolder
WshShell.Run "cmd /c """".\venv\Scripts\python.exe"""" -m friday dashboard --port 5000 --host 0.0.0.0", 0, False
