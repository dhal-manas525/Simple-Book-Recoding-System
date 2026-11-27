"""
Models package for Book Recording System.
"""
from bson import ObjectId
from datetime import datetime

def serialize_doc(doc):
    """
    Convert MongoDB document into JSON-serializable dictionary.
    Converts ObjectId to string and datetime to ISO/formatted strings.
    """
    if doc is None:
        return None
    
    if isinstance(doc, list):
        return [serialize_doc(d) for d in doc]

    result = {}
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.strftime("%Y-%m-%d %H:%M:%S")
            # Also keep date string for easy form display
            result[f"{key}_date"] = value.strftime("%Y-%m-%d")
        elif isinstance(value, dict):
            result[key] = serialize_doc(value)
        elif isinstance(value, list):
            result[key] = [serialize_doc(item) if isinstance(item, dict) else item for item in value]
        else:
            result[key] = value
    return result
