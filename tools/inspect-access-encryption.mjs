// Investigation only: inspect encryption metadata, never export keys/passwords.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const library='D:/LAN/node_modules/mdb-reader/lib/node';
const {getJetFormat}=await import(pathToFileURL(library+'/JetFormat/index.js').href);
const {decryptRC4}=await import(pathToFileURL(library+'/crypto/index.js').href);
const {parseEncryptionDescriptor}=await import(pathToFileURL(library+'/codec-handler/handlers/office/agile/EncryptionDescriptor.js').href);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const results=[];
for(const name of ['MY6','LMY6']) {
 const file=path.join(root,'.private/inputs',name+'.accdb');
 const bytes=fs.readFileSync(file),before=sha(bytes),format=getJetFormat(bytes);
 const page=Buffer.from(bytes.subarray(0,format.pageSize));
 // Header obfuscation only, on an in-memory buffer; no file decryption/write.
 const decoded=decryptRC4(Buffer.from([0xc7,0xda,0x39,0x6b]),page.subarray(0x18,0x18+format.databaseDefinitionPage.encryptedSize));
 decoded.copy(page,0x18);
 const result={input:name,sha256:before,bytes:bytes.length,headerEngine:bytes.subarray(4,19).toString('ascii').replaceAll('\0',''),formatVersionByte:bytes[0x14],pageSize:format.pageSize,method:'read-only header metadata using existing parser; not a Microsoft certification'};
 const encrypted=!page.subarray(0x3e,0x42).every(value=>value===0);
 result.encodingKeyNonzero=encrypted;
 if(encrypted) {
  const length=page.readUInt16LE(0x299),provider=page.subarray(0x29b,0x29b+length);
  const major=provider.readUInt16LE(0),minor=provider.readUInt16LE(2);
  result.providerVersion=major+'.'+minor;
  if(major===4&&minor===4) {
   const descriptor=parseEncryptionDescriptor(provider);
   const keyDataTag=provider.subarray(8).toString('utf8').match(/<keyData\b[^>]*>/)?.[0] ?? '';
   const readAttribute=name=>keyDataTag.match(new RegExp(name+'="([^"]+)"'))?.[1];
   result.encryptionFamily='Office Agile';
   result.dataCipher=descriptor.keyData.cipher;
   result.dataKeyBits=Number(readAttribute('keyBits'));
   result.dataHash=readAttribute('hashAlgorithm');
   result.passwordKey={cipher:descriptor.passwordKeyEncryptor.cipher,keyBits:descriptor.passwordKeyEncryptor.keyBits,hash:descriptor.passwordKeyEncryptor.hash.algorithm,spinCount:descriptor.passwordKeyEncryptor.spinCount,blockSize:descriptor.passwordKeyEncryptor.blockSize};
  } else if([2,3,4].includes(major)&&minor===2) {
   const header=provider.subarray(12,12+provider.readUInt32LE(8));
   result.encryptionFamily='Office CryptoAPI header';
   result.cryptoAlgorithmId='0x'+header.readUInt32LE(8).toString(16);
   result.hashAlgorithmId='0x'+header.readUInt32LE(12).toString(16);
   result.keyBits=header.readUInt32LE(16);
   result.flags='0x'+header.readUInt32LE(0).toString(16);
  } else result.encryptionFamily='Unclassified provider; do not infer cipher';
 } else result.encryptionFamily='No Office page encryption indicated by encoding-key field';
 result.unchanged=sha(fs.readFileSync(file))===before;
 if(!result.unchanged)throw Error('Protected file changed');
 results.push(result);
}
fs.writeFileSync(path.join(root,'docs/ACCESS_ENCRYPTION_METADATA.json'),JSON.stringify(results,null,2));
console.log(JSON.stringify(results,null,2));
