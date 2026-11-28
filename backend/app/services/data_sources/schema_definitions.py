"""Schema definitions for MIS and LMIS database validation.

Based on actual schema evidence from D:\LAN\scratch\access-schema-current.json
Maps Access database type names to ADO type constants for validation.

ADO Type Constants Reference:
- datetime: 7, 133, 134 (Date, DBDate, DBTimeStamp)
- byte: 17 (TinyInt/Byte)
- integer: 2, 3 (SmallInt, Integer)
- long: 20 (BigInt), 3 (Integer)
- text: 8, 129, 130, 131, 200, 201, 202, 203 (BSTR, Char, WChar, Numeric, VarChar, LongVarChar, VarWChar, LongVarWChar)
- boolean: 11 (Boolean)
"""

# ADO type constants for validation
ADO_TYPES = {
    'datetime': [7, 133, 134],
    'byte': [17],
    'integer': [2, 3],
    'long': [3, 20],
    'text': [8, 129, 130, 131, 200, 201, 202, 203],
    'boolean': [11],
}


# MIS Schema: 01Client (25 columns)
MIS_01CLIENT_SCHEMA = {
    'required_columns': [
        {'name': 'RDate', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'SPoint', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Outreach', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'CCode', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'Sex', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Age', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'AgeG', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Occupation', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Marital', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Education', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Referral', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Risk', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'HIV Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Prev Supp', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'HBV Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'HCV Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Previous HIV Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Previous HCV Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Previous HBV Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'ART Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'MMT Status', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Township', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Status', 'types': ADO_TYPES['long'], 'nullable': True},
    ]
}

# MIS Schema: 02IService
MIS_02ISERVICE_SCHEMA = {
    'required_columns': [
        {'name': 'ISDate', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'CCode', 'types': ADO_TYPES['text'], 'nullable': True},
    ]
}

# MIS Schema: 05HIV
MIS_05HIV_SCHEMA = {
    'required_columns': [
        {'name': 'HIV_SDate', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'CCode', 'types': ADO_TYPES['text'], 'nullable': True},
    ]
}

# LMIS Schema: Essential (4 columns)
LMIS_ESSENTIAL_SCHEMA = {
    'required_columns': [
        {'name': 'EID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Essential Name', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'ESort', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Value Type', 'types': ADO_TYPES['long'], 'nullable': True},
    ]
}

# LMIS Schema: 2Description (8 columns)
LMIS_2DESCRIPTION_SCHEMA = {
    'required_columns': [
        {'name': 'DesID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Description', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'ExcelNo', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'CatID', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'Unit', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'Filter', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'DFilter', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'CFilter', 'types': ADO_TYPES['long'], 'nullable': True},
    ]
}

# LMIS Schema: 5Receive (13 columns)
LMIS_5RECEIVE_SCHEMA = {
    'required_columns': [
        {'name': 'ItemID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'RDate', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'From', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'FormNo', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'DesID', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'Quantity', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Expiry Date', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'UPrice', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Total Price', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Remark', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'PSite', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'SOB', 'types': ADO_TYPES['boolean'], 'nullable': True},
        {'name': 'RecType', 'types': ADO_TYPES['byte'], 'nullable': True},
    ]
}

# LMIS Schema: 6Issue (10 columns)
LMIS_6ISSUE_SCHEMA = {
    'required_columns': [
        {'name': 'IssID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'IssDate', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'IssFormNo', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'IssTo', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'ItemID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Quantity', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Remark', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'PSite', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'DesID', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'SOB', 'types': ADO_TYPES['boolean'], 'nullable': True},
    ]
}

# LMIS Schema: 7Consumption (11 columns)
LMIS_7CONSUMPTION_SCHEMA = {
    'required_columns': [
        {'name': 'CID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'ConDate', 'types': ADO_TYPES['datetime'], 'nullable': True},
        {'name': 'ItemID', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'ConQty', 'types': ADO_TYPES['long'], 'nullable': True},
        {'name': 'Remark', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'Otype', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'Location', 'types': ADO_TYPES['byte'], 'nullable': True},
        {'name': 'PSite', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'DesID', 'types': ADO_TYPES['integer'], 'nullable': True},
        {'name': 'FormNo', 'types': ADO_TYPES['text'], 'nullable': True},
        {'name': 'IsstblID', 'types': ADO_TYPES['long'], 'nullable': True},
    ]
}

# Combined schema definitions
MIS_SCHEMA = {
    '01Client': MIS_01CLIENT_SCHEMA,
    '02IService': MIS_02ISERVICE_SCHEMA,
    '05HIV': MIS_05HIV_SCHEMA,
}

LMIS_SCHEMA = {
    'Essential': LMIS_ESSENTIAL_SCHEMA,
    '2Description': LMIS_2DESCRIPTION_SCHEMA,
    '5Receive': LMIS_5RECEIVE_SCHEMA,
    '6Issue': LMIS_6ISSUE_SCHEMA,
    '7Consumption': LMIS_7CONSUMPTION_SCHEMA,
}
