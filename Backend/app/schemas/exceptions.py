from pydantic import BaseModel, computed_field

class BadRequest(BaseModel):
	error: str
	message: str

	@computed_field
	@property
	def detail(self) -> str:
		"""Alias for `message`; lets clients that read `detail` see the reason."""
		return self.message
