from services.response_service import error_payload


class RequestValidationError(Exception):
    def __init__(self, message, field_errors=None):
        super().__init__(message)
        self.message = message
        self.field_errors = field_errors or []


def validation_error_response(error):
    return error_payload(
        message=error.message,
        code='invalid_request_payload',
        details=error.field_errors,
    ), 400


def ensure_object_payload(data):
    if not isinstance(data, dict):
        raise RequestValidationError("JSON object payload required")
    return data


def validate_payload(data, schema, allow_extra=True):
    ensure_object_payload(data)

    validated = {}
    field_errors = []
    schema_keys = set(schema.keys())

    if not allow_extra:
        unexpected = [key for key in data.keys() if key not in schema_keys]
        if unexpected:
            field_errors.append({
                "field": ", ".join(sorted(unexpected)),
                "message": "Unexpected field(s) provided",
            })

    for field_name, rules in schema.items():
        required = rules.get('required', False)
        expected_type = rules.get('type')
        allow_blank = rules.get('allow_blank', True)
        enum_values = rules.get('enum')
        max_length = rules.get('max_length')

        if field_name not in data:
            if required:
                field_errors.append({
                    "field": field_name,
                    "message": "Field is required",
                })
            continue

        value = data.get(field_name)

        if expected_type == 'string':
            if not isinstance(value, str):
                field_errors.append({
                    "field": field_name,
                    "message": "Must be a string",
                })
                continue
            if not allow_blank and value.strip() == '':
                field_errors.append({
                    "field": field_name,
                    "message": "Must not be blank",
                })
                continue
            if max_length and len(value) > max_length:
                field_errors.append({
                    "field": field_name,
                    "message": f"Must be {max_length} characters or fewer",
                })
                continue

        elif expected_type == 'dict':
            if not isinstance(value, dict):
                field_errors.append({
                    "field": field_name,
                    "message": "Must be an object",
                })
                continue

        elif expected_type == 'list':
            if not isinstance(value, list):
                field_errors.append({
                    "field": field_name,
                    "message": "Must be an array",
                })
                continue

        elif expected_type == 'boolean':
            if not isinstance(value, bool):
                field_errors.append({
                    "field": field_name,
                    "message": "Must be a boolean",
                })
                continue

        if enum_values and value not in enum_values:
            field_errors.append({
                "field": field_name,
                "message": f"Must be one of: {', '.join(str(item) for item in enum_values)}",
            })
            continue

        validated[field_name] = value

    if field_errors:
        raise RequestValidationError("Invalid request payload", field_errors)

    return validated
