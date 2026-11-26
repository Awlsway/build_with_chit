// Native account-right/profile operations. Merely loading this type changes nothing.
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
public static class PhaseOneAccount {
 [StructLayout(LayoutKind.Sequential)] struct Attributes {
  public uint Length; public IntPtr RootDirectory; public IntPtr ObjectName;
  public uint Flags; public IntPtr SecurityDescriptor; public IntPtr SecurityQualityOfService;
 }
 [StructLayout(LayoutKind.Sequential)] struct UnicodeString {
  public ushort Length; public ushort MaximumLength; public IntPtr Buffer;
 }
 [DllImport("advapi32.dll")] static extern uint LsaOpenPolicy(IntPtr name,ref Attributes attributes,uint access,out IntPtr policy);
 [DllImport("advapi32.dll")] static extern uint LsaAddAccountRights(IntPtr policy,IntPtr sid,UnicodeString[] rights,uint count);
 [DllImport("advapi32.dll")] static extern uint LsaRemoveAccountRights(IntPtr policy,IntPtr sid,bool all,UnicodeString[] rights,uint count);
 [DllImport("advapi32.dll")] static extern uint LsaNtStatusToWinError(uint status);
 [DllImport("advapi32.dll")] static extern uint LsaClose(IntPtr policy);
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool ConvertStringSidToSid(string text,out IntPtr sid);
 [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr pointer);
 [DllImport("userenv.dll",CharSet=CharSet.Unicode)] static extern int CreateProfile(string sid,string username,[Out] StringBuilder path,uint length);
 [DllImport("userenv.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool DeleteProfile(string sid,string path,string computer);
 public static void ServiceRight(string sidText,bool add) {
  IntPtr policy=IntPtr.Zero,sid=IntPtr.Zero,buffer=IntPtr.Zero;
  try {
   if(!ConvertStringSidToSid(sidText,out sid))throw new Win32Exception(Marshal.GetLastWin32Error());
   var attributes=new Attributes();attributes.Length=(uint)Marshal.SizeOf(typeof(Attributes));
   uint status=LsaOpenPolicy(IntPtr.Zero,ref attributes,0x810,out policy);
   if(status!=0)throw new Win32Exception((int)LsaNtStatusToWinError(status));
   string text="SeServiceLogonRight";buffer=Marshal.StringToHGlobalUni(text);
   var right=new UnicodeString();right.Length=(ushort)(text.Length*2);right.MaximumLength=(ushort)((text.Length+1)*2);right.Buffer=buffer;
   status=add?LsaAddAccountRights(policy,sid,new[]{right},1):LsaRemoveAccountRights(policy,sid,false,new[]{right},1);
   if(status!=0 && !(!add && status==0xC0000034))throw new Win32Exception((int)LsaNtStatusToWinError(status));
  } finally {if(buffer!=IntPtr.Zero)Marshal.FreeHGlobal(buffer);if(sid!=IntPtr.Zero)LocalFree(sid);if(policy!=IntPtr.Zero)LsaClose(policy);}
 }
 public static string Create(string sid,string username) {
  // This userenv/RPC boundary uses MAX_PATH, not an arbitrarily enlarged buffer.
  const int ProfilePathCapacity=260;
  var path=new StringBuilder(ProfilePathCapacity);
  int status=CreateProfile(sid,username,path,(uint)path.Capacity);
  if(status!=0)Marshal.ThrowExceptionForHR(status);return path.ToString();
 }
 public static void RemoveProfile(string sid,string expectedPath) {
  // The PowerShell caller verifies the registry SID/path and owned user first.
  if(!DeleteProfile(sid,null,null))throw new Win32Exception(Marshal.GetLastWin32Error());
 }
}
