from app.schemas.exceptions import BadRequest
from fastapi.responses import JSONResponse

class BadRequestException(Exception):
	def __init__(self, *, status_code: int = 400, error: str, message: str):
		self.status_code = status_code
		self.error = error
		self.message = message

	def response_content(self) -> BadRequest:
		return BadRequest(error=self.error, message=self.message)

	def response(self) -> JSONResponse:
		return JSONResponse(
			status_code=self.status_code,
			content=self.response_content().model_dump(),
		)

class EntityNotFoundException(BadRequestException):
    def __init__(self, entity_name: str, entity_id: int):
        super().__init__(
            status_code=404,
            error="entity_not_found",
            message="Not found: " + entity_name + " with id=" + str(entity_id),
        )

class UnprocessableContentException(BadRequestException):
    def __init__(self, error: str, message: str):
        super().__init__(
            status_code=422,
            error=error,
            message=message,
        )

class InvalidOperationException(BadRequestException):
    def __init__(self, restricted_action: str):
        super().__init__(
            status_code=400,
            error="invalid_operation",
            message=restricted_action,
        )