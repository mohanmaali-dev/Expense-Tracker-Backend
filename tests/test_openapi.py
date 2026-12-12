from app.main import app


def test_openapi_contains_feature_modules() -> None:
    paths = app.openapi()["paths"]
    assert "/api/v1/auth/verify-email" in paths
    assert "/api/v1/users/me" in paths
    assert "/api/v1/personal/categories" in paths
    assert "/api/v1/personal/expenses" in paths
    assert "/api/v1/personal/summary" in paths
    assert "/api/v1/groups" in paths
    assert "/api/v1/groups/{group_id}/categories" in paths
    assert "/api/v1/groups/{group_id}/expenses" in paths
    assert "/api/v1/groups/{group_id}/balances" in paths
    assert "/api/v1/groups/{group_id}/settlements" in paths
