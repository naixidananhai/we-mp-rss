from typing import List, Optional
from pydantic import BaseModel


class CategoryBase(BaseModel):
    """分类基础字段"""
    name: str
    sort_order: int = 0


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(CategoryBase):
    pass


class CategoryBind(BaseModel):
    """批量绑定公众号到分类（单选语义：公众号会自动移出旧分类）"""
    mp_ids: List[str]
