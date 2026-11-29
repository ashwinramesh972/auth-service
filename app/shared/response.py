from flask import jsonify


def api_response(status, message, data=None, code=200):
    """Every endpoint returns this same envelope."""
    body = {"status": status, "message": message, "data": data, "code": code}
    return jsonify(body), code
