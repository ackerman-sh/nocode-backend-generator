from flask import jsonify


def success_payload(data=None, message=None, meta=None):
    payload = {
        "success": True,
        "data": data if data is not None else {},
        "error": None,
        "meta": meta.copy() if meta else {},
    }
    if message:
        payload["meta"]["message"] = message
    return payload


def error_payload(message, code=None, details=None, data=None, meta=None):
    error = {"message": message}
    if code:
        error["code"] = code
    if details is not None:
        error["details"] = details

    return {
        "success": False,
        "data": data,
        "error": error,
        "meta": meta.copy() if meta else {},
    }


def success_response(data=None, message=None, meta=None, status=200):
    return jsonify(success_payload(data=data, message=message, meta=meta)), status


def error_response(message, status=400, code=None, details=None, data=None, meta=None):
    return jsonify(
        error_payload(
            message=message,
            code=code,
            details=details,
            data=data,
            meta=meta,
        )
    ), status
