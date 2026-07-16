from pydantic import BaseModel


class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def get_pagination_params(page: int = 1, page_size: int = 20) -> PaginationParams:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)  # cap to prevent someone requesting page_size=100000
    return PaginationParams(page=page, page_size=page_size)