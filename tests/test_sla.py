import sqlite3
from unittest.mock import patch

from app.database import connect, initialize_database
from app.sla import load_policy
from tests.test_tickets import TicketHTTPTestCase


class SLATests(TicketHTTPTestCase):
    def setUp(self):
        super().setUp()
        self.submitter = self.login()
        self.manager = self.login('supervisor')
        self.handler = self.login('handler')
        self.backup = self.login('handler_backup')
        self.clock_patch = patch('app.tickets.time')
        self.clock = self.clock_patch.start()
        self.addCleanup(self.clock_patch.stop)
        self.start = 1800000000
        self.at(0)

    def at(self, seconds):
        self.clock.time.return_value = self.start + seconds

    def create(self, **fields):
        conversation = self.conversation(self.submitter)
        status, ticket, _ = self.request(f'/api/v1/conversations/{conversation}/ticket', 'POST', {
            'service_system_id': 'test-office', 'title': 'SLA测试', 'description': '连续计时', **fields,
        }, self.submitter)
        self.assertEqual(status, 201, ticket)
        return ticket

    def action(self, ticket, action, token, **fields):
        status, result, _ = self.request(f"/api/v1/tickets/{ticket['id']}/{action}", 'POST', {
            'expected_version': ticket['version'], **fields,
        }, token)
        self.assertEqual(status, 200, result)
        return result

    def sla(self, ticket):
        status, result, _ = self.request(f"/api/v1/tickets/{ticket['id']}/sla", token=self.submitter)
        self.assertEqual(status, 200, result)
        return result

    def test_four_levels_defaults_legacy_aliases_and_visibility(self):
        for urgency, response, resolution in (
            ('MORE_HIGH', 900, 14400), ('HIGH', 3600, 28800),
            ('MEDIUM', 28800, 86400), ('LOW', 86400, 259200),
        ):
            ticket = self.create(urgency=urgency)
            self.assertEqual(ticket['urgency'], urgency)
            sla = self.sla(ticket)
            self.assertEqual(sla['response']['limit_seconds'], response)
            self.assertEqual(sla['resolution']['limit_seconds'], resolution)
            self.assertEqual(sla['calendar'], '24x7')
        self.assertEqual(self.create()['urgency'], 'MEDIUM')
        self.assertEqual(self.create(priority='P1')['urgency'], 'MORE_HIGH')
        self.assertEqual(self.create(priority='P3')['urgency'], 'MEDIUM')
        url = f"/api/v1/tickets/{ticket['id']}/sla"
        self.assertEqual(self.request(url)[0], 401)
        self.assertEqual(self.request(url, token=self.login('submitter_other'))[0], 404)
        conversation = self.conversation(self.submitter)
        for fields in ({'urgency': 'P1'}, {'urgency': '高'}):
            self.assertEqual(self.request(f'/api/v1/conversations/{conversation}/ticket', 'POST', {
                'service_system_id': 'test-office', 'title': '无效', 'description': '测试', **fields,
            }, self.submitter)[0], 422)

    def test_response_deadline_reassignment_and_restart(self):
        ticket = self.create(urgency='MORE_HIGH')
        self.at(900)
        self.assertFalse(self.sla(ticket)['response']['breached'])
        self.at(901)
        self.assertTrue(self.sla(ticket)['response']['breached'])
        ticket = self.action(ticket, 'assignments', self.manager, assignee_id='test-handler')
        self.at(1100)
        ticket = self.action(ticket, 'accept', self.handler)
        self.at(1200)
        ticket = self.action(ticket, 'reassignments', self.manager,
                             assignee_id='test-handler_backup', reason='交接')
        self.assertEqual(self.request(f"/api/v1/tickets/{ticket['id']}/sla", token=self.handler)[0], 404)
        self.at(1300)
        ticket = self.action(ticket, 'accept', self.backup)
        before = self.sla(ticket)
        self.assertEqual(before['first_response_at'], self.start + 1100)
        self.assertEqual(before['response']['elapsed_seconds'], 1100)
        self.assertEqual(before['resolution']['elapsed_seconds'], 1300)
        self.stop_server()
        self.start_server()
        self.assertEqual(self.sla(ticket), before)

    def test_confirmation_pause_resume_and_multiple_results(self):
        ticket = self.create()
        ticket = self.action(ticket, 'assignments', self.manager, assignee_id='test-handler')
        self.at(10)
        ticket = self.action(ticket, 'accept', self.handler)
        self.at(60)
        ticket = self.action(ticket, 'results', self.handler, result='请验证')
        self.at(100000)
        paused = self.sla(ticket)['resolution']
        self.assertEqual((paused['state'], paused['elapsed_seconds'], paused['deadline_at']), ('paused', 60, None))
        self.assertFalse(paused['breached'])
        ticket = self.action(ticket, 'confirmations', self.submitter, result_round=1, outcome='unresolved')
        self.at(100200)
        self.assertEqual(self.sla(ticket)['resolution']['elapsed_seconds'], 260)
        ticket = self.action(ticket, 'results', self.handler, result='再次修复')
        self.at(200000)
        ticket = self.action(ticket, 'confirmations', self.submitter, result_round=2, outcome='resolved')
        self.at(300000)
        finished = self.sla(ticket)['resolution']
        self.assertEqual((finished['state'], finished['elapsed_seconds']), ('completed', 260))

    def test_cancellation_freezes_overdue_clocks_and_policy_is_snapshotted(self):
        ticket = self.create(urgency='MORE_HIGH')
        with patch.dict(load_policy()['MORE_HIGH'], response_minutes=1, resolution_hours=1):
            new = self.create(urgency='MORE_HIGH')
            self.assertEqual(self.sla(new)['response']['limit_seconds'], 60)
        self.assertEqual(self.sla(ticket)['response']['limit_seconds'], 900)
        self.at(15000)
        ticket = self.action(ticket, 'cancel', self.submitter, reason='取消')
        self.at(30000)
        sla = self.sla(ticket)
        for name in ('response', 'resolution'):
            self.assertEqual(sla[name]['state'], 'cancelled')
            self.assertEqual(sla[name]['elapsed_seconds'], 15000)
            self.assertTrue(sla[name]['breached'])

    def test_failed_action_rolls_back_sla_and_ticket_together(self):
        ticket = self.create()
        ticket = self.action(ticket, 'assignments', self.manager, assignee_id='test-handler')
        with connect(self.path) as connection, connection:
            original = dict(connection.execute('SELECT * FROM ticket_sla').fetchone())
            connection.execute("""CREATE TRIGGER reject_accept BEFORE INSERT ON ticket_history
                WHEN NEW.action = 'accepted' BEGIN SELECT * FROM missing_sla_table; END""")
        self.at(100)
        self.assertEqual(self.request(f"/api/v1/tickets/{ticket['id']}/accept", 'POST', {
            'expected_version': ticket['version'],
        }, self.handler)[0], 503)
        with connect(self.path) as connection, connection:
            self.assertEqual(dict(connection.execute('SELECT * FROM ticket_sla').fetchone()), original)
            self.assertEqual(connection.execute('SELECT version FROM tickets').fetchone()[0], ticket['version'])
            connection.execute('DROP TRIGGER reject_accept')
        self.action(ticket, 'accept', self.handler)
        self.assertEqual(self.sla(ticket)['first_response_at'], self.start + 100)

    def test_v8_migration_is_atomic_and_leaves_old_tickets_without_sla(self):
        ticket = self.create(priority='P1')
        self.stop_server()
        with connect(self.path) as connection, connection:
            connection.execute('ALTER TABLE tickets DROP COLUMN urgency')
            for table in ('ticket_evaluations', 'evaluation_history'):
                connection.execute(f'ALTER TABLE {table} DROP COLUMN stars')
            connection.execute('DROP TABLE login_tickets')
            connection.execute('DROP TABLE wecom_identities')
            connection.execute('DROP TABLE notifications')
            connection.execute('DROP TABLE ai_dispatches')
            connection.execute('DROP TABLE wecom_employee_numbers')
            connection.execute("DELETE FROM users WHERE id = 'system'")
            connection.execute('PRAGMA user_version = 8')
        with self.assertRaises(sqlite3.OperationalError):
            initialize_database(self.path)
        with connect(self.path) as connection, connection:
            self.assertEqual(connection.execute('PRAGMA user_version').fetchone()[0], 8)
            self.assertNotIn('urgency', [row[1] for row in connection.execute('PRAGMA table_info(tickets)')])
            connection.execute('DROP TABLE ticket_sla')
        initialize_database(self.path)
        initialize_database(self.path)
        self.start_server()
        self.assertEqual(self.request(f"/api/v1/tickets/{ticket['id']}", token=self.submitter)[1]['urgency'], 'MORE_HIGH')
        self.assertEqual(self.sla(ticket), {'enabled': False})
