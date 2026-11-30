"""Windows Automation primitives for the isolated Phase 1 ADO worker.

No Access.Application, macros, installation or registry modification.
"""
import ctypes as c
from ctypes import wintypes as w
import json
import sys
import uuid
import traceback
from datetime import datetime
from decimal import Decimal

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
auto.SafeArrayGetDim.argtypes=[c.c_void_p]
auto.SafeArrayGetDim.restype=c.c_uint32
auto.SafeArrayGetLBound.argtypes=[c.c_void_p,c.c_uint32,c.POINTER(c.c_int32)]
auto.SafeArrayGetLBound.restype=HRESULT
auto.SafeArrayGetUBound.argtypes=[c.c_void_p,c.c_uint32,c.POINTER(c.c_int32)]
auto.SafeArrayGetUBound.restype=HRESULT
auto.SafeArrayGetElement.argtypes=[c.c_void_p,c.POINTER(c.c_int32),c.c_void_p]
auto.SafeArrayGetElement.restype=HRESULT
auto.SafeArrayAccessData.argtypes=[c.c_void_p,c.POINTER(c.c_void_p)]
auto.SafeArrayAccessData.restype=HRESULT
auto.SafeArrayUnaccessData.argtypes=[c.c_void_p]
auto.SafeArrayUnaccessData.restype=HRESULT
class SYSTEMTIME(c.Structure):
    _fields_=[(name,c.c_uint16) for name in ['year','month','weekday','day','hour','minute','second','milliseconds']]
auto.VariantTimeToSystemTime.argtypes=[c.c_double,c.POINTER(SYSTEMTIME)]
auto.VariantTimeToSystemTime.restype=c.c_int
class DECIMAL(c.Structure):
    _fields_=[('reserved',c.c_uint16),('scale',c.c_ubyte),('sign',c.c_ubyte),('high',c.c_uint32),('low',c.c_uint64)]

def initialize_com():
    """Initialize COM on the current thread for ADO operations.

    Required for worker threads that use COM objects (Decision 11).
    Uses COINIT_MULTITHREADED (0x0) for background worker threads.

    Raises:
        ComFailure: If COM initialization fails
    """
    hr = ole32.CoInitializeEx(None, 0x0)  # COINIT_MULTITHREADED
    if hr < 0 and hr != -2147417850:  # Ignore RPC_E_CHANGED_MODE (already initialized)
        raise ComFailure(hr, 'COM initialization failed')

def bounds(pointer,dimension):
    low=c.c_int32();high=c.c_int32()
    if auto.SafeArrayGetLBound(pointer,dimension,c.byref(low))<0 or auto.SafeArrayGetUBound(pointer,dimension,c.byref(high))<0:
        raise ValueError('Invalid native array bounds')
    return low.value,high.value

def value_of(value):
    kind=value.vt
    if kind in (0,1): return None
    if kind==11: return bool(value.data.short)
    if kind==2: return value.data.short
    if kind in (3,22): return value.data.integer
    if kind==20: return value.data.ll
    if kind in (4,5):
        return c.cast(c.byref(value.data),c.POINTER(c.c_float)).contents.value if kind==4 else value.data.double
    if kind==6: return Decimal(value.data.ll).scaleb(-4)
    if kind==14:
        number=c.cast(c.byref(value),c.POINTER(DECIMAL)).contents
        integer=(number.high<<64)|number.low
        return Decimal((1 if number.sign & 0x80 else 0,tuple(int(digit) for digit in str(integer)),-number.scale))
    if kind==7:
        stamp=SYSTEMTIME()
        if not auto.VariantTimeToSystemTime(value.data.double,c.byref(stamp)):
            raise ValueError('Invalid native date')
        return datetime(stamp.year,stamp.month,stamp.day,stamp.hour,stamp.minute,stamp.second,stamp.milliseconds*1000)
    if kind==8: return c.wstring_at(value.data.ptr,auto.SysStringLen(value.data.ptr)) if value.data.ptr else ''
    if kind==9:
        obj=Dispatch(value.data.ptr);value.vt=0
        return obj
    if kind==0x200c:
        pointer=value.data.ptr
        if auto.SafeArrayGetDim(pointer)!=2: raise ValueError('Expected ADO two-dimensional rows')
        c0,c1=bounds(pointer,1);r0,r1=bounds(pointer,2)
        if (c1-c0+1)*(r1-r0+1)>2000000: raise ValueError('Native row limit exceeded')
        rows=[]
        for row in range(r0,r1+1):
            values=[]
            for column in range(c0,c1+1):
                element=VARIANT();indices=(c.c_int32*2)(column,row)
                if auto.SafeArrayGetElement(pointer,indices,c.byref(element))<0:
                    raise ValueError('Native array read failed')
                try: values.append(value_of(element))
                finally: auto.VariantClear(c.byref(element))
            rows.append(values)
        return rows
    if kind==0x2011:
        low,high=bounds(value.data.ptr,1);size=high-low+1
        if size>16777216: raise ValueError('Binary field limit exceeded')
        pointer=c.c_void_p()
        if auto.SafeArrayAccessData(value.data.ptr,c.byref(pointer))<0: raise ValueError('Binary field access failed')
        try: return c.string_at(pointer,size)
        finally: auto.SafeArrayUnaccessData(value.data.ptr)
    raise TypeError('Unsupported native value type: '+str(kind))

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
            return value_of(result)
        finally:
            for item in args: auto.VariantClear(c.byref(item))
            auto.VariantClear(c.byref(result))
            for pointer in [error.source,error.description,error.help]:
                if pointer: auto.SysFreeString(pointer)
    def get(self,name,*args): return self.invoke(name,*args,flags=2)
    def put(self,name,value): return self.invoke(name,value,flags=4)

