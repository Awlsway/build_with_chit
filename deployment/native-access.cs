using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
public static class PhaseOneAccess {
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool LogonUser(string user,string domain,string password,int type,int provider,out IntPtr token);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr token);
 [DllImport("advapi32.dll",SetLastError=true)] static extern bool ImpersonateLoggedOnUser(IntPtr token);
 [DllImport("advapi32.dll",SetLastError=true)] static extern bool RevertToSelf();
 public static bool Denied(string user,string domain,string password,string[] files) {
  IntPtr token=IntPtr.Zero;
  if(!LogonUser(user,domain,password,2,0,out token))throw new Win32Exception(Marshal.GetLastWin32Error());
  try {
   if(!ImpersonateLoggedOnUser(token))throw new Win32Exception(Marshal.GetLastWin32Error());
   try {
    foreach(string file in files) {
     try {using(var stream=File.Open(file,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)){return false;}}
     catch(UnauthorizedAccessException) { }
    }
   } finally {if(!RevertToSelf())throw new Win32Exception(Marshal.GetLastWin32Error());}
   return true;
  } finally {if(token!=IntPtr.Zero)CloseHandle(token);}
 }
}
