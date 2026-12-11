import datetime
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from ninja_jwt.tokens import RefreshToken

from user.models import CustomUser
from django.utils import timezone

from .models import BlackListIP, BlackListURL, CtiLog, validate_attack_datetime

BISHKEK = ZoneInfo('Asia/Bishkek')


def dt(year, month=1, day=1, hour=0, minute=0):
    """Дата и время атаки по Бишкеку."""
    return datetime.datetime(year, month, day, hour, minute, tzinfo=BISHKEK)


class AttackDatetimeValidatorTests(TestCase):
    def test_accepts_past_and_now(self):
        validate_attack_datetime(dt(1900))
        validate_attack_datetime(timezone.now())

    def test_rejects_out_of_range(self):
        for value in (dt(1899, 12, 31, 23, 59), timezone.now() + datetime.timedelta(hours=1)):
            with self.assertRaises(ValidationError):
                validate_attack_datetime(value)


class BlackListIpApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        BlackListIP.objects.create(ip_source='8.8.8.8', attack_date=dt(2020), country_source='USA')
        BlackListIP.objects.create(ip_source='1.1.1.1', attack_date=dt(2021), country_source='Germany')
        BlackListIP.objects.create(ip_source='9.9.9.9', attack_date=dt(2022), country_source='USA')

    def test_list_ordered_newest_first(self):
        data = self.client.get('/api/cti/black-list-ip').json()
        self.assertEqual(data['total'], 3)
        self.assertEqual([r['ip_source'] for r in data['result']], ['9.9.9.9', '1.1.1.1', '8.8.8.8'])

    def test_search_by_country(self):
        data = self.client.get('/api/cti/black-list-ip', {'search': 'usa'}).json()
        self.assertEqual(data['total'], 2)

    def test_search_by_ip_or_year(self):
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '8.8'}).json()['total'], 1)
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '2021'}).json()['total'], 1)

    def test_search_by_full_date(self):
        BlackListIP.objects.create(ip_source='3.3.3.3', country_source='X', attack_date=dt(2021, 3, 8, 10, 0))
        data = self.client.get('/api/cti/black-list-ip', {'search': '08.03.2021'}).json()
        self.assertEqual([r['ip_source'] for r in data['result']], ['3.3.3.3'])
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '2021-03-08'}).json()['total'], 1)

    def test_full_date_search_uses_local_time(self):
        # 14.06.2023 20:00 UTC — по Бишкеку уже 15.06.2023 02:00
        BlackListIP.objects.create(
            ip_source='2.2.2.2', country_source='X',
            attack_date=datetime.datetime(2023, 6, 14, 20, 0, tzinfo=datetime.timezone.utc),
        )
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '15.06.2023'}).json()['total'], 1)
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '14.06.2023'}).json()['total'], 0)

    def test_year_search_uses_local_time(self):
        # 31.12.2019 23:30 UTC — это уже 2020 год по Бишкеку (UTC+6)
        BlackListIP.objects.create(
            ip_source='4.4.4.4', country_source='X',
            attack_date=datetime.datetime(2019, 12, 31, 23, 30, tzinfo=datetime.timezone.utc),
        )
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '2020'}).json()['total'], 2)
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'search': '2019'}).json()['total'], 0)

    def test_pagination(self):
        data = self.client.get('/api/cti/black-list-ip', {'limit': 1, 'offset': 1}).json()
        self.assertEqual(data['total'], 3)
        self.assertEqual([r['ip_source'] for r in data['result']], ['1.1.1.1'])

    def test_negative_pagination_rejected(self):
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'offset': -1}).status_code, 422)
        self.assertEqual(self.client.get('/api/cti/black-list-ip', {'limit': -1}).status_code, 422)

    def test_csv_returns_all_rows_by_default(self):
        for i in range(15):
            BlackListIP.objects.create(ip_source=f'10.0.0.{i}', attack_date=dt(2020), country_source='X')
        response = self.client.get('/api/cti/black-list-ip-csv')
        self.assertEqual(response.status_code, 200)
        lines = response.content.decode('utf-8-sig').strip().splitlines()
        self.assertEqual(lines[0], '"IP"')
        self.assertEqual(len(lines) - 1, 18)


class BlackListUrlApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2020))
        BlackListURL.objects.create(url_source='http://bad.example', attack_date=dt(2023, 6, 15, 18, 45))

    def test_search_by_year_and_url(self):
        self.assertEqual(self.client.get('/api/cti/black-list-url', {'search': '2023'}).json()['total'], 1)
        self.assertEqual(self.client.get('/api/cti/black-list-url', {'search': 'EVIL'}).json()['total'], 1)

    def test_search_by_full_date(self):
        for query in ('15.06.2023', '15.6.2023', '2023-06-15'):
            data = self.client.get('/api/cti/black-list-url', {'search': query}).json()
            self.assertEqual([r['url_source'] for r in data['result']], ['http://bad.example'], query)
        self.assertEqual(self.client.get('/api/cti/black-list-url', {'search': '16.06.2023'}).json()['total'], 0)

    def test_invalid_date_falls_back_to_url_search(self):
        # 31.02 не существует — ищется как подстрока URL, ничего не находит и не падает
        response = self.client.get('/api/cti/black-list-url', {'search': '31.02.2023'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['total'], 0)

    def test_attack_date_returned_as_datetime(self):
        row = self.client.get('/api/cti/black-list-url', {'search': '2023'}).json()['result'][0]
        self.assertEqual(datetime.datetime.fromisoformat(row['attack_date']), dt(2023, 6, 15, 18, 45))


class ThreatListApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        CtiLog.objects.create(cve='CVE-2024-0001', signature='sig-one', description='d', response_measures='r')
        CtiLog.objects.create(cve='CVE-2024-0002', signature=None, description='d', response_measures='r')
        user = CustomUser.objects.create_user(email='user@example.com', password='pass')
        cls.auth = {'HTTP_AUTHORIZATION': f'Bearer {RefreshToken.for_user(user).access_token}'}

    def test_requires_auth(self):
        self.assertEqual(self.client.get('/api/cti/threat-list').status_code, 401)
        self.assertEqual(self.client.get('/api/cti/threat-list-csv').status_code, 401)

    def test_record_without_signature_is_returned(self):
        response = self.client.get('/api/cti/threat-list', **self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['total'], 2)

    def test_search_by_cve_and_signature(self):
        self.assertEqual(self.client.get('/api/cti/threat-list', {'search': 'cve-2024-0002'}, **self.auth).json()['total'], 1)
        self.assertEqual(self.client.get('/api/cti/threat-list', {'search': 'sig'}, **self.auth).json()['total'], 1)

    def test_csv_skips_empty_signatures(self):
        response = self.client.get('/api/cti/threat-list-csv', **self.auth)
        lines = response.content.decode('utf-8-sig').strip().splitlines()
        self.assertEqual(lines, ['"signature"', '"sig-one"'])


class TimestampFieldsTests(TestCase):
    """Все три списка отдают авторизованным дату и время создания/обновления записи (ISO 8601)."""

    @classmethod
    def setUpTestData(cls):
        BlackListIP.objects.create(ip_source='8.8.8.8', attack_date=dt(2020), country_source='USA')
        BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2020))
        CtiLog.objects.create(cve='CVE-2024-0001', signature='sig', description='d', response_measures='r')
        user = CustomUser.objects.create_user(email='ts@example.com', password='pass')
        cls.auth = {'HTTP_AUTHORIZATION': f'Bearer {RefreshToken.for_user(user).access_token}'}

    def assert_has_timestamps(self, row):
        for field in ('created_date', 'updated_date'):
            # datetime, а не просто дата: в строке есть время
            parsed = datetime.datetime.fromisoformat(row[field])
            self.assertIsNotNone(parsed.tzinfo)

    def test_all_lists_return_timestamps(self):
        self.assert_has_timestamps(self.client.get('/api/cti/black-list-ip', **self.auth).json()['result'][0])
        self.assert_has_timestamps(self.client.get('/api/cti/black-list-url', **self.auth).json()['result'][0])
        self.assert_has_timestamps(self.client.get('/api/cti/threat-list', **self.auth).json()['result'][0])

    def test_anonymous_gets_no_timestamps(self):
        for url in ('/api/cti/black-list-ip', '/api/cti/black-list-url'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            row = response.json()['result'][0]
            self.assertIn('attack_date', row)
            for field in ('created_date', 'updated_date'):
                self.assertNotIn(field, row, url)

    def test_invalid_token_is_rejected(self):
        """Битый/истёкший токен — 401, чтобы фронт обновил его, а не молча получил урезанные данные."""
        for url in ('/api/cti/black-list-ip', '/api/cti/black-list-url'):
            response = self.client.get(url, HTTP_AUTHORIZATION='Bearer invalid')
            self.assertEqual(response.status_code, 401, url)

    def test_updated_date_changes_on_save(self):
        ip = BlackListIP.objects.get()
        created, updated = ip.created_date, ip.updated_date
        ip.country_source = 'Canada'
        ip.save()
        ip.refresh_from_db()
        self.assertEqual(ip.created_date, created)
        self.assertGreater(ip.updated_date, updated)


class AdminTimestampsTests(TestCase):
    """В админке дата и время создания/обновления не вводятся вручную."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = CustomUser.objects.create_superuser(email='admin@example.com', password='pass')

    def setUp(self):
        self.client.force_login(self.admin)

    def test_add_forms_have_no_timestamp_inputs(self):
        for model in ('ctilog', 'blacklistip', 'blacklisturl'):
            response = self.client.get(f'/admin/CTI_APP/{model}/add/')
            self.assertEqual(response.status_code, 200, model)
            html = response.content.decode()
            for field in ('created_date', 'updated_date'):
                self.assertNotIn(f'name="{field}', html, f'{model}.{field}')
                self.assertNotIn(f'field-{field}', html, f'{model}.{field}')

    def test_add_sets_timestamps_automatically_and_ignores_posted_values(self):
        before = timezone.now()
        response = self.client.post('/admin/CTI_APP/blacklistip/add/', {
            'ip_source': '7.7.7.7',
            'attack_date_0': '2020-03-01',
            'attack_date_1': '09:15:00',
            'country_source': 'KG',
            # Подделанные значения из запроса должны игнорироваться
            'created_date_0': '2000-01-01',
            'created_date_1': '00:00:00',
        })
        self.assertEqual(response.status_code, 302)
        ip = BlackListIP.objects.get(ip_source='7.7.7.7')
        self.assertGreaterEqual(ip.created_date, before)
        self.assertGreaterEqual(ip.updated_date, before)
        self.assertEqual(ip.attack_date, dt(2020, 3, 1, 9, 15))

    def test_change_form_shows_timestamps_readonly(self):
        ip = BlackListIP.objects.create(ip_source='8.8.4.4', attack_date=dt(2020), country_source='USA')
        html = self.client.get(f'/admin/CTI_APP/blacklistip/{ip.pk}/change/').content.decode()
        for field in ('created_date', 'updated_date'):
            self.assertIn(f'field-{field}', html)          # строка поля есть
            self.assertNotIn(f'name="{field}', html)       # но без input


class BlackListCreateApiTests(TestCase):
    """Создание записей в чёрных списках — только с JWT."""

    @classmethod
    def setUpTestData(cls):
        user = CustomUser.objects.create_user(email='writer@example.com', password='pass')
        cls.auth = {'HTTP_AUTHORIZATION': f'Bearer {RefreshToken.for_user(user).access_token}'}

    def post(self, path, data, **extra):
        return self.client.post(path, data, content_type='application/json', **extra)

    def test_requires_auth(self):
        ip = {'ip_source': '5.5.5.5', 'attack_date': '2024-01-01T10:00:00', 'country_source': 'KG'}
        url = {'url_source': 'http://evil.example', 'attack_date': '2024-01-01T10:00:00'}
        self.assertEqual(self.post('/api/cti/black-list-ip', ip).status_code, 401)
        self.assertEqual(self.post('/api/cti/black-list-url', url).status_code, 401)
        bad = {'HTTP_AUTHORIZATION': 'Bearer invalid'}
        self.assertEqual(self.post('/api/cti/black-list-ip', ip, **bad).status_code, 401)
        self.assertEqual(self.post('/api/cti/black-list-url', url, **bad).status_code, 401)
        self.assertFalse(BlackListIP.objects.exists())
        self.assertFalse(BlackListURL.objects.exists())

    def test_create_ip(self):
        before = timezone.now()
        response = self.post('/api/cti/black-list-ip', {
            'ip_source': '5.5.5.5', 'attack_date': '2024-01-01T10:00:00', 'country_source': 'KG',
        }, **self.auth)
        self.assertEqual(response.status_code, 201)
        body = response.json()
        ip = BlackListIP.objects.get(pk=body['id'])
        self.assertEqual((ip.ip_source, ip.country_source), ('5.5.5.5', 'KG'))
        self.assertEqual(ip.attack_date, dt(2024, 1, 1, 10, 0))
        self.assertGreaterEqual(ip.created_date, before)
        self.assertEqual(body['ip_source'], '5.5.5.5')

    def test_create_url(self):
        response = self.post('/api/cti/black-list-url', {
            'url_source': 'http://evil.example', 'attack_date': '2024-01-01T10:00:00',
        }, **self.auth)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(BlackListURL.objects.get(pk=response.json()['id']).url_source, 'http://evil.example')

    def test_naive_attack_date_is_bishkek_time(self):
        response = self.post('/api/cti/black-list-url', {
            'url_source': 'http://naive.example', 'attack_date': '2024-03-08T09:15:00',
        }, **self.auth)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(BlackListURL.objects.get().attack_date, dt(2024, 3, 8, 9, 15))

    def test_attack_date_only_bishkek_format(self):
        """Принимается только YYYY-MM-DDTHH:MM:SS: часовой пояс, доли секунды и другие записи — 422."""
        bad_dates = [
            '2024-01-01T10:00:00Z', '2024-01-01T10:00:00+06:00', '2024-01-01T10:00:00.123',
            '2024-01-01 10:00:00', '2024-01-01T10:00', '2024-1-1T10:00:00', '2024-02-30T10:00:00',
            '01.01.2024 10:00', 1704081600,
        ]
        for value in bad_dates:
            response = self.post('/api/cti/black-list-ip', {
                'ip_source': '5.5.5.5', 'attack_date': value, 'country_source': 'KG',
            }, **self.auth)
            self.assertEqual(response.status_code, 422, value)
            self.assertIn('YYYY-MM-DDTHH:MM:SS', str(response.json()['detail']), value)
        self.assertFalse(BlackListIP.objects.exists())

    def test_current_bishkek_time_is_not_future(self):
        now = f'{timezone.localtime():%Y-%m-%dT%H:%M:%S}'
        response = self.post('/api/cti/black-list-ip', {
            'ip_source': '5.5.5.5', 'attack_date': now, 'country_source': 'KG',
        }, **self.auth)
        self.assertEqual(response.status_code, 201, response.json())

    def test_openapi_documents_attack_date_format(self):
        schemas = self.client.get('/api/openapi.json').json()['components']['schemas']
        for name in ('BlackListIPIn', 'BlackListURLIn'):
            field = schemas[name]['properties']['attack_date']
            self.assertEqual(field['type'], 'string')
            self.assertNotIn('format', field)
            self.assertEqual(field['examples'], ['2024-01-01T10:00:00'])
            self.assertIn('YYYY-MM-DDTHH:MM:SS', field['description'])

    def test_timestamps_from_request_are_ignored(self):
        response = self.post('/api/cti/black-list-url', {
            'url_source': 'http://ts.example', 'attack_date': '2024-01-01T10:00:00',
            'created_date': '2000-01-01T00:00:00Z',
        }, **self.auth)
        self.assertEqual(response.status_code, 201)
        self.assertGreater(BlackListURL.objects.get().created_date.year, 2000)

    def test_validation_errors(self):
        future = f'{timezone.localtime() + datetime.timedelta(days=1):%Y-%m-%dT%H:%M:%S}'
        cases = [
            ('/api/cti/black-list-ip', {'ip_source': 'not-an-ip', 'attack_date': '2024-01-01T10:00:00', 'country_source': 'KG'}),
            ('/api/cti/black-list-ip', {'ip_source': '5.5.5.5', 'attack_date': future, 'country_source': 'KG'}),
            ('/api/cti/black-list-ip', {'ip_source': '5.5.5.5', 'attack_date': '2024-01-01T10:00:00'}),
            ('/api/cti/black-list-ip', {'ip_source': '5.5.5.5', 'attack_date': '2024-01-01T10:00:00', 'country_source': 'X' * 51}),
            ('/api/cti/black-list-url', {'url_source': '', 'attack_date': '2024-01-01T10:00:00'}),
            ('/api/cti/black-list-url', {'url_source': 'http://old.example', 'attack_date': '1899-12-31T00:00:00'}),
        ]
        for path, data in cases:
            response = self.post(path, data, **self.auth)
            self.assertEqual(response.status_code, 422, data)
            self.assertIn('detail', response.json())
        self.assertFalse(BlackListIP.objects.exists())
        self.assertFalse(BlackListURL.objects.exists())


class BlackListUpsertApiTests(TestCase):
    """Повторная отправка того же IP / URL обновляет запись, а не создаёт дубль."""

    @classmethod
    def setUpTestData(cls):
        user = CustomUser.objects.create_user(email='upsert@example.com', password='pass')
        cls.auth = {'HTTP_AUTHORIZATION': f'Bearer {RefreshToken.for_user(user).access_token}'}

    def post(self, path, data):
        return self.client.post(path, data, content_type='application/json', **self.auth)

    def test_existing_ip_is_updated(self):
        ip = BlackListIP.objects.create(ip_source='5.5.5.5', attack_date=dt(2020), country_source='KG')
        created, updated = ip.created_date, ip.updated_date
        response = self.post('/api/cti/black-list-ip', {
            'ip_source': '5.5.5.5', 'attack_date': '2024-01-01T10:00:00', 'country_source': 'RU',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], ip.pk)
        self.assertEqual(BlackListIP.objects.count(), 1)
        ip.refresh_from_db()
        self.assertEqual((ip.country_source, ip.attack_date), ('RU', dt(2024, 1, 1, 10, 0)))
        self.assertEqual(ip.created_date, created)
        self.assertGreater(ip.updated_date, updated)

    def test_existing_url_is_updated(self):
        url = BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2020))
        response = self.post('/api/cti/black-list-url', {
            'url_source': 'http://evil.example', 'attack_date': '2024-01-01T10:00:00',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlackListURL.objects.count(), 1)
        url.refresh_from_db()
        self.assertEqual(url.attack_date, dt(2024, 1, 1, 10, 0))

    def test_new_value_is_created(self):
        BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2020))
        response = self.post('/api/cti/black-list-url', {
            'url_source': 'http://other.example', 'attack_date': '2024-01-01T10:00:00',
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(BlackListURL.objects.count(), 2)

    def test_long_url(self):
        # Длиннее лимита строки btree-индекса PostgreSQL (~2,7 КБ) — уникальность по MD5
        url = 'http://evil.example/?q=' + 'a' * 20000
        body = {'url_source': url, 'attack_date': '2024-01-01T10:00:00'}
        self.assertEqual(self.post('/api/cti/black-list-url', body).status_code, 201)
        self.assertEqual(self.post('/api/cti/black-list-url', body).status_code, 200)
        self.assertEqual(self.post('/api/cti/black-list-url', {**body, 'url_source': url + 'b'}).status_code, 201)
        self.assertEqual(BlackListURL.objects.count(), 2)

    def test_ipv6_matched_in_canonical_form(self):
        ip = BlackListIP.objects.create(ip_source='2001:db8::1', attack_date=dt(2020), country_source='KG')
        response = self.post('/api/cti/black-list-ip', {
            'ip_source': '2001:0DB8:0000:0000:0000:0000:0000:0001',
            'attack_date': '2024-01-01T10:00:00', 'country_source': 'RU',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], ip.pk)
        self.assertEqual(BlackListIP.objects.count(), 1)

    def test_invalid_update_keeps_existing_record(self):
        ip = BlackListIP.objects.create(ip_source='5.5.5.5', attack_date=dt(2020), country_source='KG')
        future = f'{timezone.localtime() + datetime.timedelta(days=1):%Y-%m-%dT%H:%M:%S}'
        response = self.post('/api/cti/black-list-ip', {
            'ip_source': '5.5.5.5', 'attack_date': future, 'country_source': 'RU',
        })
        self.assertEqual(response.status_code, 422)
        ip.refresh_from_db()
        self.assertEqual((ip.country_source, ip.attack_date), ('KG', dt(2020)))


class UniqueSourceTests(TestCase):
    def test_db_rejects_duplicates(self):
        BlackListIP.objects.create(ip_source='5.5.5.5', attack_date=dt(2020), country_source='KG')
        with self.assertRaises(IntegrityError):
            BlackListIP.objects.create(ip_source='5.5.5.5', attack_date=dt(2021), country_source='KG')

    def test_db_rejects_duplicate_url(self):
        BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2020))
        with self.assertRaises(IntegrityError):
            BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2021))

    def test_full_clean_reports_duplicate(self):
        BlackListURL.objects.create(url_source='http://evil.example', attack_date=dt(2020))
        with self.assertRaisesMessage(ValidationError, 'Такой URL уже есть в чёрном списке'):
            BlackListURL(url_source='http://evil.example', attack_date=dt(2021)).full_clean()


class DeleteDuplicatesMigrationTests(TransactionTestCase):
    """Миграция 0006 оставляет для каждого IP / URL самую новую запись (наибольший id)."""
    before = [('CTI_APP', '0005_attack_date_datetime')]
    after = [('CTI_APP', '0006_unique_ip_url_source')]

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    def tearDown(self):
        self.migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_keeps_newest_record(self):
        apps = self.migrate(self.before)
        ip_model = apps.get_model('CTI_APP', 'BlackListIP')
        url_model = apps.get_model('CTI_APP', 'BlackListURL')
        ip_model.objects.create(ip_source='5.5.5.5', attack_date=dt(2019), country_source='old')
        newest_ip = ip_model.objects.create(ip_source='5.5.5.5', attack_date=dt(2020), country_source='new')
        single_ip = ip_model.objects.create(ip_source='6.6.6.6', attack_date=dt(2020), country_source='x')
        url_model.objects.create(url_source='http://evil.example', attack_date=dt(2019))
        newest_url = url_model.objects.create(url_source='http://evil.example', attack_date=dt(2020))

        apps = self.migrate(self.after)
        ip_model = apps.get_model('CTI_APP', 'BlackListIP')
        url_model = apps.get_model('CTI_APP', 'BlackListURL')
        self.assertEqual(sorted(ip_model.objects.values_list('id', flat=True)), [newest_ip.id, single_ip.id])
        self.assertEqual(ip_model.objects.get(ip_source='5.5.5.5').country_source, 'new')
        self.assertEqual(list(url_model.objects.values_list('id', flat=True)), [newest_url.id])


class CtiCreateApiTests(TestCase):
    """POST /threat-list: создание или обновление по паре CVE + сигнатура, только с JWT."""
    PATH = '/api/cti/threat-list'

    @classmethod
    def setUpTestData(cls):
        user = CustomUser.objects.create_user(email='cti-writer@example.com', password='pass')
        cls.auth = {'HTTP_AUTHORIZATION': f'Bearer {RefreshToken.for_user(user).access_token}'}

    def post(self, data, auth=True):
        return self.client.post(self.PATH, data, content_type='application/json', **(self.auth if auth else {}))

    def body(self, **overrides):
        return {'cve': 'CVE-2024-0001', 'signature': 'sig-one', 'description': 'd', 'response_measures': 'r', **overrides}

    def test_requires_auth(self):
        self.assertEqual(self.post(self.body(), auth=False).status_code, 401)
        self.assertEqual(self.client.post(self.PATH, self.body(), content_type='application/json',
                                          HTTP_AUTHORIZATION='Bearer invalid').status_code, 401)
        self.assertFalse(CtiLog.objects.exists())

    def test_create(self):
        response = self.post(self.body())
        self.assertEqual(response.status_code, 201)
        row = CtiLog.objects.get(pk=response.json()['id'])
        self.assertEqual((row.cve, row.signature, row.description), ('CVE-2024-0001', 'sig-one', 'd'))

    def test_same_cve_and_signature_is_updated(self):
        row = CtiLog.objects.create(cve='CVE-2024-0001', signature='sig-one', description='old', response_measures='old')
        created = row.created_date
        response = self.post(self.body(description='new', response_measures='new'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], row.pk)
        self.assertEqual(CtiLog.objects.count(), 1)
        row.refresh_from_db()
        self.assertEqual((row.description, row.response_measures), ('new', 'new'))
        self.assertEqual(row.created_date, created)

    def test_same_cve_other_signature_is_created(self):
        CtiLog.objects.create(cve='CVE-2024-0001', signature='sig-one', description='d', response_measures='r')
        self.assertEqual(self.post(self.body(signature='sig-two')).status_code, 201)
        self.assertEqual(CtiLog.objects.filter(cve='CVE-2024-0001').count(), 2)

    def test_empty_values_match_null(self):
        row = CtiLog.objects.create(cve=None, signature='sig-one', description='old', response_measures='r')
        for cve in ('', '   ', None):
            response = self.post(self.body(cve=cve, description='new'))
            self.assertEqual(response.status_code, 200, cve)
            self.assertEqual(response.json()['id'], row.pk)
        self.assertEqual(CtiLog.objects.count(), 1)

    def test_values_are_stripped(self):
        row = CtiLog.objects.create(cve='CVE-2024-0001', signature='sig-one', description='old', response_measures='r')
        response = self.post(self.body(cve=' CVE-2024-0001 ', signature=' sig-one'))
        self.assertEqual(response.json()['id'], row.pk)

    def test_validation_errors(self):
        for data in (
            self.body(cve='C' * 51),
            self.body(description=''),
            {'cve': 'CVE-2024-0001', 'signature': 'sig-one', 'description': 'd'},
        ):
            response = self.post(data)
            self.assertEqual(response.status_code, 422, data)
            self.assertIn('detail', response.json())
        self.assertFalse(CtiLog.objects.exists())

    def test_long_signature(self):
        # Длиннее лимита строки btree-индекса PostgreSQL (~2,7 КБ) — уникальность по MD5
        signature = 'GET /' + 'A' * 20000
        response = self.post(self.body(signature=signature))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(CtiLog.objects.get().signature, signature)
        response = self.post(self.body(signature=signature, description='new'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CtiLog.objects.get().description, 'new')
        self.assertEqual(self.post(self.body(signature=signature + 'B')).status_code, 201)

    def test_db_rejects_duplicate_pair_including_nulls(self):
        CtiLog.objects.create(cve='CVE-2024-0001', signature=None, description='d', response_measures='r')
        with self.assertRaises(IntegrityError):
            CtiLog.objects.create(cve='CVE-2024-0001', signature=None, description='d', response_measures='r')


class DeleteCtiDuplicatesMigrationTests(TransactionTestCase):
    """Миграция 0007 удаляет только полные дубли (CVE + сигнатура), оставляя самую новую запись."""
    before = [('CTI_APP', '0006_unique_ip_url_source')]
    after = [('CTI_APP', '0007_unique_cve_signature')]
    migrate = DeleteDuplicatesMigrationTests.migrate
    tearDown = DeleteDuplicatesMigrationTests.tearDown

    def test_keeps_newest_full_duplicate(self):
        model = self.migrate(self.before).get_model('CTI_APP', 'CtiLog')
        common = {'description': 'd', 'response_measures': 'r'}
        model.objects.create(cve='CVE-1', signature='a', **common)
        newest = model.objects.create(cve='CVE-1', signature='a', **common)
        other_sig = model.objects.create(cve='CVE-1', signature='b', **common)
        model.objects.create(cve='CVE-2', signature=None, **common)
        newest_null = model.objects.create(cve='CVE-2', signature=None, **common)

        model = self.migrate(self.after).get_model('CTI_APP', 'CtiLog')
        self.assertEqual(sorted(model.objects.values_list('id', flat=True)),
                         sorted([newest.id, other_sig.id, newest_null.id]))


class CveFormatTests(TestCase):
    """CVE проверяется по формату CVE-ГГГГ-NNNN и приводится к верхнему регистру — в API и в админке."""
    PATH = '/api/cti/threat-list'

    @classmethod
    def setUpTestData(cls):
        user = CustomUser.objects.create_superuser(email='cve@example.com', password='pass')
        cls.user = user
        cls.auth = {'HTTP_AUTHORIZATION': f'Bearer {RefreshToken.for_user(user).access_token}'}

    def post(self, cve):
        return self.client.post(self.PATH, {
            'cve': cve, 'signature': 'sig', 'description': 'd', 'response_measures': 'r',
        }, content_type='application/json', **self.auth)

    def test_valid_formats(self):
        for cve in ('CVE-2021-44228', 'CVE-1999-0001', 'CVE-2024-1234567'):
            CtiLog(cve=cve, description='d', response_measures='r').full_clean()

    def test_invalid_formats_rejected(self):
        for cve in ('-', 'cve', 'CVE-2024-XXXX', 'CVE-2017-5638 (Apache Struts2 RCE)', 'CVE-24-1234',
                    'CVE-2024-123', 'CERT-CERT-CERT', 'CVE_2024_1234'):
            response = self.post(cve)
            self.assertEqual(response.status_code, 422, cve)
            self.assertIn('cve', response.json()['detail'], cve)
        self.assertFalse(CtiLog.objects.exists())

    def test_lowercase_is_uppercased_and_matches_existing(self):
        response = self.post(' cve-2021-44228 ')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(CtiLog.objects.get().cve, 'CVE-2021-44228')
        response = self.post('Cve-2021-44228')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CtiLog.objects.count(), 1)

    def test_cve_is_optional(self):
        self.assertEqual(self.post(None).status_code, 201)
        self.assertIsNone(CtiLog.objects.get().cve)

    def test_admin_uppercases_and_validates(self):
        self.client.force_login(self.user)
        form = {'signature': 'sig', 'description': 'd', 'response_measures': 'r'}
        response = self.client.post('/admin/CTI_APP/ctilog/add/', {**form, 'cve': 'cve-2021-44228'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(CtiLog.objects.get().cve, 'CVE-2021-44228')

        response = self.client.post('/admin/CTI_APP/ctilog/add/', {**form, 'cve': 'CVE-2024-XXXX', 'signature': 'other'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'CVE-ГГГГ-NNNN')

        # Тот же CVE в нижнем регистре + та же сигнатура — ошибка уникальности, а не 500
        response = self.client.post('/admin/CTI_APP/ctilog/add/', {**form, 'cve': 'cve-2021-44228'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Запись с такой CVE и сигнатурой уже существует')
        self.assertEqual(CtiLog.objects.count(), 1)

    def test_old_invalid_records_still_listed(self):
        CtiLog.objects.create(cve='CVE-2017-5638 (Apache Struts2 RCE)', signature='s', description='d', response_measures='r')
        response = self.client.get(self.PATH, **self.auth)
        self.assertEqual(response.json()['total'], 1)
