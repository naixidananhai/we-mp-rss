from .base import Base, Column, String, Integer, DateTime


class MpCategory(Base):
    """公众号分类模型（本地扩展，与上游解耦）

    一个分类用于把公众号按业务维度分组（如"北京"、"上海"）。
    分类与公众号的归属关系见 MpCategoryMember。
    """
    __tablename__ = 'mp_category'
    # 分类唯一标识符，主键
    id = Column(String(255), primary_key=True)
    # 分类名称（唯一）
    name = Column(String(255), unique=True, nullable=False)
    # 排序权重（越小越靠前）
    sort_order = Column(Integer, default=0)
    # 记录创建时间
    created_at = Column(DateTime)
    # 记录最后更新时间
    updated_at = Column(DateTime)


class MpCategoryMember(Base):
    """公众号-分类归属关系（本地扩展，与上游解耦）

    mp_id 作为主键：一个公众号只能出现在一行，天然保证"一个公众号属于一个分类"。
    重新绑定时会先从旧分类移除，无需手工清理。
    """
    __tablename__ = 'mp_category_member'
    # 公众号ID（对应 feeds.id），主键 -> 单选
    mp_id = Column(String(255), primary_key=True)
    # 所属分类ID（对应 mp_category.id）
    category_id = Column(String(255), nullable=False, index=True)
    # 记录创建时间
    created_at = Column(DateTime)
