"""Investigation-only Python IDispatch harness; no application integration.

Each invocation runs in a disposable process. Only read-only COUNT queries are
allowed. No Access.Application, macros, schema operations or registry writes.
"""
import ctypes as c
from ctypes import wintypes as w
import json
import sys
import uuid
import traceback

HRESULT = c.c_int32
DISPID = c.c_int32
class GUID(c.Structure):
    _fields_ = [('raw',c.c_ubyte*16)]
def guid(value):
    return GUID.from_buffer_copy(uuid.UUID(value).bytes_le)
IID_NULL = guid('00000000-0000-0000-0000-000000000000')
IID_DISPATCH = guid('00020400-0000-0000-c000-000000000046')
class RECORD(c.Structure):
    _fields_ = [('a',c.c_void_p),('b',c.c_void_p)]
class PAYLOAD(c.Union):
    _fields_ = [('ll',c.c_int64),('integer',c.c_int32),('short',c.c_int16),('double',c.c_double),('ptr',c.c_void_p),('record',RECORD)]
class VARIANT(c.Structure):
    _fields_ = [('vt',c.c_uint16),('r1',c.c_uint16),('r2',c.c_uint16),('r3',c.c_uint16),('data',PAYLOAD)]
class PARAMS(c.Structure):
    _fields_ = [('args',c.POINTER(VARIANT)),('named',c.POINTER(DISPID)),('count',c.c_uint32),('named_count',c.c_uint32)]
class EXCEPTION(c.Structure):
    _fields_ = [('code',c.c_uint16),('reserved',c.c_uint16),('source',c.c_void_p),('description',c.c_void_p),('help',c.c_void_p),('context',c.c_uint32),('reserved_ptr',c.c_void_p),('deferred',c.c_void_p),('scode',c.c_int32)]

# WinDLL plus explicit signatures: OleDLL assumes HRESULT even for BSTR-returning
# Automation allocation functions and is therefore the wrong wrapper here.
ole32=c.WinDLL('ole32')
auto=c.WinDLL('oleaut32')
ole32.CoInitializeEx.argtypes=[c.c_void_p,c.c_uint32]
ole32.CoInitializeEx.restype=HRESULT
ole32.CLSIDFromProgID.argtypes=[c.c_wchar_p,c.POINTER(GUID)]
ole32.CLSIDFromProgID.restype=HRESULT
ole32.CoCreateInstance.argtypes=[c.POINTER(GUID),c.c_void_p,c.c_uint32,c.POINTER(GUID),c.POINTER(c.c_void_p)]
ole32.CoCreateInstance.restype=HRESULT
auto.SysAllocString.argtypes=[c.c_wchar_p]
auto.SysAllocString.restype=c.c_void_p
auto.SysStringLen.argtypes=[c.c_void_p]
auto.SysStringLen.restype=c.c_uint32
auto.SysFreeString.argtypes=[c.c_void_p]
auto.VariantClear.argtypes=[c.POINTER(VARIANT)]
auto.VariantClear.restype=HRESULT

class ComFailure(Exception):
    def __init__(self,hr,description=''):
        self.hr='0x%08x' % (hr & 0xffffffff)
        lower=description.lower()
        self.flags={'passwordRejected':'valid password' in lower or 'incorrect password' in lower,
                    'isamError':'installable isam' in lower,
                    'providerUnavailable':'not registered' in lower or 'provider cannot be found' in lower,
                    'registryError':'registry' in lower,
                    'locked':'locked' in lower or 'exclusively' in lower}
        super().__init__('COM operation failed ('+self.hr+')')

class Dispatch:
    def __init__(self,pointer):
        self.pointer=c.c_void_p(pointer)
    @classmethod
    def create(cls,progid):
        ident=GUID()
        hr=ole32.CLSIDFromProgID(progid,c.byref(ident))
        if hr < 0: raise ComFailure(hr)
        pointer=c.c_void_p()
        hr=ole32.CoCreateInstance(c.byref(ident),None,1,c.byref(IID_DISPATCH),c.byref(pointer))
        if hr < 0: raise ComFailure(hr)
        return cls(pointer.value)
    def function(self,index,signature):
        table=c.cast(self.pointer,c.POINTER(c.POINTER(c.c_void_p))).contents
        return signature(table[index])
    def release(self):
        if self.pointer and self.pointer.value:
            self.function(2,c.WINFUNCTYPE(c.c_uint32,c.c_void_p))(self.pointer)
            self.pointer=c.c_void_p()
    def invoke(self,name,*values,flags=1):
        names=(c.c_wchar_p*1)(name)
        ident=DISPID()
        get_ids=self.function(5,c.WINFUNCTYPE(HRESULT,c.c_void_p,c.POINTER(GUID),c.POINTER(c.c_wchar_p),c.c_uint32,c.c_uint32,c.POINTER(DISPID)))
        hr=get_ids(self.pointer,c.byref(IID_NULL),names,1,0,c.byref(ident))
        if hr < 0: raise ComFailure(hr)
        args=(VARIANT*len(values))()
        for item,value in zip(args,reversed(values)):
            if isinstance(value,bool): item.vt=11;item.data.short=-1 if value else 0
            elif isinstance(value,int): item.vt=3;item.data.integer=value
            elif isinstance(value,str): item.vt=8;item.data.ptr=auto.SysAllocString(value)
            else: raise TypeError('Unsupported investigation argument type')
        property_id=DISPID(-3)
        params=PARAMS(args,c.pointer(property_id) if flags==4 else None,len(values),1 if flags==4 else 0)
        result=VARIANT();error=EXCEPTION();argerr=c.c_uint32()
        invoke=self.function(6,c.WINFUNCTYPE(HRESULT,c.c_void_p,DISPID,c.POINTER(GUID),c.c_uint32,c.c_uint16,c.POINTER(PARAMS),c.POINTER(VARIANT),c.POINTER(EXCEPTION),c.POINTER(c.c_uint32)))
        try:
            hr=invoke(self.pointer,ident,c.byref(IID_NULL),0,flags,c.byref(params),c.byref(result),c.byref(error),c.byref(argerr))
            if hr < 0:
                description=c.wstring_at(error.description,auto.SysStringLen(error.description)) if error.description else ''
                raise ComFailure(error.scode or hr,description)
            if result.vt==9:
                obj=Dispatch(result.data.ptr);result.vt=0
                return obj
            if result.vt in (2,11): return result.data.short
            if result.vt in (3,22): return result.data.integer
            if result.vt==8: return c.wstring_at(result.data.ptr,auto.SysStringLen(result.data.ptr))
            if result.vt in (0,1): return None
            raise TypeError('Unsupported investigation result type: '+str(result.vt))
        finally:
            for item in args: auto.VariantClear(c.byref(item))
            auto.VariantClear(c.byref(result))
            for pointer in [error.source,error.description,error.help]:
                if pointer: auto.SysFreeString(pointer)
    def get(self,name,*args): return self.invoke(name,*args,flags=2)
    def put(self,name,value): return self.invoke(name,value,flags=4)

def scalar(recordset):
    fields=recordset.get('Fields')
    try:
        field=fields.get('Item',0)
        try: return field.get('Value')
        finally: field.release()
    finally: fields.release()

def run(config):
    objects=[]
    stage='COM initialization'
    initialized=False
    try:
        hr=ole32.CoInitializeEx(None,2)
        if hr < 0: raise ComFailure(hr)
        initialized=True
        if config['method']=='ado':
            stage='create ADO connection'
            connection=Dispatch.create('ADODB.Connection');objects.append(connection)
            stage='set read-only mode'
            connection.put('Mode',1)
            connection.put('ConnectionTimeout',5)
            def quote(value): return '"'+value.replace('"','""')+'"'
            settings='Provider='+config['provider']+';Data Source='+quote(config['path'])+';Jet OLEDB:Database Password='+quote(config['password'])+';'
            stage='open read-only ADO connection'
            connection.invoke('Open',settings)
            stage='execute count'
            recordset=connection.invoke('Execute','SELECT COUNT(*) FROM ['+config['table']+']');objects.append(recordset)
        else:
            stage='create DAO engine'
            engine=Dispatch.create('DAO.DBEngine.120');objects.append(engine)
            stage='open shared read-only DAO database'
            connection=engine.invoke('OpenDatabase',config['path'],False,True,';PWD='+config['password']);objects.append(connection)
            stage='open DAO snapshot count'
            recordset=connection.invoke('OpenRecordset','SELECT COUNT(*) FROM ['+config['table']+']',4);objects.append(recordset)
        stage='read scalar count'
        count=scalar(recordset)
        if not isinstance(count,int): raise TypeError('Non-integer count')
        stage='close recordset/database'
        recordset.invoke('Close')
        connection.invoke('Close')
        return {'success':True,'rowCount':count,'stage':stage}
    except ComFailure as error:
        return {'success':False,'stage':stage,'hresult':error.hr,**error.flags}
    except Exception as error:
        # Never emit exceptions that may contain connection strings/passwords.
        return {'success':False,'stage':stage,'harnessErrorType':type(error).__name__,
                'harnessFrames':[{'function':frame.name,'line':frame.lineno} for frame in traceback.extract_tb(error.__traceback__)]}
    finally:
        for obj in reversed(objects): obj.release()
        if initialized: ole32.CoUninitialize()

if __name__=='__main__':
    config=json.loads(sys.stdin.read())
    if config.get('table') not in ('01Client','Essential') or config.get('method') not in ('ado','dao'):
        raise SystemExit('Investigation input refused')
    if c.sizeof(c.c_void_p)!=8 or c.sizeof(VARIANT)!=24:
        raise SystemExit('Unsupported investigation ABI')
    print(json.dumps(run(config)))
