from models import User
from enums import UserRole
from utils import get_password_hash
def test_register_user(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "Test User",
            "email": "testuser@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201
    assert response.json()["email"] == "testuser@example.com"
    assert response.json()["role"] == "employee"
from uuid import uuid4


def test_login_user(client):
    email = f"login_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    # First, register the user
    register_response = client.post(
        "/auth/register",
        json={
            "name": "Login Test User",
            "email": email,
            "password": password
        }
    )

    assert register_response.status_code == 201

    # Now log in using the registered credentials
    login_response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login_response.status_code == 200
    assert "access_token" in login_response.json()
    assert login_response.json()["token_type"] == "bearer"    

def test_login_wrong_password(client):
    email = f"wrongpass_{uuid4().hex[:8]}@example.com"

    # Register a user
    client.post(
        "/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "CorrectPassword123"
        }
    )

    # Attempt login with incorrect password
    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password given"

def test_login_nonexistent_user(client):
    response = client.post(
        "/auth/login",
        json={
            "email": f"unknown_{uuid4().hex[:8]}@example.com",
            "password": "SomePassword123"
        }
    )

    assert response.status_code == 401

def test_get_current_user(client):
    email = f"jwt_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    # Register user
    client.post(
        "/auth/register",
        json={
            "name": "JWT Test User",
            "email": email,
            "password": password
        }
    )

    # Login
    login_response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    token = login_response.json()["access_token"]

    # Access protected endpoint
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert response.json()["role"] == "employee"    

def test_get_current_user_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401

def test_get_current_user_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid_token_123"
        }
    )

    assert response.status_code == 401    

def create_test_user(db_session, role):
    email = f"{role.value}_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    user = User(
        name=f"Test {role.value.title()}",
        email=email,
        password_hash=get_password_hash(password),
        role=role,
        is_active=True
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return email, password


def get_auth_token(client, email, password):
    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_can_create_support_user(client, db_session):
    # Create an admin directly in the test database
    email, password = create_test_user(db_session, UserRole.ADMIN)

    # Log in as admin
    token = get_auth_token(client, email, password)

    # Admin creates a support user
    response = client.post(
        "/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "New Support Engineer",
            "email": f"new_support_{uuid4().hex[:8]}@example.com",
            "password": "SupportPassword123",
            "role": "support"
        }
    )

    assert response.status_code == 201
    assert response.json()["role"] == "support"


def test_employee_cannot_create_support_user(client):
    # Register creates an employee by default
    email = f"employee_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    response = client.post(
        "/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Unauthorized Support",
            "email": f"unauthorized_{uuid4().hex[:8]}@example.com",
            "password": "SupportPassword123",
            "role": "support"
        }
    )

    assert response.status_code == 403


def test_support_cannot_access_audit_logs(client, db_session):
    email, password = create_test_user(db_session, UserRole.SUPPORT)
    token = get_auth_token(client, email, password)

    response = client.get(
        "/audit/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_access_audit_logs(client):
    response = client.get("/audit/")

    assert response.status_code == 401
def test_employee_can_create_ticket(client):
    email = f"ticket_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    # Register employee
    client.post(
        "/auth/register",
        json={
            "name": "Ticket Test Employee",
            "email": email,
            "password": password
        }
    )

    # Login
    token = get_auth_token(client, email, password)

    # Create ticket
    response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Laptop not working",
            "description": "My laptop is not starting.",
            "priority": "high"
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Laptop not working"
    assert response.json()["priority"] == "high"
    assert response.json()["status"] == "open"
    assert response.json()["created_by"] is not None

def test_employee_can_view_own_tickets(client):
    email = f"list_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Ticket Owner",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    # Create a ticket
    client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "VPN issue",
            "description": "VPN is not connecting.",
            "priority": "medium"
        }
    )

    # Retrieve tickets
    response = client.get(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "VPN issue"


def test_employee_cannot_view_other_employee_tickets(client):
    # Create first employee
    email1 = f"owner_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "First Employee",
            "email": email1,
            "password": password
        }
    )

    token1 = get_auth_token(client, email1, password)

    # First employee creates a ticket
    client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token1}"},
        json={
            "title": "Private ticket",
            "description": "This belongs to the first employee.",
            "priority": "high"
        }
    )

    # Create second employee
    email2 = f"viewer_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "Second Employee",
            "email": email2,
            "password": password
        }
    )

    token2 = get_auth_token(client, email2, password)

    # Second employee retrieves their tickets
    response = client.get(
        "/tickets/",
        headers={"Authorization": f"Bearer {token2}"}
    )

    assert response.status_code == 200
    assert response.json() == []

def test_employee_can_view_own_ticket_by_id(client):
    email = f"getticket_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Ticket Owner",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    # Create ticket
    create_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Software installation",
            "description": "Need Python installed.",
            "priority": "medium"
        }
    )

    ticket_id = create_response.json()["id"]

    # Retrieve the ticket by ID
    response = client.get(
        f"/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id
    assert response.json()["title"] == "Software installation"


def test_employee_cannot_view_other_employee_ticket_by_id(client):
    password = "TestPassword123"

    # First employee creates a ticket
    email1 = f"owner_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "First Employee",
            "email": email1,
            "password": password
        }
    )

    token1 = get_auth_token(client, email1, password)

    create_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token1}"},
        json={
            "title": "Confidential ticket",
            "description": "First employee's ticket.",
            "priority": "high"
        }
    )

    ticket_id = create_response.json()["id"]

    # Second employee logs in
    email2 = f"viewer_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "Second Employee",
            "email": email2,
            "password": password
        }
    )

    token2 = get_auth_token(client, email2, password)

    # Second employee tries to access the first employee's ticket
    response = client.get(
        f"/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {token2}"}
    )

    assert response.status_code == 403        

def test_employee_can_update_own_ticket(client):
    email = f"update_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    # Register employee
    client.post(
        "/auth/register",
        json={
            "name": "Update Test Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    # Create ticket
    create_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Original title",
            "description": "Original description",
            "priority": "low"
        }
    )

    ticket_id = create_response.json()["id"]

    # Update ticket
    response = client.patch(
        f"/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Updated title",
            "priority": "high"
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"
    assert response.json()["priority"] == "high"
    assert response.json()["description"] == "Original description"


def test_employee_cannot_update_other_employee_ticket(client):
    password = "TestPassword123"

    # First employee creates a ticket
    email1 = f"owner_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "First Employee",
            "email": email1,
            "password": password
        }
    )

    token1 = get_auth_token(client, email1, password)

    create_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token1}"},
        json={
            "title": "Private ticket",
            "description": "Original description",
            "priority": "medium"
        }
    )

    ticket_id = create_response.json()["id"]

    # Second employee
    email2 = f"other_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "Second Employee",
            "email": email2,
            "password": password
        }
    )

    token2 = get_auth_token(client, email2, password)

    # Second employee tries to update the first employee's ticket
    response = client.patch(
        f"/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {token2}"},
        json={
            "title": "Unauthorized update"
        }
    )

    assert response.status_code == 403


def test_empty_ticket_update_is_rejected(client):
    email = f"emptyupdate_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Update Test Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    create_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Test ticket",
            "description": "Test description",
            "priority": "medium"
        }
    )

    ticket_id = create_response.json()["id"]

    # Send an empty update
    response = client.patch(
        f"/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={}
    )

    assert response.status_code == 400    


def test_admin_can_assign_ticket_to_support(client, db_session):
    # Create admin
    admin_email, admin_password = create_test_user(
        db_session, UserRole.ADMIN
    )
    admin_token = get_auth_token(client, admin_email, admin_password)

    # Create support user
    support_email, support_password = create_test_user(
        db_session, UserRole.SUPPORT
    )
    support_user = db_session.query(User).filter(
        User.email == support_email
    ).first()

    # Create employee and ticket
    employee_email = f"employee_{uuid4().hex[:8]}@example.com"
    employee_password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Ticket Owner",
            "email": employee_email,
            "password": employee_password
        }
    )
    employee_token = get_auth_token(
        client, employee_email, employee_password
    )

    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "title": "VPN issue",
            "description": "VPN not working",
            "priority": "high"
        }
    )
    ticket_id = ticket_response.json()["id"]

    # Admin assigns ticket
    response = client.patch(
        f"/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"assignee_id": support_user.id}
    )

    assert response.status_code == 200
    assert response.json()["assigned_to"] == support_user.id


def test_employee_cannot_assign_ticket(client):
    email = f"employee_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": email,
            "password": password
        }
    )
    token = get_auth_token(client, email, password)

    response = client.patch(
        "/tickets/1/assign",
        headers={"Authorization": f"Bearer {token}"},
        params={"assignee_id": 1}
    )

    assert response.status_code == 403


def test_cannot_assign_ticket_to_employee(client, db_session):
    admin_email, admin_password = create_test_user(
        db_session, UserRole.ADMIN
    )
    admin_token = get_auth_token(client, admin_email, admin_password)

    # Create employee
    employee_email = f"employee_{uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={
            "name": "Employee",
            "email": employee_email,
            "password": "TestPassword123"
        }
    )

    employee = db_session.query(User).filter(
        User.email == employee_email
    ).first()

    # Create a ticket
    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "Test ticket",
            "description": "Test description",
            "priority": "medium"
        }
    )
    ticket_id = ticket_response.json()["id"]

    response = client.patch(
        f"/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"assignee_id": employee.id}
    )

    assert response.status_code == 400


def test_cannot_assign_ticket_to_inactive_support(client, db_session):
    admin_email, admin_password = create_test_user(
        db_session, UserRole.ADMIN
    )
    admin_token = get_auth_token(client, admin_email, admin_password)

    support_email, support_password = create_test_user(
        db_session, UserRole.SUPPORT
    )
    support = db_session.query(User).filter(
        User.email == support_email
    ).first()

    support.is_active = False
    db_session.commit()

    # Create ticket
    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "Test ticket",
            "description": "Test description",
            "priority": "medium"
        }
    )
    ticket_id = ticket_response.json()["id"]

    response = client.patch(
        f"/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"assignee_id": support.id}
    )

    assert response.status_code == 400


def test_complete_ticket_status_lifecycle(client, db_session):
    # Create admin and support users
    admin_email, admin_password = create_test_user(
        db_session, UserRole.ADMIN
    )
    support_email, support_password = create_test_user(
        db_session, UserRole.SUPPORT
    )

    admin_token = get_auth_token(client, admin_email, admin_password)
    support_token = get_auth_token(client, support_email, support_password)

    support = db_session.query(User).filter(
        User.email == support_email
    ).first()

    # Create employee
    employee_email = f"lifecycle_{uuid4().hex[:8]}@example.com"
    employee_password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Lifecycle Employee",
            "email": employee_email,
            "password": employee_password
        }
    )
    employee_token = get_auth_token(
        client, employee_email, employee_password
    )

    # Employee creates ticket
    create_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "title": "Laptop issue",
            "description": "Laptop is not starting",
            "priority": "high"
        }
    )

    ticket_id = create_response.json()["id"]
    assert create_response.json()["status"] == "open"

    # Admin assigns ticket
    assign_response = client.patch(
        f"/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"assignee_id": support.id}
    )
    assert assign_response.status_code == 200

    # Support moves OPEN -> IN_PROGRESS
    response = client.patch(
        f"/tickets/{ticket_id}/status",
        headers={"Authorization": f"Bearer {support_token}"},
        json={"status": "in_progress"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    # Support moves IN_PROGRESS -> RESOLVED
    response = client.patch(
        f"/tickets/{ticket_id}/status",
        headers={"Authorization": f"Bearer {support_token}"},
        json={"status": "resolved"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"

    # Employee moves RESOLVED -> CLOSED
    response = client.patch(
        f"/tickets/{ticket_id}/status",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={"status": "closed"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_support_cannot_resolve_unassigned_ticket(client, db_session):
    support_email, support_password = create_test_user(
        db_session, UserRole.SUPPORT
    )
    support_token = get_auth_token(
        client, support_email, support_password
    )

    # Create employee and ticket
    employee_email = f"owner_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "Ticket Owner",
            "email": employee_email,
            "password": "TestPassword123"
        }
    )

    employee_token = get_auth_token(
        client, employee_email, "TestPassword123"
    )

    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "title": "Unassigned ticket",
            "description": "Not assigned to support",
            "priority": "medium"
        }
    )

    ticket_id = ticket_response.json()["id"]

    # Support tries to update status without assignment
    response = client.patch(
        f"/tickets/{ticket_id}/status",
        headers={"Authorization": f"Bearer {support_token}"},
        json={"status": "in_progress"}
    )

    assert response.status_code == 403


def test_employee_cannot_close_unresolved_ticket(client):
    email = f"employee_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Unresolved ticket",
            "description": "Still open",
            "priority": "low"
        }
    )

    ticket_id = ticket_response.json()["id"]

    response = client.patch(
        f"/tickets/{ticket_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "closed"}
    )

    assert response.status_code == 400    

def test_employee_can_add_comment_to_own_ticket(client):
    email = f"comment_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Comment Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    # Create ticket
    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Internet issue",
            "description": "Internet is not working.",
            "priority": "medium"
        }
    )

    ticket_id = ticket_response.json()["id"]

    # Add comment
    response = client.post(
        f"/tickets/{ticket_id}/comments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "I am still facing this issue."
        }
    )

    assert response.status_code == 201
    assert response.json()["message"] == "I am still facing this issue."
    assert response.json()["ticket_id"] == ticket_id


def test_employee_can_view_comments_on_own_ticket(client):
    email = f"viewcomment_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Comment Viewer",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    # Create ticket
    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Email issue",
            "description": "Email is not syncing.",
            "priority": "low"
        }
    )

    ticket_id = ticket_response.json()["id"]

    # Add a comment
    client.post(
        f"/tickets/{ticket_id}/comments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "Please check my email."
        }
    )

    # Retrieve comments
    response = client.get(
        f"/tickets/{ticket_id}/comments",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["message"] == "Please check my email."


def test_employee_cannot_comment_on_other_employee_ticket(client):
    password = "TestPassword123"

    # First employee creates ticket
    email1 = f"owner_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "First Employee",
            "email": email1,
            "password": password
        }
    )

    token1 = get_auth_token(client, email1, password)

    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token1}"},
        json={
            "title": "Private ticket",
            "description": "First employee ticket.",
            "priority": "high"
        }
    )

    ticket_id = ticket_response.json()["id"]

    # Second employee
    email2 = f"other_{uuid4().hex[:8]}@example.com"

    client.post(
        "/auth/register",
        json={
            "name": "Second Employee",
            "email": email2,
            "password": password
        }
    )

    token2 = get_auth_token(client, email2, password)

    # Try to comment on another employee's ticket
    response = client.post(
        f"/tickets/{ticket_id}/comments",
        headers={"Authorization": f"Bearer {token2}"},
        json={
            "message": "Unauthorized comment."
        }
    )

    assert response.status_code == 403   


def test_ticket_creation_generates_audit_log(client, db_session):
    email = f"audit_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Audit Test Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    # Create ticket
    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Audit test ticket",
            "description": "Testing audit logs",
            "priority": "high"
        }
    )

    ticket_id = ticket_response.json()["id"]

    # Check audit record in database
    from models import AuditLog

    log = db_session.query(AuditLog).filter(
        AuditLog.ticket_id == ticket_id,
        AuditLog.action == "TICKET_CREATED"
    ).first()

    assert log is not None
    assert log.user_id is not None


def test_admin_can_view_audit_logs(client, db_session):
    email, password = create_test_user(
        db_session, UserRole.ADMIN
    )

    token = get_auth_token(client, email, password)

    response = client.get(
        "/audit/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_employee_cannot_view_audit_logs(client):
    email = f"audit_employee_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post(
        "/auth/register",
        json={
            "name": "Regular Employee",
            "email": email,
            "password": password
        }
    )

    token = get_auth_token(client, email, password)

    response = client.get(
        "/audit/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403     

def test_ticket_pagination_limit(client):
    email = f"pagination_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Pagination Employee",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(3):
        client.post("/tickets/", headers=headers, json={
            "title": f"Pagination Ticket {i}",
            "description": "Testing pagination",
            "priority": "medium"
        })

    response = client.get("/tickets/?limit=2", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_ticket_pagination_skip(client):
    email = f"skip_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Skip Employee",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(3):
        client.post("/tickets/", headers=headers, json={
            "title": f"Skip Ticket {i}",
            "description": "Testing skip",
            "priority": "medium"
        })

    response = client.get("/tickets/?skip=2", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 1    

def test_filter_tickets_by_priority(client):
    email = f"priority_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Priority Employee",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)
    headers = {"Authorization": f"Bearer {token}"}

    for priority in ["high", "low", "medium"]:
        client.post("/tickets/", headers=headers, json={
            "title": f"{priority} priority ticket",
            "description": "Testing priority filter",
            "priority": priority
        })

    response = client.get(
        "/tickets/?priority=high",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["priority"] == "high"


def test_filter_tickets_by_status(client):
    email = f"status_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Status Employee",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/tickets/", headers=headers, json={
        "title": "Open ticket",
        "description": "Testing status filter",
        "priority": "high"
    })

    response = client.get(
        "/tickets/?status=open",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "open"


def test_search_tickets_by_title(client):
    email = f"search_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Search Employee",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/tickets/", headers=headers, json={
        "title": "Laptop not working",
        "description": "Laptop issue",
        "priority": "high"
    })

    client.post("/tickets/", headers=headers, json={
        "title": "VPN connection issue",
        "description": "VPN issue",
        "priority": "medium"
    })

    response = client.get(
        "/tickets/?search=laptop",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Laptop not working"     


def test_duplicate_registration(client):
    email = f"duplicate_{uuid4().hex[:8]}@example.com"
    user_data = {
        "name": "Test User",
        "email": email,
        "password": "TestPassword123"
    }

    first = client.post("/auth/register", json=user_data)
    second = client.post("/auth/register", json=user_data)

    assert first.status_code == 201
    assert second.status_code == 400


def test_get_nonexistent_ticket(client):
    email = f"missing_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Test User",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)

    response = client.get(
        "/tickets/999999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_assign_ticket_to_nonexistent_user(client, db_session):
    admin_email, admin_password = create_test_user(
        db_session, UserRole.ADMIN
    )

    token = get_auth_token(client, admin_email, admin_password)

    employee_email = f"ticket_{uuid4().hex[:8]}@example.com"
    employee_password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Ticket Employee",
        "email": employee_email,
        "password": employee_password
    })

    employee_token = get_auth_token(
        client, employee_email, employee_password
    )

    ticket_response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "title": "Assignment test",
            "description": "Testing nonexistent assignee",
            "priority": "high"
        }
    )

    ticket_id = ticket_response.json()["id"]

    response = client.patch(
        f"/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {token}"},
        params={"assignee_id": 999999}
    )

    assert response.status_code == 404


def test_create_ticket_with_invalid_priority(client):
    email = f"invalid_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Test User",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)

    response = client.post(
        "/tickets/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Invalid priority ticket",
            "description": "Testing validation",
            "priority": "urgent"
        }
    )

    assert response.status_code == 422

def test_invalid_pagination_limit(client):
    email = f"limit_{uuid4().hex[:8]}@example.com"
    password = "TestPassword123"

    client.post("/auth/register", json={
        "name": "Test User",
        "email": email,
        "password": password
    })

    token = get_auth_token(client, email, password)

    response = client.get(
        "/tickets/?limit=500",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422                       