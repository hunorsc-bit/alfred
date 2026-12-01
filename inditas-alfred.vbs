' Alfred inditasa konzolablak nelkul (W4.1). Argumentum: -NoWindow (csak a talca, ablak nelkul)
Set sh = CreateObject("WScript.Shell")
d = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
a = ""
If WScript.Arguments.Count > 0 Then a = " " & WScript.Arguments(0)
sh.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -Sta -WindowStyle Hidden -File """ & d & "\alfred-tray.ps1""" & a, 0, False
