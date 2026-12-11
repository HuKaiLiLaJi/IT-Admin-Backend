import re
import csv
import io
from urllib.parse import urlencode
from urllib.request import Request
from unittest.mock import patch

from app.database import connect
from app.tickets import csv_text
from tests.test_tickets import TicketHTTPTestCase


class TicketExportTests(TicketHTTPTestCase):
    def export(self, token, **filters):
        request = Request(self.url + '/api/v1/tickets/export?' + urlencode(filters),
                          headers={'Authorization': f'Bearer {token}'})
        with self.opener.open(request, timeout=5) as response:
            content = response.read()
            self.assertEqual(response.status, 200)
            self.assertTrue(content.startswith(b'\xef\xbb\xbf'))
            self.assertIn('text/csv', response.headers['Content-Type'])
            self.assertIn('attachment; filename="tickets-', response.headers['Content-Disposition'])
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
            reader = csv.DictReader(io.StringIO(content.decode('utf-8-sig'), newline=''))
            rows = list(reader)
            self.assertEqual(int(response.headers['X-Export-Count']), len(rows))
            return rows, reader.fieldnames

    def test_export_requires_manager_and_authenticated_session(self):
        path = '/api/v1/tickets/export'
        self.assertEqual(self.request(path)[0], 401)
        self.assertEqual(self.request(path, token='forged')[0], 401)
        self.assertEqual(self.request(path, headers={'X-Role': 'manager'})[0], 401)
        for username in ('submitter', 'handler', 'engineer_a', 'config_admin'):
            with self.subTest(username=username):
                self.assertEqual(self.request(path, token=self.login(username))[0], 403)
        manager = self.login('supervisor')
        rows, headers = self.export(manager)
        self.assertEqual(rows, [])
        self.assertIn('工单编号', headers)
        self.assertEqual(self.request('/api/v1/auth/logout', 'POST', token=manager)[0], 204)
        self.assertEqual(self.request(path, token=manager)[0], 401)

    def test_export_scope_uses_only_manager_groups_even_with_other_roles(self):
        submitter = self.login()
        allowed = self.ticket(submitter)
        self.ticket(submitter, 'test-facility')
        manager = self.login('supervisor')
        # Own submissions and a handler scope cannot expand the export grant.
        self.ticket(manager, 'test-facility')
        with connect(self.path) as connection, connection:
            connection.execute("INSERT INTO user_roles VALUES ('test-supervisor', 'handler')")
            connection.execute("INSERT INTO user_group_scopes VALUES ('test-supervisor', 'handler', 'test-admin')")
        rows, _ = self.export(manager)
        self.assertEqual([row['工单编号'] for row in rows], [allowed['id']])
        self.assertEqual(self.export(manager, group_id='test-it')[0], rows)
        self.assertEqual(self.request('/api/v1/tickets/export?group_id=test-admin', token=manager)[0], 403)
        self.assertEqual(self.request('/api/v1/tickets/export?group_id=missing', token=manager)[0], 403)
        self.assertEqual(self.export(manager, service_system_id='test-facility')[0], [])
        with connect(self.path) as connection, connection:
            connection.execute("INSERT INTO user_group_scopes VALUES ('test-supervisor', 'manager', 'test-admin')")
        self.assertEqual(len(self.export(manager)[0]), 3)
        self.assertEqual(len(self.export(manager, group_id='test-admin')[0]), 2)

    def test_permission_changes_apply_to_existing_session(self):
        self.ticket(self.login())
        manager = self.login('supervisor')
        self.assertEqual(len(self.export(manager)[0]), 1)
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE support_groups SET active = 0 WHERE id = 'test-it'")
        self.assertEqual(self.export(manager)[0], [])
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE support_groups SET active = 1 WHERE id = 'test-it'")
            connection.execute("DELETE FROM user_group_scopes WHERE user_id = 'test-supervisor' AND role = 'manager'")
        self.assertEqual(self.export(manager)[0], [])
        with connect(self.path) as connection, connection:
            connection.execute("DELETE FROM user_roles WHERE user_id = 'test-supervisor' AND role = 'manager'")
        self.assertEqual(self.request('/api/v1/tickets/export', token=manager)[0], 403)
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE users SET active = 0 WHERE id = 'test-supervisor'")
        self.assertEqual(self.request('/api/v1/tickets/export', token=manager)[0], 401)

    def test_filters_share_list_semantics_and_export_all_matching_rows(self):
        submitter = self.login()
        tickets = [self.ticket(submitter) for _ in range(12)]
        manager = self.login('supervisor')
        rows, _ = self.export(manager, q='打印机', status='pending_assignment', service_system_id='test-office')
        self.assertEqual([row['工单编号'] for row in rows], [ticket['id'] for ticket in reversed(tickets)])
        for query in ('测试办公系统', tickets[0]['id'], '无法打印'):
            with self.subTest(query=query):
                expected = self.request('/api/v1/tickets?' + urlencode({'q': query}), token=submitter)[1]['items']
                self.assertEqual([row['工单编号'] for row in self.export(manager, q=query)[0]],
                                 [ticket['id'] for ticket in expected])
        self.assertEqual(self.export(manager, status='closed')[0], [])
        self.assertEqual(self.export(manager, q="' OR 1=1 --")[0], [])
        self.assertEqual(self.export(manager, q='%')[0], [])
        for query in ('status=invalid', 'q=' + 'x' * 201):
            self.assertEqual(self.request('/api/v1/tickets/export?' + query, token=manager)[0], 422)

    def test_csv_preserves_unicode_quotes_newlines_and_beijing_time(self):
        ticket = self.ticket(self.login())
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE tickets SET title = ?, description = ?, urgency = 'HIGH', created_at = ? WHERE id = ?",
                               ('中文, "引号"', '第一行\r\n第二行,说明', 0, ticket['id']))
        rows, _ = self.export(self.login('supervisor'))
        row = rows[0]
        self.assertEqual(row['标题'], '中文, "引号"')
        self.assertEqual(row['描述'], '第一行\r\n第二行,说明')
        self.assertEqual(row['创建时间'], '1970-01-01T08:00:00+08:00')
        self.assertEqual(row['状态'], '待分派')
        self.assertEqual(row['紧急度'], '高')
        self.assertEqual(row['当前处理人'], '')
        self.assertEqual(row['接单时间'], '')

    def test_csv_formula_values_are_exported_as_text(self):
        for value in ('=1+1', ' +SUM(1)', '-1', '@SUM(1)', '\ttext', '\rtext', '\ntext', ' \t=1'):
            with self.subTest(value=value):
                self.assertEqual(csv_text(value), "'" + value)
        self.assertEqual(csv_text(None), '')
        self.assertEqual(csv_text('正常文本'), '正常文本')
        ticket = self.ticket(self.login())
        with connect(self.path) as connection, connection:
            connection.execute('UPDATE tickets SET title = ? WHERE id = ?', ('=1+1', ticket['id']))
            connection.execute("UPDATE users SET display_name = '@人员' WHERE id = 'test-submitter'")
            connection.execute("""INSERT INTO iam_profiles (user_id, iam_user_id, employee_number, refreshed_at)
                                  VALUES ('test-submitter', 'export-test', '010591', 1)""")
        row = self.export(self.login('supervisor'))[0][0]
        self.assertEqual(row['标题'], "'=1+1")
        self.assertEqual(row['提单人'], "'@人员")
        self.assertEqual(row['提单人工号'], "'010591")

    def test_export_limit_rejects_oversized_result_and_allows_exact_limit(self):
        submitter = self.login()
        self.ticket(submitter)
        self.ticket(submitter)
        self.ticket(submitter, 'test-facility')
        manager = self.login('supervisor')
        with patch('app.tickets.EXPORT_LIMIT', 2):
            self.assertEqual(len(self.export(manager)[0]), 2)
        with patch('app.tickets.EXPORT_LIMIT', 1):
            status, error, _ = self.request('/api/v1/tickets/export', token=manager)
            self.assertEqual(status, 422)
            self.assertEqual(error['detail']['code'], 'export_limit_exceeded')
            self.assertEqual(self.export(manager, q='no matching ticket')[0], [])

    def test_legacy_uuid_exports_and_download_entry_is_available(self):
        ticket = self.ticket(self.login())
        legacy_id = '2af77124-f187-4cca-abef-23b5ab5a12e4'
        with connect(self.path) as connection, connection:
            connection.execute('BEGIN IMMEDIATE')
            connection.execute('PRAGMA defer_foreign_keys = ON')
            for table, column in (('tickets', 'id'), ('ticket_history', 'ticket_id'), ('ticket_sla', 'ticket_id'),
                                  ('ai_dispatches', 'ticket_id')):
                connection.execute(f'UPDATE {table} SET {column} = ? WHERE {column} = ?', (legacy_id, ticket['id']))
        self.assertEqual(self.export(self.login('supervisor'), q=legacy_id)[0][0]['工单编号'], legacy_id)
        with self.opener.open(self.url + '/', timeout=5) as response:
            html = response.read().decode('utf-8')
        script = ''
        for path in re.findall(r'src="(/static/assets/[^"]+\.js)"', html):
            with self.opener.open(self.url + path, timeout=5) as response:
                script += response.read().decode('utf-8')
        # The export page is registered as a manager-only route.
        self.assertIn('/api/v1/tickets/export?', script)
        self.assertIn('导出 CSV', script)
        self.assertRegex(script, r'role:\s*["`]manager["`],\s*tab:\s*["`]工单导出["`]')
