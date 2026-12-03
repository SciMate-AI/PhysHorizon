"""Stable machine-readable error codes for the public interfaces."""


class ValidationError(ValueError):
    def __init__(self, code, message, path="$"):
        super().__init__(message)
        self.code = code
        self.path = path

    def to_dict(self):
        return {"code": self.code, "path": self.path, "message": str(self)}


class MissingParameter(ValidationError):
    def __init__(self, name):
        super().__init__("missing_parameter", f"An exact value is required for {name}", name)
