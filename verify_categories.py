# -*- coding: utf-8 -*-
"""验证公众号分类管理接口，不创建公众号或触发抓取任务。"""
import os
import sys
import uuid
from typing import Any

import requests


API_BASE = os.getenv("WERSS_API_BASE", "http://127.0.0.1:8001/api/v1/wx").rstrip("/")
USERNAME = os.getenv("WERSS_USERNAME", "")
PASSWORD = os.getenv("WERSS_PASSWORD", "")
TIMEOUT = float(os.getenv("WERSS_HTTP_TIMEOUT", "10"))
TEST_PREFIX = os.getenv("WERSS_CATEGORY_TEST_PREFIX", f"qianyi-{uuid.uuid4().hex[:8]}")


def _payload(response: requests.Response) -> Any:
    response.raise_for_status()
    body = response.json()
    if isinstance(body, dict) and body.get("code", 0) != 0:
        raise RuntimeError(f"API 返回错误: {body}")
    return body.get("data") if isinstance(body, dict) else body


def _request(session: requests.Session, method: str, path: str, **kwargs: Any) -> Any:
    response = session.request(method, f"{API_BASE}{path}", timeout=TIMEOUT, **kwargs)
    return _payload(response)


def _category_by_name(categories: list[dict[str, Any]], name: str) -> dict[str, Any]:
    category = next((item for item in categories if item.get("name") == name), None)
    if not category:
        raise AssertionError(f"找不到测试分类: {name}")
    return category


def _count_categories(session: requests.Session) -> dict[str, dict[str, Any]]:
    data = _request(session, "GET", "/categories") or {}
    categories = data.get("list", []) if isinstance(data, dict) else data
    return {item["name"]: item for item in categories}


def _assert_count(session: requests.Session, category_id: str, expected: int) -> None:
    categories = _count_categories(session)
    category = next((item for item in categories.values() if item.get("id") == category_id), None)
    actual = category.get("mp_count") if category else None
    if actual != expected:
        raise AssertionError(f"分类 {category_id} 的公众号数量应为 {expected}，实际为 {actual}")


def main() -> None:
    names = [f"{TEST_PREFIX}-北京", f"{TEST_PREFIX}-上海"]
    created_ids: list[str] = []

    with requests.Session() as session:
        print("=== 1. 登录 ===")
        if not USERNAME or not PASSWORD:
            raise RuntimeError("请通过 WERSS_USERNAME 和 WERSS_PASSWORD 提供测试账号")
        login_data = _request(
            session,
            "POST",
            "/auth/login",
            data={"username": USERNAME, "password": PASSWORD},
        ) or {}
        token = login_data.get("access_token")
        if not token:
            raise AssertionError("登录响应中没有 access_token")
        session.headers.update({"Authorization": f"Bearer {token}"})
        print(f"  API: {API_BASE}")

        try:
            print("=== 2. 创建唯一测试分类 ===")
            for name in names:
                category = _request(
                    session,
                    "POST",
                    "/categories",
                    json={"name": name, "sort_order": 0},
                )
                created_ids.append(category["id"])
                print(f"  创建 {name}: {category['id']}")

            print("=== 3. 验证分类列表响应结构 ===")
            categories = _count_categories(session)
            beijing = _category_by_name(list(categories.values()), names[0])
            shanghai = _category_by_name(list(categories.values()), names[1])
            _assert_count(session, beijing["id"], 0)
            _assert_count(session, shanghai["id"], 0)

            print("=== 4. 绑定测试公众号关系（不创建 Feed） ===")
            _request(
                session,
                "PUT",
                f"/categories/{beijing['id']}/mps",
                json={"mp_ids": ["qianyi_test_mp_a", "qianyi_test_mp_b"]},
            )
            _assert_count(session, beijing["id"], 2)

            _request(
                session,
                "PUT",
                f"/categories/{shanghai['id']}/mps",
                json={"mp_ids": ["qianyi_test_mp_c"]},
            )
            _assert_count(session, shanghai["id"], 1)

            print("=== 5. 验证单分类归属语义 ===")
            _request(
                session,
                "PUT",
                f"/categories/{shanghai['id']}/mps",
                json={"mp_ids": ["qianyi_test_mp_a"]},
            )
            _assert_count(session, beijing["id"], 1)
            _assert_count(session, shanghai["id"], 2)

            print("=== 6. 验证解绑和重命名 ===")
            _request(
                session,
                "DELETE",
                f"/categories/{beijing['id']}/mps/qianyi_test_mp_b",
            )
            _assert_count(session, beijing["id"], 0)
            _request(
                session,
                "PUT",
                f"/categories/{beijing['id']}",
                json={"name": f"{TEST_PREFIX}-北京-改名", "sort_order": 1},
            )
            print("  分类绑定、单选迁移、解绑和重命名均通过")
        finally:
            print("=== 7. 清理测试分类 ===")
            for category_id in reversed(created_ids):
                try:
                    _request(session, "DELETE", f"/categories/{category_id}")
                    print(f"  删除 {category_id}: OK")
                except Exception as error:
                    print(f"  [cleanup error] {category_id}: {error}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"[ERROR] {type(error).__name__}: {error}", file=sys.stderr)
        sys.exit(1)
