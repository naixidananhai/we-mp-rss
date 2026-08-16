import uuid
from datetime import datetime

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from core.auth import get_current_user_or_ak
from core.database import get_db
from core.models.feed import Feed
from core.models.mp_category import MpCategory as MpCategoryModel
from core.models.mp_category import MpCategoryMember as MpCategoryMemberModel
from schemas.categories import CategoryBind, CategoryCreate, CategoryUpdate
from .base import error_response, success_response

# 公众号分类管理API路由（本地扩展，与上游解耦）
# 分类用于给公众号做业务分组（如"北京"、"上海"），
# 仅影响前端筛选，不改变任何上游数据模型与接口。
router = APIRouter(prefix="/categories", tags=["公众号分类"])

UNCATEGORIZED_CATEGORY_ID = "__uncategorized__"


def _to_dict(cat: MpCategoryModel, mp_count: int = 0):
    return {
        "id": cat.id,
        "name": cat.name,
        "sort_order": cat.sort_order or 0,
        "mp_count": mp_count,
        "created_at": cat.created_at,
        "updated_at": cat.updated_at,
    }


def _to_mp_dict(feed, category_id: Optional[str] = None, category_name: Optional[str] = None):
    return {
        "id": feed.id,
        "mp_id": feed.id,
        "mp_name": feed.mp_name,
        "mp_cover": feed.mp_cover,
        "mp_intro": feed.mp_intro,
        "status": feed.status,
        "created_at": feed.created_at.isoformat() if feed.created_at else None,
        "category_id": category_id,
        "category_name": category_name,
    }


@router.get("", summary="获取分类列表", description="获取所有公众号分类，每个分类附带公众号数量")
async def get_categories(db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    categories = (
        db.query(MpCategoryModel)
        .order_by(MpCategoryModel.sort_order.asc(), MpCategoryModel.created_at.asc())
        .all()
    )
    # 统计每个分类下的公众号数量
    count_map = dict(
        db.query(MpCategoryMemberModel.category_id, func.count(MpCategoryMemberModel.mp_id))
        .group_by(MpCategoryMemberModel.category_id)
        .all()
    )
    data = [_to_dict(c, count_map.get(c.id, 0)) for c in categories]
    return success_response(data={"list": data, "total": len(data)})


@router.get("/mps", summary="获取带分类信息的公众号列表")
async def get_categorized_mps(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    kw: str = Query(""),
    status: Optional[int] = Query(None, description="状态筛选: 1=启用, 0=停用, 不传=全部"),
    category_id: Optional[str] = Query(None, description="分类ID；__uncategorized__表示未分类"),
    db: Session = Depends(get_db),
    cur_user: dict = Depends(get_current_user_or_ak),
):
    """本地分类扩展接口，不修改上游 /wx/mps 接口。"""
    from core.models.feed import FEATURED_MP_ID, Feed

    query = (
        db.query(Feed, MpCategoryMemberModel.category_id, MpCategoryModel.name)
        .outerjoin(MpCategoryMemberModel, Feed.id == MpCategoryMemberModel.mp_id)
        .outerjoin(MpCategoryModel, MpCategoryModel.id == MpCategoryMemberModel.category_id)
        .filter(Feed.id != FEATURED_MP_ID)
    )
    if kw:
        query = query.filter(Feed.mp_name.ilike(f"%{kw}%"))
    if status is not None:
        query = query.filter(Feed.status == status)
    if category_id == UNCATEGORIZED_CATEGORY_ID:
        query = query.filter(MpCategoryMemberModel.mp_id.is_(None))
    elif category_id:
        query = query.filter(MpCategoryMemberModel.category_id == category_id)

    total = query.count()
    rows = query.order_by(Feed.created_at.desc()).limit(limit).offset(offset).all()
    data = [_to_mp_dict(feed, row_category_id, row_category_name) for feed, row_category_id, row_category_name in rows]
    return success_response(data={"list": data, "total": total, "page": {"limit": limit, "offset": offset}})


@router.post("", summary="创建分类", description="创建一个新的公众号分类")
async def create_category(cat: CategoryCreate, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    try:
        exists = db.query(MpCategoryModel).filter(MpCategoryModel.name == cat.name).first()
        if exists:
            return error_response(code=400, message="分类名称已存在")
        db_cat = MpCategoryModel(
            id=str(uuid.uuid4()),
            name=cat.name.strip(),
            sort_order=cat.sort_order or 0,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        db.add(db_cat)
        db.commit()
        db.refresh(db_cat)
        return success_response(data=_to_dict(db_cat))
    except Exception as e:
        from core.print import print_error
        print_error(e)
        return error_response(code=500, message=str(e))


@router.get("/{category_id}", summary="获取分类详情", description="根据分类ID获取分类信息（含公众号数量）")
async def get_category(category_id: str, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    cat = db.query(MpCategoryModel).filter(MpCategoryModel.id == category_id).first()
    if not cat:
        return error_response(code=404, message="分类不存在")
    mp_count = (
        db.query(func.count(MpCategoryMemberModel.mp_id))
        .filter(MpCategoryMemberModel.category_id == category_id)
        .scalar()
        or 0
    )
    return success_response(data=_to_dict(cat, mp_count))


@router.put("/{category_id}", summary="更新分类", description="根据分类ID更新分类名称与排序")
async def update_category(category_id: str, cat: CategoryUpdate, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    try:
        db_cat = db.query(MpCategoryModel).filter(MpCategoryModel.id == category_id).first()
        if not db_cat:
            return error_response(code=404, message="分类不存在")
        exists = (
            db.query(MpCategoryModel)
            .filter(MpCategoryModel.name == cat.name.strip(), MpCategoryModel.id != category_id)
            .first()
        )
        if exists:
            return error_response(code=400, message="分类名称已存在")
        db_cat.name = cat.name.strip()
        db_cat.sort_order = cat.sort_order or 0
        db_cat.updated_at = datetime.now()
        db.commit()
        db.refresh(db_cat)
        return success_response(data=_to_dict(db_cat))
    except Exception as e:
        from core.print import print_error
        print_error(e)
        return error_response(code=500, message=str(e))


@router.delete("/{category_id}", summary="删除分类", description="根据分类ID删除分类及其归属关系")
async def delete_category(category_id: str, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    try:
        db_cat = db.query(MpCategoryModel).filter(MpCategoryModel.id == category_id).first()
        if not db_cat:
            return error_response(code=404, message="分类不存在")
        # 先清理归属关系，再删分类
        db.query(MpCategoryMemberModel).filter(MpCategoryMemberModel.category_id == category_id).delete()
        db.delete(db_cat)
        db.commit()
        return success_response(message="分类删除成功")
    except Exception as e:
        from core.print import print_error
        print_error(e)
        return error_response(code=500, message=str(e))


@router.get("/{category_id}/mps", summary="获取分类下的公众号", description="返回该分类下所有公众号（对齐 /mps 接口字段）")
async def get_category_mps(category_id: str, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    members = (
        db.query(MpCategoryMemberModel)
        .filter(MpCategoryMemberModel.category_id == category_id)
        .all()
    )
    mp_ids = [m.mp_id for m in members]
    if not mp_ids:
        return success_response(data=[])
    feeds = db.query(Feed).filter(Feed.id.in_(mp_ids)).all()
    feed_map = {f.id: f for f in feeds}
    data = []
    for m in members:
        feed = feed_map.get(m.mp_id)
        data.append({
            "id": m.mp_id,
            "mp_id": m.mp_id,
            "mp_name": feed.mp_name if feed else "",
            "mp_cover": feed.mp_cover if feed else "",
            "mp_intro": feed.mp_intro if feed else "",
            "status": feed.status if feed else 0,
            "category_id": m.category_id,
        })
    return success_response(data=data)


@router.put("/{category_id}/mps", summary="批量绑定公众号", description="把一批公众号绑定到该分类（单选：公众号会自动从原分类移出）")
async def bind_category_mps(category_id: str, body: CategoryBind, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    try:
        db_cat = db.query(MpCategoryModel).filter(MpCategoryModel.id == category_id).first()
        if not db_cat:
            return error_response(code=404, message="分类不存在")
        mp_ids = list(dict.fromkeys(body.mp_ids))  # 去重
        if not mp_ids:
            return error_response(code=400, message="请至少选择一个公众号")
        now = datetime.now()
        for mp_id in mp_ids:
            # 单选语义：先从旧分类移除
            old = (
                db.query(MpCategoryMemberModel)
                .filter(MpCategoryMemberModel.mp_id == mp_id)
                .all()
            )
            for o in old:
                if o.category_id != category_id:
                    db.delete(o)
            # 绑定到当前分类（幂等：已在此分类则跳过）
            exists = (
                db.query(MpCategoryMemberModel)
                .filter(
                    MpCategoryMemberModel.mp_id == mp_id,
                    MpCategoryMemberModel.category_id == category_id,
                )
                .first()
            )
            if not exists:
                db.add(MpCategoryMemberModel(mp_id=mp_id, category_id=category_id, created_at=now))
        db.commit()
        return success_response(message="绑定成功")
    except Exception as e:
        from core.print import print_error
        print_error(e)
        return error_response(code=500, message=str(e))


@router.delete("/{category_id}/mps/{mp_id}", summary="解绑公众号", description="把单个公众号从该分类移除")
async def unbind_category_mp(category_id: str, mp_id: str, db: Session = Depends(get_db), cur_user: dict = Depends(get_current_user_or_ak)):
    try:
        member = (
            db.query(MpCategoryMemberModel)
            .filter(
                MpCategoryMemberModel.mp_id == mp_id,
                MpCategoryMemberModel.category_id == category_id,
            )
            .first()
        )
        if not member:
            return error_response(code=404, message="该公众号不在此分类")
        db.delete(member)
        db.commit()
        return success_response(message="解绑成功")
    except Exception as e:
        from core.print import print_error
        print_error(e)
        return error_response(code=500, message=str(e))
