import pytest

from app import app, db, User, PasswordResetToken


@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.drop_all()
        db.create_all()
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.drop_all()


def test_registration_and_login_flow(client):
    response = client.post('/api/register', json={
        'username': 'alice@example.com',
        'display_name': 'Alice',
        'password': 'securePass123'
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data['username'] == 'alice@example.com'
    assert data['display_name'] == 'Alice'

    user = User.query.filter_by(username='alice@example.com').first()
    assert user is not None
    assert user.password_hash != 'securePass123'

    response = client.post('/api/login', json={
        'username': 'alice@example.com',
        'password': 'securePass123'
    })
    assert response.status_code == 200
    assert response.get_json()['message'] == 'Login successful'

    response = client.get('/api/profile')
    assert response.status_code == 200
    assert response.get_json()['user']['username'] == 'alice@example.com'


def test_task_routes_require_login(client):
    response = client.get('/api/tasks')
    assert response.status_code == 401

    client.post('/api/register', json={
        'username': 'bob@example.com',
        'display_name': 'Bob',
        'password': 'PassWord123!'
    })
    client.post('/api/login', json={
        'username': 'bob@example.com',
        'password': 'PassWord123!'
    })

    response = client.post('/api/tasks', json={'title': 'Study auth'})
    assert response.status_code == 201
    assert response.get_json()['title'] == 'Study auth'


def test_password_reset_flow(client):
    client.post('/api/register', json={
        'username': 'carol@example.com',
        'display_name': 'Carol',
        'password': 'oldPassword123!'
    })

    client.application.config['DEMO_RESET_TOKEN_ENABLED'] = True
    response = client.post('/api/password-reset/request', json={'username': 'carol@example.com'})
    assert response.status_code == 200
    token = PasswordResetToken.query.first().token

    response = client.post('/api/password-reset/confirm', json={
        'token': token,
        'password': 'newPassword456!'
    })
    assert response.status_code == 200

    user = User.query.filter_by(username='carol@example.com').first()
    assert user.check_password('oldPassword123!') is False
    assert user.check_password('newPassword456!') is True


def test_password_reset_tokens_are_disabled_by_default(client):
    client.application.config['DEMO_RESET_TOKEN_ENABLED'] = False
    client.post('/api/register', json={
        'username': 'dana@example.com',
        'display_name': 'Dana',
        'password': 'oldPassword123!',
    })

    response = client.post(
        '/api/password-reset/request',
        json={'username': 'dana@example.com'},
    )

    assert response.status_code == 200
    assert 'token' not in response.get_json()
    assert PasswordResetToken.query.count() == 0


def test_personal_tasks_and_shared_lists_enforce_membership(client):
    for username in ('owner', 'member', 'outsider'):
        response = client.post('/api/register', json={
            'username': username,
            'display_name': username.title(),
            'password': 'securePass123',
        })
        assert response.status_code == 201

    client.post('/api/login', json={
        'username': 'owner',
        'password': 'securePass123',
    })
    personal_task = client.post('/api/tasks', json={'title': 'Owner private task'})
    shared_list = client.post('/api/lists', json={'name': 'Team'})
    list_id = shared_list.get_json()['id']
    membership = client.post(
        f'/api/lists/{list_id}/members',
        json={'username': 'member'},
    )
    assert membership.status_code == 201
    shared_task = client.post(
        '/api/tasks',
        json={'title': 'Shared task', 'list_id': list_id},
    )
    client.post('/api/logout')

    client.post('/api/login', json={
        'username': 'member',
        'password': 'securePass123',
    })
    assert client.get('/api/tasks').get_json() == []
    assert len(client.get(f'/api/tasks?list_id={list_id}').get_json()) == 1
    assert client.put(
        f"/api/tasks/{personal_task.get_json()['id']}",
        json={'title': 'Unauthorized edit'},
    ).status_code == 404
    client.post('/api/logout')

    client.post('/api/login', json={
        'username': 'outsider',
        'password': 'securePass123',
    })
    assert client.get('/api/lists').get_json() == []
    assert client.get(f'/api/tasks?list_id={list_id}').status_code == 404
    assert shared_task.status_code == 201
