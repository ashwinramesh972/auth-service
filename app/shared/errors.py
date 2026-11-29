from werkzeug.exceptions import HTTPException

from app.shared.response import api_response


class ApiError(Exception):
    """Raised from services. Turned into a JSON response by the global handler,
    so controllers don't need their own try/except."""

    def __init__(self, message, code=400, data=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.data = data


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return api_response("error", err.message, err.data, err.code)

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return api_response("error", err.description, code=err.code)

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("unhandled error")
        return api_response("error", "Something went wrong", code=500)
