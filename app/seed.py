"""Explicit, non-destructive local test data initialization."""

import argparse
import secrets
from pathlib import Path

from app.auth import password_key
from app.database import connect, database_path, initialize_database


TEST_PASSWORD = "LocalTest-2026!"
ROLES = (
    ("submitter", "提交人"), ("handler", "处理人"),
    ("manager", "管理者／测试主管"), ("config_admin", "配置管理员"),
)
GROUPS = (("test-it", "测试 IT 组"), ("test-admin", "测试行政组"))
SYSTEMS = (("test-office", "测试办公系统", "test-it"), ("test-facility", "测试行政设施", "test-admin"))
# IDs stay fixed when names or display order are updated.
FORM_SYSTEMS = (
    ("it-01", "网络问题"), ("it-02", "电脑问题"), ("it-03", "软件问题"),
    ("it-04", "会议支持"), ("it-05", "IE 精益管理平台"), ("it-06", "邮箱"),
    ("it-07", "加密"), ("it-08", "BPM"), ("it-09", "共享盘"),
    ("it-10", "EHR"), ("it-11", "CRM"), ("it-12", "商旅费控"),
    ("it-13", "网盘"), ("it-14", "章鱼"), ("it-15", "BI"),
    ("it-16", "SAP-FICO"), ("it-17", "SAP-SD"), ("it-18", "SAP-MM"),
    ("it-19", "SAP-PP"), ("it-20", "非生产性SRM"), ("it-21", "生产性SRM"),
    ("it-22", "MES\\WMS"), ("it-23", "APS"), ("it-24", "QMS"),
    ("it-25", "PLM"), ("it-26", "禅道"), ("it-27", "IAM"),
)
USERS = (
    ("submitter", "测试提交人", "submitter", None),
    ("submitter_other", "另一测试提交人", "submitter", None),
    ("handler", "测试 IT 处理人", "handler", "test-it"),
    ("handler_backup", "测试 IT 备用处理人", "handler", "test-it"),
    ("handler_other", "测试行政处理人", "handler", "test-admin"),
    # Stand-ins until the real engineer list arrives; automatic dispatch chooses among the group's handlers.
    ("engineer_a", "占位工程师甲", "handler", "test-it"),
    ("engineer_b", "占位工程师乙", "handler", "test-it"),
    ("engineer_c", "占位工程师丙", "handler", "test-it"),
    ("supervisor", "测试主管", "manager", "test-it"),
    ("supervisor_admin", "测试行政主管", "manager", "test-admin"),
    ("config_admin", "测试配置管理员", "config_admin", "test-it"),
)


def seed_test_data(path) -> int:
    initialize_database(path)
    inserted = 0
    with connect(path) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.executemany("INSERT INTO roles (code, name) VALUES (?, ?) ON CONFLICT(code) DO NOTHING", ROLES)
        connection.executemany("INSERT INTO support_groups (id, name) VALUES (?, ?) ON CONFLICT(id) DO NOTHING", GROUPS)
        connection.executemany(
            "INSERT INTO service_systems (id, name, group_id) VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING", SYSTEMS,
        )
        for username, display_name, role, group_id in USERS:
            # Existing accounts retain passwords, role assignments, scopes and active state.
            if connection.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
                continue
            user_id = f"test-{username}"
            salt = secrets.token_bytes(16)
            connection.execute(
                """INSERT INTO users (id, username, display_name, password_salt, password_hash, department)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, username, display_name, salt, password_key(TEST_PASSWORD, salt), "测试部门"),
            )
            connection.execute("INSERT INTO user_roles (user_id, role) VALUES (?, 'submitter')", (user_id,))
            if role != "submitter":
                connection.execute("INSERT INTO user_roles (user_id, role) VALUES (?, ?)", (user_id, role))
            if group_id is not None:
                connection.execute(
                    "INSERT INTO user_group_scopes (user_id, role, group_id) VALUES (?, ?, ?)",
                    (user_id, role, group_id),
                )
            inserted += 1
    return inserted


def sync_form_options(path) -> int:
    """Add observed systems to an initialized test database in one transaction."""
    with connect(path) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute(
            "SELECT 1 FROM support_groups WHERE id = 'test-it' AND active = 1",
        ).fetchone() is None:
            raise ValueError("请先初始化并启用测试 IT 组")
        inserted = 0
        for system_id, name in FORM_SYSTEMS:
            inserted += connection.execute(
                "INSERT INTO service_systems (id, name, group_id) VALUES (?, ?, 'test-it') "
                "ON CONFLICT(id) DO NOTHING", (system_id, name),
            ).rowcount
        for system_id, name, group_id in SYSTEMS:
            connection.execute(
                "UPDATE service_systems SET active = 0 WHERE id = ? AND name = ? AND group_id = ?",
                (system_id, name, group_id),
            )
    return inserted


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="初始化测试账号或同步表单下拉配置")
    parser.add_argument("--database", type=Path, help="目标测试数据库路径")
    parser.add_argument("--sync-form-options", action="store_true", help="导入27个运维系统并停用原测试分类")
    args = parser.parse_args()
    path = args.database or database_path()
    if args.sync_form_options:
        count = sync_form_options(path)
        print(f"Added {count} service systems. Database: {path}")
    else:
        count = seed_test_data(path)
        print(f"Created {count} local test accounts. Database: {path}")
