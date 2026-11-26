# Generate an ephemeral identity in a caller-owned protected directory. No trust changes.
param([Parameter(Mandatory=$true)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
try {
 if(-not (Test-Path -LiteralPath $OutputDirectory -PathType Container)){throw 'Missing protected output directory'}
 if((Test-Path -LiteralPath (Join-Path $OutputDirectory 'cert.pem')) -or (Test-Path -LiteralPath (Join-Path $OutputDirectory 'key.pem'))){throw 'Refusing certificate replacement'}
 Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
public static class PhaseOneCertificate {
 static byte[] Der(int tag, byte[] data) {
  var bytes=new List<byte>(); bytes.Add((byte)tag);
  if(data.Length<128) bytes.Add((byte)data.Length);
  else {
   var length=new List<byte>(); int remaining=data.Length;
   while(remaining>0){length.Insert(0,(byte)(remaining&255));remaining>>=8;}
   bytes.Add((byte)(128+length.Count));bytes.AddRange(length);
  }
  bytes.AddRange(data);return bytes.ToArray();
 }
 static byte[] Integer(byte[] data) {
  int first=0;while(first<data.Length-1 && data[first]==0)first++;
  var value=new List<byte>();if((data[first]&128)!=0)value.Add(0);
  for(int i=first;i<data.Length;i++)value.Add(data[i]);
  return Der(2,value.ToArray());
 }
 static string Pem(string label,byte[] data) {
  string text=Convert.ToBase64String(data);var lines=new List<string>();
  lines.Add("-----BEGIN "+label+"-----");
  for(int i=0;i<text.Length;i+=64)lines.Add(text.Substring(i,Math.Min(64,text.Length-i)));
  lines.Add("-----END "+label+"-----");return String.Join("\n",lines)+"\n";
 }
 public static void Create(string directory) {
  using(var rsa=new RSACryptoServiceProvider(2048)) {
   rsa.PersistKeyInCsp=false;
   var request=new CertificateRequest("CN=LAN2 Phase1 localhost proof",rsa,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1);
   var san=new SubjectAlternativeNameBuilder();san.AddDnsName("localhost");san.AddIpAddress(System.Net.IPAddress.Parse("127.0.0.1"));
   request.CertificateExtensions.Add(san.Build());
   request.CertificateExtensions.Add(new X509BasicConstraintsExtension(false,false,0,true));
   request.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature | X509KeyUsageFlags.KeyEncipherment,true));
   var uses=new OidCollection();uses.Add(new Oid("1.3.6.1.5.5.7.3.1"));
   request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(uses,false));
   using(var cert=request.CreateSelfSigned(DateTimeOffset.Now.AddMinutes(-5),DateTimeOffset.Now.AddDays(7))) {
    var key=rsa.ExportParameters(true);var sequence=new List<byte>();
    foreach(var part in new byte[][]{new byte[]{0},key.Modulus,key.Exponent,key.D,key.P,key.Q,key.DP,key.DQ,key.InverseQ})sequence.AddRange(Integer(part));
    File.WriteAllText(Path.Combine(directory,"key.pem"),Pem("RSA PRIVATE KEY",Der(48,sequence.ToArray())));
    var raw=cert.Export(X509ContentType.Cert);
    File.WriteAllText(Path.Combine(directory,"cert.pem"),Pem("CERTIFICATE",raw));
    File.WriteAllBytes(Path.Combine(directory,"cert.cer"),raw);
   }
  }
 }
}
'@
 [PhaseOneCertificate]::Create($OutputDirectory)
 Write-Host 'Created target-only proof identity. No certificate store was changed.'
} catch {
 Write-Host 'Proof certificate generation failed. No trust change was requested.'
 exit 1
}
