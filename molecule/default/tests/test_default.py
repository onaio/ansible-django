import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']
).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'

def test_django_service(host):
    django_app = host.service("django_example_app")
    assert django_app.is_running
    assert django_app.is_enabled

    celeryd_django_app = host.service("celeryd-django_example_app")
    assert celeryd_django_app.is_running
    assert celeryd_django_app.is_enabled

    celerybeat_django_app = host.service("celerybeat-django_example_app")
    assert celeryd_django_app.is_running
    assert celeryd_django_app.is_enabled

def test_django_wsgi_file(host):
    content = host.file('/home/django_example_app/app/uwsgi.ini').content_string
    assert "env=SOME_ENV=Some value" in content

def test_uwsgi_config(host):
    uwsgi_settings = host.file("/home/django_example_app/app/uwsgi.ini")
    assert uwsgi_settings.contains("ignore-sigpipe = true")

def test_local_settings(host):
    local_settings = host.file("/home/django_example_app/app/mysite/settings/local_settings.py")
    assert local_settings.contains("MEDIA_ROOT = '/var/www/media/'")
    assert local_settings.user == "django_example_app"
    assert local_settings.group == "www-data"
    assert local_settings.mode == 0o640


def test_rendered_env_files_are_not_world_readable(host):
    uwsgi_ini = host.file("/home/django_example_app/app/uwsgi.ini")
    assert uwsgi_ini.user == "django_example_app"
    assert uwsgi_ini.group == "www-data"
    assert uwsgi_ini.mode == 0o640

    for name in ("celeryd", "celerybeat"):
        env_file = host.file(f"/etc/default/{name}-django_example_app")
        assert env_file.user == "root"
        assert env_file.group == "www-data"
        assert env_file.mode == 0o640


def test_versioned_release_marker(host):
    app = host.file("/home/django_example_app/app")
    assert app.is_symlink

    marker = host.file("/home/django_example_app/app/.deployed_version")
    assert marker.exists
    assert len(marker.content_string.strip()) == 40


def test_ppa_migration_keeps_unrelated_sources(host):
    shared = host.file('/etc/apt/sources.list.d/shared.list')

    assert shared.exists
    assert shared.contains('archive.ubuntu.com/ubuntu')
    assert not shared.contains('deadsnakes')


def test_ppa_migration_cleans_the_main_source_list(host):
    assert host.file('/etc/apt/.main-list-fixture-seeded').exists
    assert not host.file('/etc/apt/sources.list').contains('deadsnakes')


def test_ppa_key_matches_the_pinned_fingerprint(host):
    key = host.run('gpg --show-keys --with-colons /etc/apt/keyrings/deadsnakes-ppa.asc')
    assert key.rc == 0
    assert 'F23C5A6CF475977595C89F51BA6932366A755776' in key.stdout
