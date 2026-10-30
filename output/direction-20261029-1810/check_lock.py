import ctypes,json,sys
from ctypes import wintypes as W
sys.stdout.reconfigure(encoding='utf-8')
class UniqueProcess(ctypes.Structure):
    _fields_=[('dwProcessId',W.DWORD),('ProcessStartTime',W.FILETIME)]
class Info(ctypes.Structure):
    _fields_=[('Process',UniqueProcess),('strAppName',W.WCHAR*256),('strServiceShortName',W.WCHAR*64),('ApplicationType',W.UINT),('AppStatus',W.ULONG),('TSSessionId',W.DWORD),('bRestartable',W.BOOL)]
rm=ctypes.WinDLL('Rstrtmgr.dll')
session=W.DWORD();key=ctypes.create_unicode_buffer(33)
status=rm.RmStartSession(ctypes.byref(session),0,key)
if status:raise ctypes.WinError(status)
try:
    names=(W.LPCWSTR*1)(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx')
    status=rm.RmRegisterResources(session,1,names,0,None,0,None)
    if status:raise ctypes.WinError(status)
    needed=W.UINT();count=W.UINT();reboot=W.DWORD()
    status=rm.RmGetList(session,ctypes.byref(needed),ctypes.byref(count),None,ctypes.byref(reboot))
    if status not in (0,234):raise ctypes.WinError(status)
    data=(Info*max(needed.value,1))();count=W.UINT(needed.value)
    status=rm.RmGetList(session,ctypes.byref(needed),ctypes.byref(count),data,ctypes.byref(reboot))
    if status:raise ctypes.WinError(status)
    print(json.dumps([{'pid':x.Process.dwProcessId,'name':x.strAppName,'type':x.ApplicationType,'restartable':bool(x.bRestartable)} for x in data[:count.value]],ensure_ascii=False))
finally:rm.RmEndSession(session)
